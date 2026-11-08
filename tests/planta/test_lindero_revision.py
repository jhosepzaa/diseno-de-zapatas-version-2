"""Importación explícita; reconstrucción manual: CAD − (10,20) = rectángulo 20×15."""
import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from agente.sesion import Sesion
from planta import modelo, unidades
from planta.lindero_modelo import DocumentoLindero, vigente
from tests.planta.test_modelo import _proyecto, _columna
from tests.planta.test_unidades_y_lote import OTRAS

C = TestClient(app)


def documento():
    return {'formato':'zapata-lindero','version':1,'unidad':'m','preparado_en':'2026-11-03T18:00:00Z',
            'fuente_cad':{'archivo':'fuente.dwg','sha256':'a'*64},'fuente_etabs':None,
            'vertices_cad':[{'id':str(i),'handle':str(i),'x_m':x,'y_m':y}for i,(x,y)in enumerate([(10,20),(30,20),(30,35),(10,35)])],
            'traslacion_etabs_a_cad_m':{'x_m':10,'y_m':20},'confirmaciones':['Metros y traslación declarados por el proyectista.'],
            'pendientes':['Contraste de una referencia pendiente.'],
            'referencias_etabs':[{'id':'referencia','poligonos':[{'vertices':[{'x_m':1,'y_m':1},{'x_m':2,'y_m':1},{'x_m':2,'y_m':2}]}]}]}


def entrada(**extra):
    return {'documento':documento(),'lote_actual':[],'elementos':[],'unidades':{},**extra}


def test_traslacion_unidades_contencion_y_traza_sin_datos_del_suelo():
    req=entrada(elementos=[_columna('dentro',2,3),_columna('fuera',21,3)])
    anterior=copy.deepcopy(req)
    r=C.post('/api/planta/lindero/vista-previa',json=req)
    assert r.status_code==200,r.text
    d=r.json()
    assert d['lote']['vertices']==[{'x_m':0,'y_m':0},{'x_m':20,'y_m':0},{'x_m':20,'y_m':15},{'x_m':0,'y_m':15}]
    assert d['area_m2']==300 and d['perimetro_m']==70
    assert [e['dentro_del_lote']for e in d['elementos_actuales']]==[True,False]
    assert d['avisos'] and req==anterior
    t=d['traza'][0]
    assert t['scope']=='proyecto' and '−' in t['equation_symbolic'] and t['hypotheses'] and t['code_reference']
    assert t['result_value']==4 and t['result_unit']=='vértices'
    assert [t['status']for t in d['traza'][1:]]==['PASS','FAIL']
    assert len({(t['scope'],t['id'])for t in d['traza']})==3
    cm=C.post('/api/planta/lindero/vista-previa',json=entrada(unidades={'length':'cm'})).json()
    assert cm['lote']['vertices'][2]=={'x_m':2000,'y_m':1500}
    assert cm['referencias_etabs'][0]['poligonos'][0][0]=={'x_m':100,'y_m':100}
    assert cm['area_m2']==300 and cm['documento']==d['documento']


@pytest.mark.parametrize('fallo',['cruzado','unidad','infinito','formato','giro','confirmacion','id'])
def test_documento_ambiguo_o_invalido_se_rechaza(fallo):
    req=entrada();d=req['documento']
    if fallo=='cruzado': d['vertices_cad'][1],d['vertices_cad'][2]=d['vertices_cad'][2],d['vertices_cad'][1]
    if fallo=='unidad': d['unidad']='mm'
    if fallo=='infinito': d['vertices_cad'][0]['x_m']='Infinity'
    if fallo=='formato': d['formato']='dwg'
    if fallo=='giro': d['giro']=90
    if fallo=='confirmacion': d['confirmaciones']=[]
    if fallo=='id': d['vertices_cad'][0]['id']=d['vertices_cad'][1]['id']
    assert C.post('/api/planta/lindero/vista-previa',json=req).status_code==422


def test_aplicar_exige_accion_explicita_y_solo_devuelve_parche_y_registro():
    assert C.post('/api/planta/lindero/aplicar',json=entrada()).status_code==422
    assert C.post('/api/planta/lindero/aplicar',json=entrada(aceptar=False)).status_code==422
    r=C.post('/api/planta/lindero/aplicar',json=entrada(aceptar=True))
    assert r.status_code==200,r.text
    d=r.json()
    assert set(d)=={'lote','revision_lindero','entrada_registro','traza'}
    assert d['revision_lindero']['vertices_aplicados']==d['lote']['vertices']
    assert d['entrada_registro']['autor']=='proyectista' and d['entrada_registro']['respuesta']=='aceptada'
    assert d['revision_lindero']['traza']==d['traza']


def test_archivo_v2_conserva_fuente_y_traza_y_detecta_edicion_sin_perder_conversion():
    parche=C.post('/api/planta/lindero/aplicar',json=entrada(aceptar=True)).json()
    datos=_proyecto();datos['terreno']['lote']=parche['lote'];datos['revision_lindero']=parche['revision_lindero']
    datos['registro']=[parche['entrada_registro']]
    p=modelo.abrir(datos)
    assert vigente(p.revision_lindero,p.terreno.lote.vertices) is True
    doc=p.revision_lindero.documento.model_dump(mode='json')
    convertido=unidades.reescribir(modelo.guardar(p),OTRAS)
    q=modelo.abrir(convertido)
    assert q.revision_lindero.documento.model_dump(mode='json')==doc
    assert q.revision_lindero.traza==p.revision_lindero.traza
    assert vigente(q.revision_lindero,q.terreno.lote.vertices) is True
    assert q.revision_lindero.vertices_aplicados[2].x_m==2000
    q.terreno.lote.vertices[2].x_m+=1
    assert vigente(q.revision_lindero,q.terreno.lote.vertices) is False
    guardado=modelo.guardar(modelo.abrir(json.loads(json.dumps(modelo.guardar(p)))))
    assert guardado==modelo.guardar(p)
    assert Sesion(guardado).ejecutar('leer_proyecto',{})['revision_lindero_vigente'] is True


def test_revision_archivada_no_la_modifica_el_agente():
    from planta.herramientas import ruta_prohibida_al_agente
    assert ruta_prohibida_al_agente('revision_lindero.documento.traslacion_etabs_a_cad_m.x_m')
    assert ruta_prohibida_al_agente('revision_lindero.aplicado_por')


def test_archivo_unificado_conserva_revision_sin_suelo_y_al_cambiar_unidades():
    parche=C.post('/api/planta/lindero/aplicar',json=entrada(aceptar=True)).json()
    datos=_proyecto(grupos=[]);datos['terreno']['suelo']['qadm_kPa']=None
    datos['revision_lindero']=parche['revision_lindero'];datos['terreno']['lote']=parche['lote']
    preparado=C.post('/api/proyecto-planta/archivo/preparar',json={'proyecto':datos})
    assert preparado.status_code==200,preparado.text
    archivo=preparado.json()['archivo']
    assert archivo['borrador'] is True and archivo['revision_lindero']==parche['revision_lindero']
    abierto=C.post('/api/proyecto-planta/archivo/abrir',json=archivo)
    assert abierto.status_code==200 and abierto.json()['proyecto']['revision_lindero']==parche['revision_lindero']
    cm=C.post('/api/proyecto-planta/archivo/unidades',json={'proyecto':datos,'unidades':OTRAS})
    assert cm.status_code==200,cm.text
    convertido=cm.json()['proyecto']
    assert convertido['revision_lindero']['documento']==parche['revision_lindero']['documento']
    assert convertido['revision_lindero']['vertices_aplicados']==convertido['terreno']['lote']['vertices']


def test_paquete_real_de_juliaca_conserva_vertices_aprobados():
    raiz=Path(__file__).resolve().parents[2]
    paquete=json.loads((raiz/'proyectos/Juliaca-lindero-revisado.lindero.json').read_text(encoding='utf-8'))
    al=json.loads((raiz/'docs/datos/lote_juliaca_etabs_2026_11_03.json').read_text(encoding='utf-8'))
    DocumentoLindero.model_validate(paquete)
    d=C.post('/api/planta/lindero/vista-previa',json=entrada(documento=paquete)).json()
    assert d['lote']==al['lote'] and len(d['referencias_etabs'])==29
    assert d['area_m2']==pytest.approx(1194.946719454257,abs=1e-8)
