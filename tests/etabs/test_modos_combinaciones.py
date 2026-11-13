"""Identidad modal y cargas firmadas. Los resultados esperados no llaman a la suma probada."""

import json
from dataclasses import replace
from types import SimpleNamespace

import pytest

from etabs import correspondencia as co
from etabs.conversion import Reaccion
from etabs.lectura import CasoEtabs, LecturaEtabs, ValorReaccion, a_json, desde_json
from etabs.lector_api22 import _combinacion


def lectura():
    l = LecturaEtabs('22.0.0', 'ejemplo.EDB', 'api22')
    l.casos = [CasoEtabs('Dead', 'Linear Static', 'Dead'),
               CasoEtabs('Modal', 'Modal - Eigen'),
               CasoEtabs('MODOX', 'Combinación', componentes=(('Modal', 1.0),),
                         tipo_combinacion=0, modos_componentes=(1,)),
               CasoEtabs('MODOY', 'Combinación', componentes=(('Modal', 1.0),),
                         tipo_combinacion=0, modos_componentes=(3,))]
    for caso, componentes in [('Dead', (0, 0, 100, 0, 0, 0)),
                              ('MODOX', (-10, 2, 3, 4, -5, 6)),
                              ('MODOY', (7, -8, -9, 10, 11, -12))]:
        l.reacciones['A', caso] = [ValorReaccion('Single Value', Reaccion(*componentes))]
    return l


DECLARADA = co.Correspondencia(CM=['Dead'], SX=['MODOX'], SY=['MODOY'])


def test_modos_distintos_del_mismo_caso_no_son_doble_conteo():
    l = lectura()
    assert co.validar(l, DECLARADA) == []
    assert co.fuentes_base(l, 'MODOX') == [('Modal', 1, 1.0)]
    assert co.fuentes_base(l, 'MODOY') == [('Modal', 3, 1.0)]


def test_cada_vector_modal_conserva_sus_componentes_y_signos():
    c = co.cargas_por_tipo(lectura(), DECLARADA, 'A')
    # P = F3, Mx = -M2, My = M1, Hx = -F1, Hy = -F2.
    assert (c['SX'].P_kN, c['SX'].Mx_kNm, c['SX'].My_kNm, c['SX'].Hx_kN, c['SX'].Hy_kN) == (3, 5, 4, 10, -2)
    assert (c['SY'].P_kN, c['SY'].Mx_kNm, c['SY'].My_kNm, c['SY'].Hx_kN, c['SY'].Hy_kN) == (-9, -11, 10, -7, 8)


def test_el_mismo_modo_con_otro_nombre_se_rechaza():
    l = lectura()
    l.casos[-1] = replace(l.casos[-1], modos_componentes=(1,))
    assert any('modo 1' in e and 'dos veces' in e for e in co.validar(l, DECLARADA))


def test_combinaciones_anidadas_conservan_el_selector():
    l = lectura()
    l.casos.append(CasoEtabs('ALIAS', 'Combinación', componentes=(('MODOX', 1),),
                             tipo_combinacion=0, modos_componentes=(0,)))
    assert co.fuentes_base(l, 'ALIAS') == [('Modal', 1, 1)]
    assert any('dos veces' in e for e in co.validar(l, co.Correspondencia(CM=['Dead'], SX=['MODOX'], SY=['ALIAS'])))


@pytest.mark.parametrize('modos', [(), (0,), (-1,), (1, 3), (1.5,)])
def test_lector_antiguo_o_selector_invalido_pide_relectura(modos):
    l = lectura()
    l.casos[-1] = replace(l.casos[-1], modos_componentes=modos)
    assert co.validar(l, DECLARADA)


def test_modo_no_se_infiere_del_nombre_de_la_combinacion():
    l = lectura()
    l.casos[-1] = replace(l.casos[-1], nombre='MODO999')
    l.reacciones['A', 'MODO999'] = l.reacciones.pop(('A', 'MODOY'))
    assert co.fuentes_base(l, 'MODO999') == [('Modal', 3, 1.0)]


def test_roundtrip_json_conserva_selectores_y_lectura_antigua_estatica():
    l = desde_json(json.loads(json.dumps(a_json(lectura()))))
    assert l.casos[-1].modos_componentes == (3,)
    assert co.validar(l, DECLARADA) == []
    datos = a_json(lectura())
    for c in datos['casos']:
        c.pop('modos_componentes')
    antigua = desde_json(datos)
    assert co.validar(antigua, co.Correspondencia(CM=['Dead'])) == []
    assert any('Vuelva a leer' in e for e in co.validar(antigua, DECLARADA))


def test_la_api_instalada_se_consulta_con_numero_de_modo():
    class Combo:
        def GetCaseList(self, *_):
            raise AssertionError('La firma antigua pierde ModeNumber')

        def GetCaseList_1(self, nombre, *_):
            return 0, 1, ['LoadCase'], ['Modal'], [3], [1.0]

        def GetTypeOAPI(self, *_):
            return 0, 0

    c = _combinacion(SimpleNamespace(RespCombo=Combo()), 'MODOY')
    assert c.componentes == (('Modal', 1.0),) and c.modos_componentes == (3,)


def test_max_min_y_factores_prohibidos_siguen_rechazandose():
    l = lectura()
    l.reacciones['A', 'MODOY'] = [ValorReaccion('Max', Reaccion(1, 2, 3, 4, 5, 6)),
                                 ValorReaccion('Min', Reaccion(-1, -2, -3, -4, -5, -6))]
    assert any('envolvente' in e for e in co.validar(l, DECLARADA))
    l = lectura()
    l.casos[-1] = replace(l.casos[-1], componentes=(('Modal', 1.4),))
    assert any('factorizada' in e for e in co.validar(l, DECLARADA))


def test_vista_previa_api_incluye_fuentes_y_cargas_sin_aplicarlas():
    from fastapi.testclient import TestClient
    from api.server import app
    from etabs.lectura import Apoyo
    from tests.etabs.test_correspondencia_y_asignacion import _proyecto, _col
    l = lectura()
    l.apoyos = [Apoyo('A', 1.0, 1.0, 0.0, (True,) * 6)]
    p = _proyecto([_col('C1', 1.0, 1.0)]).model_dump(mode='json')
    r = TestClient(app).post('/api/planta/etabs/vista-previa', json={
        'proyecto': p, 'lectura': a_json(l), 'correspondencia': DECLARADA.model_dump(mode='json')})
    assert r.status_code == 200, r.text
    data = r.json()
    assert any('modo 1' in h for h in data['hipotesis'])
    assert any('modo 3' in h for h in data['hipotesis'])
    assert any('no acredita' in h for h in data['hipotesis'])
    assert p['elementos'][0]['cargas'] == []
    valores = {c['tipo']: c for c in data['elementos'][0]['cargas_nuevas']}
    assert valores['SX']['P_kN'] == 3 and valores['SY']['P_kN'] == -9
    assert valores['SX']['etabs']['referencias_modales'] == ['SX: «MODOX» usa «Modal», modo 1, factor 1.']
    aplicado = TestClient(app).post('/api/planta/etabs/aplicar', json={
        'proyecto': p, 'lectura': a_json(l), 'correspondencia': DECLARADA.model_dump(mode='json')})
    assert aplicado.status_code == 200, aplicado.text
    from planta.modelo import abrir
    reabierto = abrir(aplicado.json())
    sy = next(c for c in reabierto.elementos[0].cargas if c.tipo == 'SY')
    assert sy.etabs.referencias_modales == ['SY: «MODOY» usa «Modal», modo 3, factor 1.']


def test_modelo_real_archivado_modos_1_y_3():
    from pathlib import Path
    datos = json.loads((Path(__file__).parent / 'datos/proyecto_final_modos.json').read_text(encoding='utf-8'))
    l = desde_json(datos)
    assert len(l.apoyos) == 71
    assert co.validar(l, co.Correspondencia(CM=['Dead'], CV=['Live'], SX=['MODOX'], SY=['MODOY'])) == []
    assert co.fuentes_base(l, 'MODOX') == [('Modal', 1, 1.0)]
    assert co.fuentes_base(l, 'MODOY') == [('Modal', 3, 1.0)]


def test_api_seis_columnas_del_modelo_real_reciben_las_cargas():
    from pathlib import Path
    from fastapi.testclient import TestClient
    from api.server import app
    from etabs.elementos import proponer_elementos
    from tests.etabs.test_correspondencia_y_asignacion import _proyecto
    datos = json.loads((Path(__file__).parent / 'datos/proyecto_final_modos.json').read_text(encoding='utf-8'))
    l = desde_json(datos)
    columnas = [f['elemento'] for f in proponer_elementos(l.geometria, '22')['elementos']
                if f['elemento']['tipo'] == 'columna'][:6]
    p = _proyecto(columnas).model_dump(mode='json')
    c = co.Correspondencia(CM=['Dead'], CV=['Live'], SX=['MODOX'], SY=['MODOY'])
    cliente = TestClient(app)
    cuerpo = {'proyecto': p, 'lectura': a_json(l), 'correspondencia': c.model_dump(mode='json')}
    vista = cliente.post('/api/planta/etabs/vista-previa', json=cuerpo)
    assert vista.status_code == 200, vista.text
    assert len(vista.json()['elementos']) == 6
    assert all(len(f['cargas_nuevas']) == 4 for f in vista.json()['elementos'])
    aplicada = cliente.post('/api/planta/etabs/aplicar', json=cuerpo)
    assert aplicada.status_code == 200, aplicada.text
    for e in aplicada.json()['elementos']:
        sx = next(v for v in e['cargas'] if v['tipo'] == 'SX')
        sy = next(v for v in e['cargas'] if v['tipo'] == 'SY')
        assert 'modo 1' in sx['etabs']['referencias_modales'][0]
        assert 'modo 3' in sy['etabs']['referencias_modales'][0]
