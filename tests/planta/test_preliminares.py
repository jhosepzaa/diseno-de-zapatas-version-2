import copy

import pytest

from agente.sesion import Sesion
from engine.results.status import CheckStatus
from planta import modelo, preliminares, unidades
from planta.herramientas import CambioPropuesto
from planta.evaluacion import Evaluacion
from planta.motor import Aceptada
from tests.planta.test_doble_lindero import C, preview, proyecto_actual
from tests.planta.test_unidades_y_lote import OTRAS


def perfil():
    return preliminares.activar(proyecto_actual())


def test_valores_fuentes_y_pendientes_sin_declarar_rigidez_o_inclusion_etabs():
    d = perfil()
    v = preview(d)
    p = v['peticion']
    assert p['top_cover']=={'explicit_mm':50}
    assert [b['beam']['b_m'] for b in p['beams']]==pytest.approx([.25,.25,.35,.35,.35,.35])
    # Reconstrucción independiente en metros, con diámetros del catálogo verificado.
    esperado = 2.65/7 - .075 - .0095 - .0159/2
    assert p['beams'][0]['beam']['d_m']==pytest.approx(esperado)
    assert all(b['beam']['support_mode']=='SIN_APOYO' for b in p['beams'])
    assert all(b['beam'].get('stiffness_declaration') is None for b in p['beams'])
    assert all(b['beam'].get('self_weight_mode') is None for b in p['beams'][:2])
    assert v['aviso_peso_via'] and not v['puede_crear']
    assert all(b['beam']['self_weight_mode']=='EXPLICITO' for b in p['beams'][2:])
    assert all(b['depth_search']['stirrup_designation']=='3/8"' for b in p['beams'][2:])
    assert all(t['hypotheses'] and t['scope']=='proyecto' for t in v['supuestos'])
    assert any(t['status']==CheckStatus.NOT_VERIFIED.value for t in v['supuestos'])
    d_inicial=next(t for t in v['supuestos'] if t['id'].endswith('beams.0.beam.d_m'))
    assert d_inicial['status']==CheckStatus.NOT_VERIFIED.value
    assert modelo.guardar(modelo.abrir(d))==d
    ev=Evaluacion('G','doble_lindero',[],elegida=Aceptada('DL',CheckStatus.PASS,'CONFORME',[],1,1,{}),
                  traza=preliminares.trazas(p,'G'))
    assert ev.estado is CheckStatus.NOT_VERIFIED and ev.rotulo=='NO VERIFICADA'


def test_conserva_declaraciones_y_permite_confirmar_un_solo_dato():
    d = perfil()
    p = preview(d)['peticion']
    p['top_cover']={'explicit_mm':60}
    p['beams'][0]['beam']['d_m']=.27
    p['beams'][0]['beam']['self_weight_mode']='DESPRECIADO'
    v=C.post('/api/planta/doble-lindero/vista-previa',json={'proyecto':d,'peticion':p}).json()
    assert v['peticion']['top_cover']=={'explicit_mm':60}
    assert v['peticion']['beams'][0]['beam']['d_m']==.27
    assert 'beams.0.beam.d_m' not in v['peticion'][preliminares.ORIGENES]
    respuesta=C.post('/api/planta/doble-lindero/confirmar-preliminar',
                     json={'proyecto':d,'peticion':v['peticion'],'ruta':'beams.0.beam.support_mode'})
    assert respuesta.status_code==200,respuesta.text[:300]
    assert respuesta.json()['proyecto']['registro'][-1]['accion']=='confirmar_criterio_preliminar'
    p=preview(respuesta.json()['proyecto'])['peticion']
    assert p['beams'][0]['beam']['support_mode']=='SIN_APOYO'
    assert 'beams.0.beam.support_mode' not in p[preliminares.ORIGENES]
    assert 'beams.1.beam.support_mode' in p[preliminares.ORIGENES]


def test_guardar_unidades_y_recalcular_conserva_procedencia():
    d=perfil();p=preview(d)['peticion']
    r=C.post('/api/planta/doble-lindero/guardar-plantilla',json={'proyecto':d,'peticion':p})
    assert r.status_code==200,r.text[:300]
    guardado=r.json()['proyecto']
    otro=unidades.reescribir(guardado,OTRAS)
    p2=preview(otro)['peticion']
    assert p2[preliminares.ORIGENES].keys()==p[preliminares.ORIGENES].keys()
    assert p2['beams'][0]['beam']['d_m']==pytest.approx((2.65/7-.075-.0095-.0159/2)*100,rel=1e-5)
    assert p2['top_cover']==p['top_cover']
    traza=preliminares.trazas(p2,'cm')
    assert next(t for t in traza if t.id.endswith('beams.0.beam.d_m')).equation_substituted.endswith(' cm')
    assert not otro['grupos']


def test_agente_propone_catalogo_y_no_puede_proponer_numeros():
    d=proyecto_actual();s=Sesion(d);antes=copy.deepcopy(s.proyecto)
    info=s.ejecutar('leer_proyecto',{})['criterios_preliminares_vigas']
    assert info['recubrimiento_superior_mm']==50
    t=s.ejecutar('proponer',dict(accion='cambiar_dato',resumen='Usar perfil preliminar',
        justificacion='Supuestos informados, rigidez pendiente',cambios=[dict(ruta=preliminares.RUTA_AGENTE,valor=True)]))
    assert s.proyecto==antes
    s.responder_tarjeta(t['tarjeta'],True)
    assert s.proyecto['plantillas']['doble_lindero'][preliminares.HABILITADOS]
    for valor in (1,50,'true',None,False):
        with pytest.raises(ValueError):
            CambioPropuesto(ruta=preliminares.RUTA_AGENTE,valor=valor)
    from planta.herramientas import ProponerEntrada
    with pytest.raises(ValueError):
        ProponerEntrada(accion='cambiar_dato',resumen='Borrar procedencia',justificacion='Prueba',
                        cambios=[dict(ruta='grupos.G1.peticion.preliminares_origenes',valor=None)])
