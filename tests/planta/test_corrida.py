"""Contrato de corrida: nudos únicos, resultante global, archivo y motor real."""
import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.units.unit_registry import to_si
from planta import corrida, derivacion, evaluacion, modelo, unidades
from tests.planta.test_unidades_y_lote import OTRAS

ROOT = Path(__file__).resolve().parents[2]
CLIENTE = TestClient(app)


def importado():
    return json.loads((ROOT / 'proyectos/Edificio-4-niveles/proyecto-importado.zapata.json').read_text(encoding='utf8'))


def individual(declaracion='CUERPO_RIGIDO'):
    v1 = json.loads((ROOT / 'ui/e2e/fixtures/corrida.zapata.json').read_text(encoding='utf8'))
    v1['peticion']['strip']['rigid_body_declaration'] = declaracion
    return v1


def sintetico(declaracion='CUERPO_RIGIDO'):
    p = modelo.guardar(modelo.abrir(individual(declaracion)))
    p['terreno']['lote'] = {'vertices': [dict(x_m=x,y_m=y) for x,y in [(-5,-5),(25,-5),(25,5),(-5,5)]]}
    p['grupos'][0]['aprobacion'] = {'estado':'aprobado','decidido_en':'2026-11-08T00:00:00Z'}
    return unidades.regenerar_peticiones(p)


def test_compatibilidad_individual_y_archivo_sin_perdidas():
    v1 = individual()
    p = modelo.abrir(v1)
    assert p.grupos[0].tipologia == 'corrida'
    assert modelo.exportar_v1(p) == v1
    assert modelo.guardar(modelo.abrir(modelo.guardar(p))) == modelo.guardar(p)
    d = sintetico()
    assert d['grupos'][0]['peticion']['strip']['wall_thickness_m'] == .15
    assert 'combination_definitions' not in d['grupos'][0]['peticion']


def test_lineas_originales_y_resultante_reconstruida_sin_llamar_al_traslado():
    p = modelo.abrir(importado())
    opciones = corrida.lineas(p)
    assert [l['nudos'] for l in opciones] == [26,26,4,4,4]
    assert all(l['error'] is None for l in opciones)
    for l in opciones:
        cols, _ = corrida.columnas(p,l['miembros'])
        assert len({c.id for c in cols}) == len(cols)
        assert all(c.element_type in ('COLUMNA','APOYO_SIN_SECCION') for c in cols)
        assert not any('_P' in c.id for c in cols)  # nunca sumar también los paños
        archivo = json.loads(next(r for r in reversed(p.registro) if r.accion=='importar_f2k_excel').justificacion)['lectura']
        fuente = next(g for g in archivo['agrupacion_geometrica']['lineas'] if g['id']==l['linea'])
        for tipo in ('CM','CV','SX','SY'):
            rs = [r for r in archivo['reacciones_por_apoyo_y_caso'] if r['apoyo'] in fuente['apoyos'] and r['tipo']==tipo]
            for k,xy in [('P_kN',None),('Hx_kN',None),('Hy_kN',None),('Mx_kNm','x_m'),('My_kNm','y_m')]:
                esperado = sum(r['carga_motor_SI'][k] + (r['carga_motor_SI']['P_kN']*archivo['apoyos'][r['apoyo']][xy] if xy else 0) for r in rs)
                real = 0
                for c in cols:
                    v = next(v for v in c.casos if v['name']==tipo)
                    real += v[k] + (v['P_kN']*(c.x if xy=='x_m' else c.y) if xy else 0)
                assert real == pytest.approx(esperado,abs=1e-8)


def crear(p, linea='linea_1', peticion=None):
    return CLIENTE.post('/api/planta/corridas/crear',json=dict(proyecto=p,linea=linea,peticion=peticion or {
        'search': {'auto_ranges': True}, 'top_cover': {'case':'contacto_suelo_barras_pequenas'},
        'strip': {'rigid_body_declaration':'NO_EVALUADA'}}))


def test_crear_pendiente_declaraciones_no_inventadas_y_coherencia_422():
    p = importado()
    r = crear(p)
    assert r.status_code == 200,r.text[:500]
    d = r.json()['proyecto']; g=d['grupos'][0]
    assert g['aprobacion']['estado']=='pendiente'
    assert len(g['miembros'])==11 and len(g['peticion']['columns'])==26
    assert g['peticion']['strip']['rigid_body_declaration']=='NO_EVALUADA'
    assert g['peticion']['strip']['wall_vertical_bar'] is None
    assert g['peticion']['search']['first_column_edge_distance_m'] is None
    assert p['grupos']==[]
    assert modelo.guardar(modelo.abrir(d)) == d
    assert crear(d).status_code==422
    adulterado=copy.deepcopy(d);adulterado['grupos'][0]['peticion']['columns'].append(copy.deepcopy(g['peticion']['columns'][-1]))
    assert CLIENTE.post('/api/planta/proyecto/abrir',json=adulterado).status_code==422
    adulterado=copy.deepcopy(d);adulterado['grupos'][0]['peticion']['strip']['wall_thickness_m']=.20
    assert CLIENTE.post('/api/planta/proyecto/abrir',json=adulterado).status_code==422
    sin=crear(p,peticion={'search':{},'strip':{}})
    assert sin.status_code==422 and 'top_cover' in sin.text


def test_rechaza_distribucion_vieja_linea_parcial_y_mezcla_de_lineas():
    p=modelo.abrir(importado()); l=corrida.lineas(p)[0]
    with pytest.raises(derivacion.DerivacionImposible,match='completa'):
        corrida.columnas(p,l['miembros'][:-1])
    with pytest.raises(derivacion.DerivacionImposible,match='una sola'):
        corrida.columnas(p,l['miembros']+['linea_2_P1'])
    p.elemento('linea_1_P1').cargas[0].P_kN += 1
    with pytest.raises(derivacion.DerivacionImposible,match='editadas'):
        corrida.columnas(p,l['miembros'])


def test_confinamiento_confirmado_y_renombrado_no_pierden_identidad():
    p=importado()
    for e in p['elementos']:
        if e['tipo']=='muro' and e['linea_fuente']=='linea_1': e['confinado']=True
    next(e for e in p['elementos'] if e['id']=='56')['id']='Columna-56'
    r=crear(p); assert r.status_code==200,r.text[:300]
    g=r.json()['proyecto']['grupos'][0]
    assert g['peticion']['strip']['wall_vertical_bar']=='SIN_REFUERZO'
    assert 'Columna-56' in [c['label'] for c in g['peticion']['columns']]


def test_unidades_de_nudos_espesor_y_archivo_SI():
    d=crear(importado()).json()['proyecto']
    otro=unidades.reescribir(d,OTRAS)
    g=otro['grupos'][0]
    assert g['peticion']['strip']['wall_thickness_m']==pytest.approx(13)
    assert len(g['peticion']['columns'])==26
    assert otro['registro'][0]['justificacion']==d['registro'][0]['justificacion']
    col=next(c for c in g['peticion']['columns'] if c['label']=='56')
    assert to_si(col['load_cases'][0]['Mx_kNm'],'moment',OTRAS['moment'])==pytest.approx(-4.85408,rel=1e-5)


def test_motor_real_lote_interferencias_traza_y_sin_rigidez_no_conforme():
    d=sintetico(); p=modelo.abrir(d); g=p.grupos[0]
    ev=evaluacion.evaluar(p,g.id,g.tipologia,g.miembros,g.peticion)
    assert ev.elegida and ev.rotulo=='CONFORME'
    assert ev.resultado.tipologia=='corrida'
    assert ev.huellas and ev.traza[0].id=='G1.nudos_corrida'
    assert all(t.hypotheses for t in ev.traza)
    sin=sintetico('NO_EVALUADA'); g2=modelo.abrir(sin).grupos[0]
    ev2=evaluacion.evaluar(modelo.abrir(sin),g2.id,g2.tipologia,g2.miembros,g2.peticion)
    assert ev2.rotulo=='NO VERIFICADA'
    # Misma geometría del motor situada desde el primer nudo, que no es una columna física.
    h=ev.huellas[0].vertices
    assert min(x for x,y in h)==pytest.approx(-ev.elegida.fila['first_column_edge_distance_m'])
    r=CLIENTE.post('/api/planta/corridas/disenar',json={'proyecto':d})
    assert r.status_code==200,r.text[:300]
    assert r.json()['grupos']['G1']['tipologia']=='corrida' and r.json()['piezas']['G1']
    assert r.json()['status_label']=='CONFORME'


def test_corta_no_asciende_a_corrida_y_respuesta_rechazada_legible():
    d=crear(importado(),'linea_3').json()['proyecto']
    g=d['grupos'][0];g['aprobacion']={'estado':'aprobado','decidido_en':'2026-11-08T00:00:00Z'}
    g['peticion']['search'].update(auto_ranges=False,length_min_m=3,length_max_m=3,width_min_m=1,width_max_m=1,h_min_m=.5,h_max_m=.5)
    r=CLIENTE.post('/api/planta/corridas/disenar',json={'proyecto':d})
    assert r.status_code==200,r.text[:400]
    f=r.json()['grupos'][g['id']]
    assert f['status_label']=='RECHAZADA' and f['rechazos']['motivos']
