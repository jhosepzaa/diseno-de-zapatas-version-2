import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from planta import barras, derivacion, modelo, unidades
from planta.importacion import ConfiguracionImportacion, aplicar, candidatos, firma, vista_previa
from etabs.intercambio import leer
from tests.etabs.test_intercambio import C,F,X
from tests.planta.test_unidades_y_lote import OTRAS

ROOT=Path(__file__).resolve().parents[2]


@pytest.fixture(scope='module')
def datos():
    p=json.loads((ROOT/'proyectos/Edificio-4-niveles/proyecto-preparado.zapata.json').read_text(encoding='utf8'))
    cfg=ConfiguracionImportacion.model_validate_json((ROOT/'proyectos/Edificio-4-niveles/geometria-importacion.json').read_text(encoding='utf8'))
    return p,leer(str(F),str(X),C),cfg


def test_38_elementos_71_nudos_traslado_reconstruido_y_conservacion_independiente(datos):
    p,l,cfg=datos; antes=copy.deepcopy(p)
    es,traza,resumen=candidatos(l,cfg)
    assert resumen==dict(apoyos_fuente=71,columnas=24,paños=13,apoyos_sin_seccion=1)
    assert len(es)==38 and p==antes
    col=next(e for e in es if e['id']=='56')
    assert col['x_m']==.15
    # Reconstrucción manual de CM: 15.86101 - 138.1006*0.15 = -4.85408.
    assert col['cargas'][0]['Mx_kNm']==pytest.approx(-4.85408)
    assert next(e for e in es if e['id']=='125')['seccion']==dict(forma='sin_seccion',bx_m=0,by_m=0)
    assert all(next(e for e in es if e['id']==id_)['seccion']['bx_m']==.25 for id_ in ('95','96','105','106','115','116'))
    # Se escribe la suma directamente; no llama a trasladar ni al control probado.
    for tipo in ('CM','CV','SX','SY'):
        fuente=[r for r in l['reacciones_por_apoyo_y_caso']if r['tipo']==tipo]
        for k,xy in [('P_kN',None),('Hx_kN',None),('Hy_kN',None),('Mx_kNm','x_m'),('My_kNm','y_m')]:
            a=sum(r['carga_motor_SI'][k]+(r['carga_motor_SI']['P_kN']*l['apoyos'][r['apoyo']][xy] if xy else 0) for r in fuente)
            b=sum(e['cargas'][('CM','CV','SX','SY').index(tipo)][k]+
                  (e['cargas'][('CM','CV','SX','SY').index(tipo)]['P_kN']*e[xy] if xy else 0) for e in es)
            assert b==pytest.approx(a,abs=1e-8)
    assert all(t['hypotheses'] and t['scope']=='proyecto' for t in traza)
    v=vista_previa(p,l,cfg)
    assert v['puede_aplicar'] and all(f['accion']=='nuevo' for f in v['filas'])


def test_aplicacion_archivo_sin_perdidas_fuente_mz_desconocida_y_actualizacion(datos):
    p,l,cfg=datos; v=vista_previa(p,l,cfg)
    d=aplicar(p,l,cfg,v['revision_proyecto'],v['revision_entrada'])
    assert modelo.guardar(modelo.abrir(json.loads(json.dumps(d))))==d
    archivo=json.loads(d['registro'][-1]['justificacion'])
    assert next(r for r in archivo['lectura']['reacciones_por_apoyo_y_caso']if r['apoyo']=='835' and r['tipo']=='CM')['reaccion_SI']['M3'] is None
    v2=vista_previa(d,l,cfg)
    assert len(v2['filas'])==38 and all(f['accion']=='actualiza' for f in v2['filas'])
    d2=aplicar(d,l,cfg,v2['revision_proyecto'],v2['revision_entrada'])
    assert len(d2['elementos'])==38 and len(d2['registro'])==len(d['registro'])+1


def test_barras_declaradas_prevalecen_y_no_hay_barra_para_escalera(datos):
    p,l,cfg=datos; v=vista_previa(p,l,cfg)
    d=aplicar(p,l,cfg,v['revision_proyecto'],v['revision_entrada'])
    e=next(e for e in d['elementos']if e['id']=='56')
    e.update(vertical_bar='3/4"',vertical_bar_hooked=False,vertical_bar_origin='proyectista',vertical_bar_hooked_origin='proyectista')
    v=vista_previa(d,l,cfg); col=next(f['elemento']for f in v['filas']if f['elemento']['id']=='56')
    assert col['vertical_bar']=='3/4"' and col['vertical_bar_hooked'] is False
    p2=modelo.abrir(d)
    assert barras.efectivos(p2.elemento('125'))['vertical_bar_origin']=='no_aplica'
    muro=next(e for e in p2.elementos if e.tipo=='muro')
    assert barras.efectivos(muro)['vertical_bar'] is None
    muro.confinado=True
    assert barras.efectivos(muro)['vertical_bar']=='SIN_REFUERZO'
    with pytest.raises(derivacion.DerivacionImposible,match='solo se admite'):
        derivacion.peticion_efectiva(p2,'aislada',['125'],{})


def test_vista_obsoleta_conflicto_y_cambio_de_fuente_no_se_aplican(datos):
    p,l,cfg=datos; v=vista_previa(p,l,cfg)
    with pytest.raises(ValueError,match='obsoleta'):
        aplicar({**p,'nombre':'Otra revisión'},l,cfg,v['revision_proyecto'],v['revision_entrada'])
    ajeno=copy.deepcopy(p); ajeno['elementos']=[dict(id='56',tipo='columna',x_m=3,y_m=3,seccion=dict(forma='cuadrada',bx_m=.25,by_m=.25))]
    v2=vista_previa(ajeno,l,cfg)
    assert not v2['puede_aplicar'] and next(f for f in v2['filas']if f['elemento']['id']=='56')['accion']=='conflicto'
    otra=copy.deepcopy(l);otra['fuentes'][0]['sha256']='0'*64
    with pytest.raises(ValueError,match='otros archivos'): vista_previa(p,otra,cfg)


def test_importa_en_otras_unidades_con_el_mismo_valor_fisico(datos):
    p,l,cfg=datos; p=unidades.reescribir(p,OTRAS)
    v=vista_previa(p,l,cfg); assert v['puede_aplicar'],v['errores']
    d=aplicar(p,l,cfg,v['revision_proyecto'],v['revision_entrada'])
    from engine.units.unit_registry import to_si
    e=next(e for e in d['elementos']if e['id']=='56')
    assert to_si(e['cargas'][0]['Mx_kNm'],'moment',d['unidades']['moment'])==pytest.approx(-4.85408)


def test_api_relee_fuentes_y_exige_aceptacion_y_vista_vigente(datos):
    p,l,cfg=datos; c=TestClient(app)
    req=dict(proyecto=p,ruta_f2k=str(F),ruta_excel=str(X),correspondencia=C.model_dump(),configuracion=cfg.model_dump())
    r=c.post('/api/planta/etabs/archivos/vista-previa',json=req)
    assert r.status_code==200,r.text
    v=r.json(); assert v['puede_aplicar']
    req.update(revision_proyecto=v['revision_proyecto'],revision_entrada=v['revision_entrada'])
    assert c.post('/api/planta/etabs/archivos/aplicar',json=req).status_code==422
    req['aceptar']=False
    assert c.post('/api/planta/etabs/archivos/aplicar',json=req).status_code==422
    req['aceptar']=True
    r=c.post('/api/planta/etabs/archivos/aplicar',json=req)
    assert r.status_code==200,r.text
    assert len(r.json()['proyecto']['elementos'])==38


def test_actualizar_preserva_identificadores_y_aprobacion_solo_si_no_cambia_ingenieria(datos):
    p,l,cfg=datos; v=vista_previa(p,l,cfg)
    d=aplicar(p,l,cfg,v['revision_proyecto'],v['revision_entrada'])
    # El identificador visible puede cambiar: la vinculación por fuente permanece.
    next(e for e in d['elementos']if e['id']=='66')['id']='C66'
    c=TestClient(app)
    r=c.post('/api/proyecto-planta/grupos/crear',json=dict(proyecto=d,tipologia='aislada',miembros=['C66']))
    assert r.status_code==200,r.text
    d=r.json()['proyecto'];g=d['grupos'][0]
    g['aprobacion']=dict(estado='aprobado',decidido_en='2026-11-08T00:00:00Z')
    v=vista_previa(d,l,cfg)
    assert all(f['elemento']['id']!='66' for f in v['filas'])
    d2=aplicar(d,l,cfg,v['revision_proyecto'],v['revision_entrada'])
    assert d2['grupos'][0]['aprobacion']['estado']=='aprobado'
    otra=cfg.model_copy(deep=True);otra.columnas['66'].x_m+=.01
    v=vista_previa(d2,l,otra)
    d3=aplicar(d2,l,otra,v['revision_proyecto'],v['revision_entrada'])
    assert d3['grupos'][0]['aprobacion']['estado']=='pendiente'
    assert len({r['id']for r in d3['registro']})==len(d3['registro'])


def test_deriva_muro_confinado_y_escalera_con_el_contrato_real_sin_fake_columna(datos):
    p,l,cfg=datos; v=vista_previa(p,l,cfg)
    d=aplicar(p,l,cfg,v['revision_proyecto'],v['revision_entrada'])
    e=next(e for e in d['elementos']if e['id']=='linea_5_P1');e['confinado']=True
    d['plantillas']['combinada']={'top_cover':{'explicit_mm':50}}
    c=TestClient(app)
    r=c.post('/api/proyecto-planta/grupos/crear',json=dict(proyecto=d,tipologia='combinada',
        miembros=['125','115','linea_5_P1','116']))
    assert r.status_code==200,r.text
    ps=r.json()['proyecto']['grupos'][0]['peticion']['columns']
    assert {p['element_type'] for p in ps}=={'COLUMNA','MURO_ALBANILERIA','APOYO_SIN_SECCION'}
    muro=next(p for p in ps if p['element_type']=='MURO_ALBANILERIA')
    assert muro['vertical_bar']=='SIN_REFUERZO'
    apoyo=next(p for p in ps if p['element_type']=='APOYO_SIN_SECCION')
    assert apoyo['bx_m']==apoyo['by_m']==0 and apoyo['vertical_bar'] is None
    # Validar la petición con la misma API que usará el diseño, sin lanzar un barrido.
    from api.schemas import CombinedDesignRequest
    peticion=r.json()['proyecto']['grupos'][0]['peticion']
    CombinedDesignRequest.model_validate(peticion)
    v1=dict(formato='zapata-proyecto',version=1,tipologia='combinada',guardado_en=None,peticion=copy.deepcopy(peticion))
    migrado=modelo.abrir(v1)
    assert {e.tipo for e in migrado.elementos}=={'columna','muro','apoyo_sin_seccion'}
    assert modelo.exportar_v1(migrado)==v1
    # Un candidato explícito de prueba: se verifica el recorrido, no se aprueba su ingeniería.
    peticion['search'].update(length_min_m=3.5,length_max_m=3.5,width_min_m=2.75,width_max_m=2.75,
                             h_min_m=.75,h_max_m=.75)
    diseno=c.post('/api/design-combined',json=peticion)
    assert diseno.status_code==200,diseno.text
    assert diseno.json()['evaluated_count']>=1
