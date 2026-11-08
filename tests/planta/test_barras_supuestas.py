import copy
import json
import pytest
from fastapi.testclient import TestClient
from api.server import app
from planta import barras,modelo,derivacion,unidades
from tests.planta.test_modelo import _columna,_proyecto,_peticion_aislada
from tests.planta.test_unidades_y_lote import OTRAS


def test_supuesto_por_campo_y_declaracion_false_prevalecen_sin_mutar():
    e=modelo.Elemento.model_validate(_columna('C1',2,2)); antes=e.model_dump()
    r=barras.efectivos(e)
    assert (r['vertical_bar'],r['vertical_bar_hooked'])==('1/2"',True)
    assert r['vertical_bar_origin']==r['vertical_bar_hooked_origin']=='supuesto_agente'
    assert e.model_dump()==antes
    e.vertical_bar='3/4"'; e.vertical_bar_hooked=False
    r=barras.efectivos(e)
    assert (r['vertical_bar'],r['vertical_bar_hooked'])==('3/4"',False)
    assert r['vertical_bar_origin']==r['vertical_bar_hooked_origin']=='proyectista'


def test_derivacion_usa_supuesto_sin_heredar_barra_de_plantilla_y_archivo_compatible():
    p=modelo.abrir(_proyecto())
    base=_peticion_aislada(); base['column']['vertical_bar']='3/4"'
    r=derivacion.peticion_efectiva(p,'aislada',['C1'],base)
    assert (r['column']['vertical_bar'],r['column']['vertical_bar_hooked'])==('1/2"',True)
    d=modelo.guardar(p); d['grupos'][0]['peticion']=r
    assert modelo.abrir(d).elemento('C1').vertical_bar is None
    modelo.abrir(unidades.reescribir(d,OTRAS))


def test_declaracion_individual_global_catalogo_y_aceptacion_obligatoria():
    c=TestClient(app); es=[_columna('C1',2,2),_columna('C2',8,2)]; antes=copy.deepcopy(es)
    req={'elementos':es,'ids':['C1'],'barra':'3/4"','gancho':False,'aceptar':True}
    r=c.post('/api/planta/barras/declarar',json=req)
    assert r.status_code==200,r.text
    d=r.json()
    assert d['elementos'][0]['vertical_bar']=='3/4"' and d['elementos'][0]['vertical_bar_hooked'] is False
    assert d['elementos'][0]['vertical_bar_origin']=='proyectista'
    assert d['elementos'][1]['vertical_bar'] is None and es==antes
    req.update(ids=None,todos=True,barra='5/8"',gancho=None)
    req['elementos']=d['elementos']
    d=c.post('/api/planta/barras/declarar',json=req).json()
    assert all(e['vertical_bar']=='5/8"' for e in d['elementos'])
    assert d['elementos'][0]['vertical_bar_hooked'] is False and d['elementos'][1]['vertical_bar_hooked'] is None
    req['barra']='inventada'; assert c.post('/api/planta/barras/declarar',json=req).status_code==422
    req['barra']='1/2"'; req.pop('aceptar'); assert c.post('/api/planta/barras/declarar',json=req).status_code==422


def test_origen_supuesto_explicito_se_conserva_en_archivo_y_unidades():
    d=_proyecto(grupos=[])
    d['elementos'][0].update(vertical_bar='5/8"',vertical_bar_hooked=True,
        vertical_bar_origin='supuesto_agente',vertical_bar_hooked_origin='supuesto_agente')
    p=modelo.abrir(d); nuevo=unidades.reescribir(modelo.guardar(p),OTRAS)
    e=modelo.abrir(nuevo).elemento('C1')
    assert barras.efectivos(e)['vertical_bar_origin']=='supuesto_agente'
    assert modelo.guardar(modelo.abrir(json.loads(json.dumps(modelo.guardar(p)))))==modelo.guardar(p)


def test_anclaje_real_con_gancho_y_motor_directo_sin_dato_no_cambia():
    p=_peticion_aislada()
    p['search']={'B_min_m':2.5,'B_max_m':2.5,'B_step_m':.1,'L_min_m':2.5,'L_max_m':2.5,'L_step_m':.1,
                 'h_min_m':.5,'h_max_m':.5,'h_step_m':.05}
    c=TestClient(app)
    for barra,gancho,esperado in [('1/2"',True,'PASS'),(None,None,'NO VERIFICADO')]:
        p['column'].update(vertical_bar=barra,vertical_bar_hooked=gancho)
        r=c.post('/api/design',json=p)
        assert r.status_code==200,r.text
        assert r.json()['top'],r.text
        traza=r.json()['top'][0]['trace']
        assert next(t for t in traza if t['id']=='anchorage')['status']==esperado
