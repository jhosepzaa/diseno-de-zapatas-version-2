import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.results.status import CheckStatus
from engine.units.unit_registry import to_si
from planta import doble_lindero as dl, modelo, unidades
from tests.planta.test_unidades_y_lote import OTRAS

ROOT=Path(__file__).resolve().parents[2]
C=TestClient(app)


def proyecto_actual():
    """Geometría importada con la política explícita previa a los defaults del 12-11."""
    d = json.loads((ROOT/'proyectos/Edificio-4-niveles/proyecto-importado.zapata.json').read_text(encoding='utf8'))
    d['plantillas']['doble_lindero'].pop('preliminares_habilitados',None)
    d['registro'] = [r for r in d['registro'] if r['accion']!='autorizar_criterios_preliminares']
    return d


def proyecto():
    """Archivo histórico de ocho conexiones anterior a la decisión V3-e."""
    d = proyecto_actual()
    d['plantillas']['doble_lindero'] = json.loads(Path(__file__).with_name('plantilla_doble_pre_v3.json').read_text())
    d['registro'] = [r for r in d['registro'] if r['accion']!='sincronizar_v1_v3']
    return d


def preview(d=None):
    r=C.post('/api/planta/doble-lindero/vista-previa',json={'proyecto':d or proyecto()})
    assert r.status_code==200,r.text[:500]
    return r.json()


def declarada(d=None):
    """Solo fixture de prueba: no se incorpora al proyecto ni completa datos del usuario."""
    p=preview(d)['peticion']
    p['top_cover']={'case':'contacto_suelo_barras_pequenas'}
    for v in p['beams']:
        v['beam'].update(d_m=v['beam']['h_m']-.08,support_mode='SIN_APOYO',self_weight_mode='DESPRECIADO')
    p['search'].update(max_systems=1,h_min_m=.8,h_max_m=.8)
    return p


def test_conexion_56_nudos_26_miembros_y_faltantes_sin_inventarlos():
    d=proyecto();antes=copy.deepcopy(d);v=preview(d);p=v['peticion']
    assert len(v['miembros'])==26
    assert len(p['line_a']['columns'])==len(p['line_b']['columns'])==26
    assert len(p['beams'])==8 and not v['puede_crear']
    assert any('.d_m' in f for f in v['datos_faltantes'])
    assert all('d_m' not in b['beam'] and 'self_weight_mode' not in b['beam'] for b in p['beams'])
    assert all(not c['tension_punching_declared'] for l in ('line_a','line_b') for c in p[l]['columns'])
    assert p['line_a']['strip']['wall_vertical_bar'] is None
    assert p['soil']['FS_sliding_required']==1.25
    assert d==antes and d['grupos']==[]
    # 2,65 m y 6,60 m medidos en los centros CAD, no los 2,80/6,90 del modelo fuente.
    assert [b['axis_distance_m'] for b in p['beams']]==pytest.approx([2.65]*4+[6.6]*4)
    assert [b['beam']['h_m'] for b in p['beams']]==pytest.approx([.378571428571]*4+[.942857142857]*4)
    assert all(b['beam']['b_m']==.25 for b in p['beams'])
    assert all(t['scope']=='proyecto' and t['hypotheses'] and t['result_unit']=='m' for t in v['predimensionamiento'])


@pytest.mark.parametrize('archivo_proyecto', [proyecto, proyecto_actual])
def test_resultante_original_independiente_para_224_vectores_sin_sumar_panos(archivo_proyecto):
    d=archivo_proyecto();p=preview(d)['peticion']
    archivo=json.loads(next(r['justificacion'] for r in reversed(d['registro']) if r['accion']=='importar_f2k_excel'))['lectura']
    columnas=p['line_a']['columns']+p['line_b']['columns']+[v['far_footing'] for v in p['beams'] if v.get('far_footing')]
    columnas += [c for linea in p.get('far_lines', []) for c in linea['columns']]
    assert len(columnas)==56 and len({c['label'] for c in columnas})==56
    assert not any('_P' in c['label'] for c in columnas)
    por={e['id']:e for e in d['elementos']}
    ids={c['label'].removeprefix('nudo:') for c in columnas}
    for tipo in ('CM','CV','SX','SY'):
        rs=[r for r in archivo['reacciones_por_apoyo_y_caso'] if r['apoyo'] in ids and r['tipo']==tipo]
        assert len(rs)==56
        for componente,coord in [('P_kN',None),('Mx_kNm','x_m'),('My_kNm','y_m'),('Hx_kN',None),('Hy_kN',None)]:
            esperado=sum(r['carga_motor_SI'][componente]+(r['carga_motor_SI']['P_kN']*archivo['apoyos'][r['apoyo']][coord] if coord else 0) for r in rs)
            real=0
            for c in columnas:
                k=next(k for k in c['load_cases'] if k['name']==tipo)
                if c in p['line_a']['columns'] or c in p['line_b']['columns']:
                    x,y=c['transverse_offset_m'],c['distance_from_first_m']
                else:x,y=por[c['label']]['x_m'],por[c['label']]['y_m']
                real+=k[componente]+(k['P_kN']*(x if coord=='x_m' else y) if coord else 0)
            assert real==pytest.approx(esperado,abs=1e-7)


def test_cruces_L8_de_los_ejes_reales_no_se_silencian():
    p=preview()['peticion']
    from api.mapping import build_beam_spec
    from api.schemas import ConnectingBeamInput,UnitsInput
    from engine.foundation.double_edge import BeamTie,BeamCrossing,beam_crossing_entry
    vistos={}
    for v in p['beams']:
        # Fixture de sección para revisar únicamente la geometría, sin diseñar.
        b=build_beam_spec(ConnectingBeamInput(**{**v['beam'],'d_m':.2,'support_mode':'SIN_APOYO','self_weight_mode':'DESPRECIADO'}),UnitsInput())
        t=BeamTie(label=v['label'],column_a='a',column_b='b',axis_distance_m=v['axis_distance_m'],beam=b,
                  crossings=[BeamCrossing(**c) for c in v['crossings']])
        e=beam_crossing_entry(t);vistos[v['label']]=e
    assert vistos['Eje3'].status is CheckStatus.NOT_VERIFIED
    assert '106' in vistos['Eje3'].equation_substituted and '116' in vistos['Eje3'].equation_substituted
    for eje,id_ in [('Eje4','71'),('Eje5','66'),('Eje6','96')]:
        assert vistos[eje].status is CheckStatus.NOT_VERIFIED and id_ in vistos[eje].equation_substituted


def test_calle_no_se_convierte_en_conforme_y_no_lanza_motor_sin_necesidad(monkeypatch):
    from planta import motor
    def prohibido(*a,**k):raise AssertionError('No debe ejecutar una búsqueda imposible por contención')
    monkeypatch.setattr(motor,'disenar',prohibido)
    d=proyecto();p=preview(d)['peticion']
    r=C.post('/api/planta/doble-lindero/probar',json={'proyecto':d,'peticion':p})
    assert r.status_code==200,r.text[:500]
    f=r.json()['evaluacion']
    assert f['status_label']=='RECHAZADA' and f['estado_motor'] is None
    assert f['aceptadas_por_el_motor']==0
    # Reconstrucción escrita a mano: centro Y=0, L=1 m → y_min=-0,5;
    # lindero -0,125: invasión 0,375 m. No llama al constructor de huellas.
    t=preview(d)['contencion_previa']
    assert any(x['status']=='FAIL' and '79' in x['id'] for x in t)
    assert any(x['status']=='FAIL' and '84' in x['id'] for x in t)
    assert .5-.125==pytest.approx(.375)


def test_unidades_reescribe_plantilla_y_nudos_archivados_siguen_SI():
    d=proyecto();otro=unidades.reescribir(d,OTRAS);v=preview(otro)
    assert v['peticion']['beams'][0]['axis_distance_m']==pytest.approx(265)
    b=v['peticion']['beams'][0]['beam']
    assert to_si(b['h_m'],'length',OTRAS['length'])==pytest.approx(2.65/7,rel=5e-6)
    assert b['b_m']==25
    assert any(t['status']=='FAIL' for t in v['contencion_previa'])
    assert otro['registro'][0]['justificacion']==d['registro'][0]['justificacion']


def test_creacion_pendiente_archivo_coherente_422_y_revision_obsoleta():
    d=proyecto();p=declarada(d)
    v=C.post('/api/planta/doble-lindero/vista-previa',json={'proyecto':d,'peticion':p}).json()
    assert v['puede_crear']
    cuerpo=dict(proyecto=d,peticion=v['peticion'],revision_proyecto=v['revision_proyecto'],revision_peticion=v['revision_peticion'])
    r=C.post('/api/planta/doble-lindero/crear',json=cuerpo)
    assert r.status_code==200,r.text[:500]
    archivo=r.json()['proyecto'];g=archivo['grupos'][0]
    assert g['tipologia']=='doble_lindero' and g['aprobacion']['estado']=='pendiente'
    assert modelo.guardar(modelo.abrir(archivo))==archivo
    mal=copy.deepcopy(archivo);mal['grupos'][0]['peticion']['beams'][0]['crossings']=[]
    assert C.post('/api/planta/proyecto/abrir',json=mal).status_code==422
    cuerpo['revision_peticion']='otra'
    assert C.post('/api/planta/doble-lindero/crear',json=cuerpo).status_code==422
    g['aprobacion']={'estado':'aprobado','decidido_en':'2026-11-09T00:00:00-05:00'}
    r=C.post('/api/planta/corridas/disenar',json={'proyecto':archivo})
    assert r.status_code==200 and r.json()['grupos'][g['id']]['status_label']=='RECHAZADA'


def test_no_duplica_conexiones_ni_ensancha_viga_por_su_cuenta():
    p=modelo.abrir(proyecto());base=copy.deepcopy(p.plantillas['doble_lindero'])
    base['beams'][0]['beam']['b_m']=.35
    with pytest.raises(ValueError,match='ancho'):dl.derivar(p,dl.miembros(p,base),base)
    base=copy.deepcopy(p.plantillas['doble_lindero']);base['beams'].append(copy.deepcopy(base['beams'][0]))
    with pytest.raises(ValueError,match='dos veces|repiten'):dl.derivar(p,dl.miembros(p,base),base)


def test_predimensionamiento_requiere_regla_de_este_proyecto_y_conserva_d_pendiente():
    p=modelo.abrir(proyecto());base=p.plantillas['doble_lindero']
    r=dl.predimensionar(p,base)
    assert [v['beam']['h_m'] for v in r['beams']]==pytest.approx([.378571428571]*4+[.942857142857]*4)
    assert all(v['beam']['b_m']==.25 and 'd_m' not in v['beam'] for v in r['beams'])
    p.registro=[]
    with pytest.raises(ValueError,match='declaración'):dl.predimensionar(p,base)


def test_guardar_declaraciones_incompletas_no_crea_ni_aprueba_grupos():
    d=proyecto();p=preview(d)['peticion'];p['beams'][0]['beam']['d_m']=.2
    r=C.post('/api/planta/doble-lindero/guardar-plantilla',json={'proyecto':d,'peticion':p})
    assert r.status_code==200,r.text[:400]
    j=r.json();assert j['datos_faltantes'] and not j['proyecto']['grupos']
    t=j['proyecto']['plantillas']['doble_lindero']
    assert 'columns' not in t['line_a'] and 'crossings' not in t['beams'][0]
    assert t['beams'][0]['beam']['d_m']==.2
    assert j['proyecto']['registro'][-1]['autor']=='proyectista'


def test_L9_es_de_cada_elemento_no_predeterminada_ni_perdida_en_actualizacion():
    p=proyecto();next(e for e in p['elementos'] if e['id']=='56')['tension_punching_declared']=True
    v=preview(p)['peticion']
    assert next(c for c in v['line_a']['columns'] if c['label']=='56')['tension_punching_declared']
    assert not next(c for c in v['line_b']['columns'] if c['label']=='61')['tension_punching_declared']


def test_L9_no_agrega_declaracion_a_archivos_historicos_y_permite_retirarla():
    from tests.planta.test_derivacion import _proyecto_con_grupo
    d=_proyecto_con_grupo();g=d['grupos'][0]
    assert g['tipologia']=='combinada'
    d=unidades.regenerar_peticiones(d)
    assert all('tension_punching_declared' not in c for c in d['grupos'][0]['peticion']['columns'])
    e=next(e for e in d['elementos'] if e['id']==g['miembros'][0]);e['tension_punching_declared']=True
    d=unidades.regenerar_peticiones(d)
    assert d['grupos'][0]['peticion']['columns'][0]['tension_punching_declared']
    next(e for e in d['elementos'] if e['id']==g['miembros'][0])['tension_punching_declared']=False
    d=unidades.regenerar_peticiones(d)
    assert 'tension_punching_declared' not in d['grupos'][0]['peticion']['columns'][0]


def test_motor_real_y_huellas_con_referencia_global_no_centrada_en_cero():
    from tests.test_fase13_doble_lindero_sistema import _peticion
    from api.schemas import DoubleEdgeDesignRequest
    from planta.motor import disenar
    from planta import geometria
    datos=_peticion();elementos=[]
    for nombre,traslacion in [('line_a',0),('line_b',7.3)]:
        l=datos[nombre]
        l['columns'].sort(key=lambda c:c['distance_from_first_m'])
        for c in l['columns']:
            c['transverse_offset_m']+=traslacion
            n=c.get('element_type')=='APOYO_SIN_SECCION'
            elementos.append(dict(id=c['label'],tipo='apoyo_sin_seccion' if n else 'columna',linea_fuente=l['label'],
                x_m=c['transverse_offset_m'],y_m=c['distance_from_first_m'],
                seccion=dict(forma='sin_seccion' if n else 'rectangular',bx_m=c['bx_m'],by_m=c['by_m'])))
    p=modelo.Proyecto.model_validate(dict(materiales=datos['materials'],terreno=dict(suelo=datos['soil'],
        lote=dict(vertices=[dict(x_m=x,y_m=y) for x,y in [(-1,-1),(9,-1),(9,12),(-1,12)]])),elementos=elementos))
    dto=DoubleEdgeDesignRequest.model_validate(datos)
    r=disenar('doble_lindero',dto)
    assert r.aceptadas and r.error is None
    f=r.aceptadas[0].fila;hs=dl.huellas(p,dto,f)
    assert len(hs)==4
    # Dos linderos en X=0 y X=7,3. Ejes de columnas X=0,2 y X=7,1 → 6,9 m.
    # Las dos corridas llegan a esos bordes y el vano libre queda entre sus caras.
    assert min(x for x,y in hs[0].vertices)==pytest.approx(0)
    assert max(x for x,y in hs[1].vertices)==pytest.approx(7.3)
    for h,v in zip(hs[2:],f['beams']):
        vano=max(x for x,y in h.vertices)-min(x for x,y in h.vertices)
        assert vano==pytest.approx(7.3-f['width_a_m']-f['width_b_m'])
        assert vano==pytest.approx(v['clear_span_m'])
    ts=r.respuesta['top'][0]['trace']
    assert len({(t['scope'],t['id']) for t in ts})==len(ts)
    assert all(t['hypotheses'] for t in ts)
    assert r.aceptadas[0].status_label==f['status_label']
