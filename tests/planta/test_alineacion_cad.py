"""Control manual independiente: escala 2, giro +90°, origen (10,20) -> (5,7).

El rectángulo CAD 2×4 pasa a 4×8: área 32 m², perímetro 24 m.
Los resultados esperados se escriben aquí, sin llamar al ajuste para obtenerlos.
"""
import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.server import app
from planta.alineacion import diagnostico, estimar, transformar
from planta.lindero_modelo import AlineacionCAD, CorrespondenciaCAD, DocumentoLindero
from planta import modelo, unidades
from tests.planta.test_lindero_revision import documento, entrada
from tests.planta.test_modelo import _proyecto
from tests.planta.test_unidades_y_lote import OTRAS

C = TestClient(app)


def referencias():
    return [CorrespondenciaCAD(id=str(i), fuente=f'CAD {i} / apoyo {i}', cad={'x': x, 'y': y},
                               proyecto_m={'x_m': X, 'y_m': Y})
            for i, (x, y, X, Y) in enumerate([(10,20,5,7), (12,20,5,11), (10,24,-3,7)])]


def doc_girado():
    d = documento()
    d['vertices_cad'] = [{'id': str(i), 'handle': str(i), 'x_m': x, 'y_m': y}
                         for i, (x,y) in enumerate([(10,20),(12,20),(12,24),(10,24)])]
    d['alineacion'] = estimar(referencias()).model_dump(mode='json')
    d['frente'] = ['0','1']
    return d


def test_escala_giro_y_origen_se_reconstruyen_a_mano():
    a = estimar(referencias())
    assert a.escala_m_por_unidad == pytest.approx(2)
    assert a.giro_grados == pytest.approx(90)
    assert transformar(a,10,20) == pytest.approx((5,7))
    assert transformar(a,12,24) == pytest.approx((-3,11))
    diag = diagnostico(a)
    assert diag['rms_m'] == pytest.approx(0,abs=1e-12)
    assert len(diag['residuos']) == 3
    t = diag['traza']
    assert t['scope'] == 'proyecto' and t['status'] == 'INFO'
    assert t['equation_symbolic'] and t['equation_substituted'] and t['hypotheses'] and t['code_reference']


def test_dos_puntos_permiten_estimacion_pero_advierten_falta_de_redundancia():
    a = estimar(referencias()[:2])
    assert a.escala_m_por_unidad == pytest.approx(2)
    assert any('redundante' in v for v in diagnostico(a)['avisos'])


def test_cad_en_milimetros_no_se_trata_como_metros_ni_se_deforma():
    refs = referencias()
    for r in refs:
        r.cad.x *= 1000
        r.cad.y *= 1000
    a = estimar(refs)
    assert a.escala_m_por_unidad == pytest.approx(.002)
    assert transformar(a,12000,24000) == pytest.approx((-3,11))
    # Una referencia discrepante permanece en la evaluación; no se elimina.
    refs[2].proyecto_m.x_m += .2
    d = diagnostico(estimar(refs))
    assert len(d['residuos']) == 3 and d['error_maximo_m'] > .01


@pytest.mark.parametrize('fallo', ['una', 'iguales_cad', 'iguales_modelo', 'id_repetido'])
def test_referencias_degeneradas_no_generan_transformacion(fallo):
    r = referencias()
    if fallo == 'una': r = r[:1]
    if fallo == 'iguales_cad':
        for v in r: v.cad = r[0].cad.model_copy()
    if fallo == 'iguales_modelo':
        for v in r: v.proyecto_m = r[0].proyecto_m.model_copy()
    if fallo == 'id_repetido': r[1].id = r[0].id
    res = C.post('/api/planta/lindero/estimar-alineacion', json={'referencias': [v.model_dump() for v in r]})
    assert res.status_code == 422


@pytest.mark.parametrize('campo,valor', [('escala_m_por_unidad',0), ('escala_m_por_unidad',-1),
                                        ('giro_grados','Infinity')])
def test_transformacion_no_finita_o_escala_no_positiva_rechazada(campo,valor):
    d = doc_girado(); d['alineacion'][campo] = valor
    assert C.post('/api/planta/lindero/vista-previa',json=entrada(documento=d)).status_code == 422


def test_una_estimacion_debe_conservar_sus_referencias():
    d = doc_girado(); d['alineacion']['referencias'] = []
    assert C.post('/api/planta/lindero/vista-previa',json=entrada(documento=d)).status_code == 422


def test_correccion_manual_sin_referencias_no_afirma_error_cero():
    d=doc_girado(); d['alineacion'].update(procedencia='corregida',referencias=[])
    r=C.post('/api/planta/lindero/vista-previa',json=entrada(documento=d))
    assert r.status_code==200,r.text
    ajuste=r.json()['ajuste']
    assert ajuste['rms_m'] is None and ajuste['error_maximo_m'] is None
    assert ajuste['traza']['result_value']==0 and ajuste['traza']['result_unit']=='referencias'


def test_vista_si_y_en_centimetros_area_frente_y_aceptacion_explicita():
    d = doc_girado(); anterior = copy.deepcopy(d)
    r = C.post('/api/planta/lindero/vista-previa',json=entrada(documento=d))
    assert r.status_code == 200,r.text
    v = r.json()
    for p, esperado in zip(v['lote']['vertices'],[(5,7),(5,11),(-3,11),(-3,7)]):
        assert (p['x_m'],p['y_m']) == pytest.approx(esperado)
    assert v['area_m2'] == pytest.approx(32) and v['perimetro_m'] == pytest.approx(24)
    assert v['frente'] == ['0','1'] and d == anterior
    cm = C.post('/api/planta/lindero/vista-previa',json=entrada(documento=d,unidades={'length':'cm'})).json()
    assert cm['lote']['vertices'][0] == pytest.approx({'x_m':500,'y_m':700})
    assert cm['area_m2'] == pytest.approx(32) and cm['documento'] == v['documento']
    assert C.post('/api/planta/lindero/aplicar',json=entrada(documento=d)).status_code == 422
    assert len({(t['scope'],t['id']) for t in v['traza']}) == len(v['traza'])


def test_calle_no_puede_identificar_diagonal_o_vertice_inexistente():
    for frente in [['0','2'], ['0','Z'], ['0','0']]:
        d = doc_girado(); d['frente'] = frente
        with pytest.raises(ValidationError): DocumentoLindero.model_validate(d)


def test_corregir_transformacion_muestra_desajuste_sin_alterar_referencias():
    a = estimar(referencias())
    a = AlineacionCAD.model_validate({**a.model_dump(), 'escala_m_por_unidad': 1, 'procedencia':'corregida'})
    d = diagnostico(a)
    assert d['rms_m'] > 1 and len(d['residuos']) == 3
    assert a.referencias == referencias()


def test_paquete_real_cuatro_niveles_es_importable_sin_suelo_y_no_importa_apoyos():
    raiz = Path(__file__).resolve().parents[2]
    d = json.loads((raiz/'proyectos/Edificio-4-niveles-lindero.lindero.json').read_text(encoding='utf-8'))
    r = C.post('/api/planta/lindero/aplicar',json=entrada(documento=d,aceptar=True))
    assert r.status_code == 200,r.text
    p = r.json()
    assert set(p) == {'lote','revision_lindero','entrada_registro','traza'}
    assert len(p['revision_lindero']['documento']['apoyos_etabs']) == 71
    v = C.post('/api/planta/lindero/vista-previa',json=entrada(documento=d)).json()
    assert v['area_m2'] == pytest.approx(129.5)
    assert v['perimetro_m'] == pytest.approx(51)
    for q, esperado in zip(v['lote']['vertices'], [(-.05,-.125),(6.95,-.125),(6.95,18.375),(-.05,18.375)]):
        assert (q['x_m'], q['y_m']) == pytest.approx(esperado)
    assert v['ajuste']['rms_m'] < 1e-10
    assert v['frente'] == ['L1','L2']
    datos = _proyecto(grupos=[],elementos=[])
    datos['terreno']['lote'] = p['lote']; datos['revision_lindero'] = p['revision_lindero']
    original = modelo.guardar(modelo.abrir(datos))
    convertido = unidades.reescribir(original, OTRAS)
    assert convertido['revision_lindero']['documento'] == original['revision_lindero']['documento']
    assert convertido['revision_lindero']['vertices_aplicados'] == convertido['terreno']['lote']['vertices']
    assert modelo.guardar(modelo.abrir(json.loads(json.dumps(original)))) == original


def test_borrador_entregado_abre_con_lindero_y_conserva_los_datos_no_declarados_vacios():
    raiz = Path(__file__).resolve().parents[2]
    datos = json.loads((raiz/'proyectos/Edificio-4-niveles/lindero.zapata.json').read_text(encoding='utf-8'))
    r = C.post('/api/proyecto-planta/archivo/abrir',json=datos)
    assert r.status_code == 200,r.text
    v = r.json()
    assert v['borrador'] is True and v['problemas'] == []
    assert set(v['faltantes']) == {'qa','γ','Df',"f'c",'fy'}
    p = v['proyecto']
    assert p['terreno']['suelo']['qadm_kPa'] is None
    assert p['materiales']['fc_MPa'] is None and p['materiales']['fy_MPa'] is None
    assert p['elementos'] == [] and p['grupos'] == []
    assert p['revision_lindero']['documento']['frente'] == ['L1','L2']
    assert len(p['revision_lindero']['documento']['apoyos_etabs']) == 71
