import copy

import pytest
from pydantic import ValidationError

from agente.memoria import contexto
from agente.sesion import Sesion
from planta import modelo
from planta.herramientas import ProponerEntrada, ruta_prohibida_al_agente
from tests.planta.test_doble_lindero import proyecto


def test_recuerda_reglas_aprobadas_del_caso_sin_cambiar_datos_ni_traspasarlas():
    d=proyecto();antes=copy.deepcopy(d)
    s=Sesion(d);r=s.ejecutar('leer_proyecto',{})
    m=r['memoria_revisada']
    assert any('L/7' in v['resumen'] or '/ 7' in v['resumen'] for v in m['decisiones_declaradas'])
    assert any('1,25' in v['resumen'] for v in m['decisiones_declaradas'])
    assert d==antes
    p=modelo.abrir(d);p.registro=[]
    assert contexto(p)['decisiones_declaradas']==[]
    m['decisiones_declaradas'].clear()
    assert contexto(modelo.abrir(d))['decisiones_declaradas']


def test_aceptar_una_tarjeta_no_infiere_una_preferencia_ni_aprueba_pendientes():
    p=modelo.abrir(proyecto());base=p.registro[-1].model_dump()
    p.registro.extend([modelo.EntradaRegistro.model_validate({**base,'id':'a','autor':'agente','accion':'crear_grupo','resumen':'Opción de menor volumen','respuesta':'aceptada'}),
                       modelo.EntradaRegistro.model_validate({**base,'id':'b','autor':'agente','accion':'cambiar_dato','resumen':'Regla no aceptada','respuesta':'rechazada'}),
                       modelo.EntradaRegistro.model_validate({**base,'id':'c','autor':'agente','accion':'declarar_preferencia','resumen':'Inventar un FS','respuesta':'pendiente'})])
    m=contexto(p)
    assert [v['id'] for v in m['respuestas_revisadas']]==['a','b']
    assert all(v['id'] not in ('a','b','c') for v in m['decisiones_declaradas'])


def test_agente_no_puede_responder_L5_L9_ni_peso_o_rigidez_por_memoria():
    for ruta in ('elementos.56.tension_punching_declared','grupos.G1.peticion.line_a.strip.wall_side_anchorage_declared',
                 'grupos.G1.peticion.beams.0.beam.self_weight_mode','plantillas.doble_lindero.beams.0.beam.d_m',
                 'grupos.G1.peticion.far_lines.0.width_max_m','grupos.G1.peticion.far_lines.0.start_clearance_m'):
        assert ruta_prohibida_al_agente(ruta)
        with pytest.raises(ValidationError):
            ProponerEntrada(accion='cambiar_dato',resumen='Cambiar',justificacion='Prueba',cambios=[dict(ruta=ruta,valor=True)])


def test_no_propone_como_solucion_un_sistema_que_invade_la_calle():
    from agente.sesion import ErrorHerramienta
    from planta.doble_lindero import miembros
    d=proyecto();s=Sesion(d);p=modelo.abrir(d)
    ms=miembros(p,p.plantillas['doble_lindero'])
    r=s.ejecutar('comparar_alternativas',{'opciones':[[dict(tipologia='doble_lindero',miembros=ms)]]})
    assert r['opciones'][0]['grupos'][0]['status_label']=='RECHAZADA'
    with pytest.raises(ErrorHerramienta,match='invade'):
        s.ejecutar('proponer',dict(accion='crear_grupo',resumen='Resolver la planta',justificacion='Prueba',tipologia='doble_lindero',miembros=ms))
    assert not s.tarjetas and not s.proyecto['grupos']
