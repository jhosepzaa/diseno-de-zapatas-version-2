import copy
import json

import pytest
from fastapi.testclient import TestClient

from api.server import app
from planta import total, modelo
from tests.planta.test_c2_motor import _col, _datos


@pytest.fixture(scope='module')
def caso():
    return _datos([_col('C2',6.5,5)])


def test_dos_corridas_son_identicas_y_no_modifican_la_entrada(caso):
    antes=copy.deepcopy(caso)
    a=total.proponer(caso);b=total.proponer(caso)
    assert a==b and caso==antes
    assert a['cobertura']['elementos']==['C2']
    assert len(a['grupos'])==1 and a['grupos'][0]['regla']=='T1'
    assert any('SUPUESTO' in s and 'barra vertical' in s for s in a['grupos'][0]['supuestos'])
    assert a['grupos'][0]['huellas']
    assert a['status_label']==a['grupos'][0]['status_label']
    p=total.aplicar(caso,a)
    assert all(g['aprobacion']['estado']=='pendiente' for g in p['grupos'])
    registro=json.loads(p['registro'][-1]['justificacion'])
    assert registro['grupos'][0]['estado_motor']==a['grupos'][0]['estado_motor']
    guardado=modelo.guardar(modelo.abrir(p))
    assert guardado==modelo.guardar(modelo.abrir(guardado))


def test_elementos_sin_cargas_no_se_omiten_y_no_hay_totales_falsos(caso):
    p=copy.deepcopy(caso);p['elementos'][0]['cargas']=[]
    r=total.proponer(p)
    assert r['grupos']==[]
    assert [e['elemento'] for e in r['sin_propuesta']]==['C2']
    assert r['status_label']=='NO VERIFICADA'
    assert r['resumen']['volumen_concreto_m3'] is None
    assert not r['resumen']['completo']


def test_sin_lote_no_se_publica_una_propuesta_como_conforme(caso):
    p=copy.deepcopy(caso);p['terreno']['lote']=None
    with pytest.raises(ValueError,match='polígono del lote'):
        total.proponer(p)
    r=TestClient(app).post('/api/planta/proponer-todo',json={'proyecto':p})
    assert r.status_code==422 and 'polígono del lote' in r.text


def test_la_cobertura_se_reconstruye_independientemente(caso):
    p=copy.deepcopy(caso)
    p['elementos'].append({**_col('C3',9.5,8),'cargas':[]})
    r=total.proponer(p)
    contador={e['id']:0 for e in p['elementos']}
    for g in r['grupos']:
        for m in g['miembros']:contador[m]+=1
    for e in r['sin_propuesta']:contador[e['elemento']]+=1
    assert contador=={'C2':1,'C3':1}
    assert r['status_label']=='NO VERIFICADA'


def test_aplicacion_obsoleta_se_rechaza(caso):
    r=total.proponer(caso)
    p=copy.deepcopy(caso);p['nombre']='otra revisión'
    with pytest.raises(ValueError,match='obsoleta'):
        total.aplicar(p,r)


def test_ruta_guarda_solo_propuestas_del_servidor_y_no_aprueba(caso):
    c=TestClient(app)
    r=c.post('/api/planta/proponer-todo',json={'proyecto':caso})
    assert r.status_code==200,r.text
    datos={'proyecto':caso,'propuesta_id':r.json()['id'],'aceptar':True}
    aplicado=c.post('/api/planta/proponer-todo/aplicar',json=datos)
    assert aplicado.status_code==200,aplicado.text
    assert aplicado.json()['proyecto']['grupos'][0]['aprobacion']['estado']=='pendiente'
    datos['propuesta_id']='inventada'
    assert c.post('/api/planta/proponer-todo/aplicar',json=datos).status_code==409


def test_proyecto_importado_completo_tiene_motivos_sin_suponer_vigas(monkeypatch):
    from tests.planta.test_corrida import importado
    # Se prueban datos pendientes y cobertura, sin un barrido de miles de geometrías.
    from planta.evaluacion import Evaluacion
    def sin_diseno(p,clave,t,ms,base=None,**_):
        from planta.derivacion import peticion_efectiva
        try:peticion=peticion_efectiva(p,t,ms,base or p.plantillas.get(t,{}))
        except ValueError as exc:return Evaluacion(clave,t,ms,fuera_de_alcance=str(exc))
        return Evaluacion(clave,t,ms,peticion=peticion,datos_faltantes=['Ensayo de cobertura sin ejecutar barrido.'])
    monkeypatch.setattr(total,'evaluar',sin_diseno)
    p=importado();r=total.proponer(p)
    ids=[m for g in r['grupos'] for m in g['miembros']]+[e['elemento'] for e in r['sin_propuesta']]
    assert sorted(ids)==sorted(e['id'] for e in p['elementos']) and len(ids)==len(set(ids))
    assert r['status_label']!='CONFORME'
    assert r['preparacion_futura']['ejes']
    assert any('216'==e['elemento'] or '125'==e['elemento'] for e in r['sin_propuesta'])


def test_un_tbd_abierto_no_se_convierte_en_conformidad_del_conjunto(monkeypatch,caso):
    from planta import total as modulo
    real=modulo.evaluar
    def con_pendiente(*args,**kwargs):
        ev=real(*args,**kwargs)
        assert ev.elegida
        ev.elegida.open_tbds=['PENDIENTE_DE_PRUEBA']
        return ev
    monkeypatch.setattr(modulo,'evaluar',con_pendiente)
    r=modulo.proponer(caso)
    assert r['status_label']=='NO VERIFICADA'


def test_r1_compara_en_el_orden_de_volumen_acero_y_nombre():
    p=_datos([_col('C2',6.5,5),_col('C3',9.5,5)])
    r=total.proponer(p)
    assert r['comparaciones']
    for c in r['comparaciones']:
        esperado=sorted(c['opciones'],key=lambda o:(o['volumen_concreto_m3'],o['masa_acero_kg'],o['tipo']))
        assert c['orden_del_motor']==[o['tipo'] for o in esperado]
    ids=[m for g in r['grupos'] for m in g['miembros']]+[e['elemento'] for e in r['sin_propuesta']]
    assert sorted(ids)==['C2','C3']


def test_interferencia_global_de_grupos_existentes_queda_rechazada():
    from planta.derivacion import peticion_efectiva
    p=_datos([_col('C2',6.5,5),_col('C3',9.5,5)])
    proyecto=total.preparar(p)
    p['grupos']=[dict(id=f'G{i}',tipologia='aislada',miembros=[e.id],
        propuesta=dict(origen='proyectista'),aprobacion=dict(estado='pendiente'),
        peticion=peticion_efectiva(proyecto,'aislada',[e.id],proyecto.plantillas['aislada']))
        for i,e in enumerate(proyecto.elementos,1)]
    r=total.proponer(p)
    assert r['status_label']=='RECHAZADA'
    assert len(r['interferencias'])==1
    assert all(g['status_label']=='RECHAZADA' for g in r['grupos'])


def test_pendiente_del_motor_conserva_su_accion_y_su_traza(monkeypatch,caso):
    real=total.evaluar
    def con_mu_pendiente(*args,**kwargs):
        ev=real(*args,**kwargs)
        assert ev.elegida
        ev.resultado.respuesta={'top':[dict(id=ev.elegida.id,trace=[dict(id='sliding',scope='base',
            status='NO VERIFICADO',description='Deslizamiento',hypotheses=['Falta μ declarado.'])])]}
        ev.peticion['soil']['mu_friction_soil_concrete']=None
        return ev
    monkeypatch.setattr(total,'evaluar',con_mu_pendiente)
    g=total.proponer(caso)['grupos'][0]
    assert g['traza_motor'][0]['id']=='sliding'
    assert 'Declare el coeficiente' in g['pendientes_motor'][0]['comoResolver']


def test_un_grupo_con_alternativa_elegida_no_la_sustituye(monkeypatch,caso):
    r=total.proponer(caso)
    p=total.aplicar(caso,r)
    p['grupos'][0]['alternativa_elegida']='ya-no-existe'
    nuevo=total.proponer(p)
    assert nuevo['grupos'][0]['alternativa'] is None
    assert nuevo['status_label']=='RECHAZADA'
    assert nuevo['grupos'][0]['existente']=='G1'
    assert total.aplicar(p,nuevo)['grupos'][0]['alternativa_elegida']=='ya-no-existe'
