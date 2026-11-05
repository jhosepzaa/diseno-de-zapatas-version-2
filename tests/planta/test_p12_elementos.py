"""P12: propagar declaraciones, sin calcular ingeniería ni suponer barra o gancho."""
import copy
import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.server import app
from planta import derivacion, modelo, unidades
from tests.planta.test_c2_motor import PLANTA, _datos, PLANTILLAS

C = TestClient(app)
CASOS = [('aislada', ['C2']), ('combinada', ['C2', 'C3']), ('conectada', ['C1', 'C2'])]


def datos():
    d = copy.deepcopy(_datos(PLANTA))
    for e in d['elementos']:
        if e['id'] == 'C2':
            e.update(tipo='placa', seccion={'forma': 'rectangular', 'bx_m': 0.3, 'by_m': 0.6},
                     vertical_bar='3/4"', vertical_bar_hooked=True)
        elif e['id'] == 'C1':
            e.update(vertical_bar='5/8"', vertical_bar_hooked=False)
    return d


def columnas(pet, tipo):
    return [pet['column']] if tipo == 'aislada' else pet['columns'] if tipo == 'combinada' else [pet['exterior'], pet['interior']]


@pytest.mark.parametrize('tipo,miembros', CASOS)
def test_derivacion_propaga_cada_elemento_sin_confundir_el_gancho_false(tipo, miembros):
    p = modelo.abrir(datos()); base = copy.deepcopy(PLANTILLAS[tipo]); antes = copy.deepcopy(base)
    pet = derivacion.peticion_efectiva(p, tipo, miembros, base)
    assert base == antes
    for id_, col in zip(miembros, columnas(pet, tipo)):
        e = p.elemento(id_)
        assert col['element_type'] == ('PLACA' if id_ == 'C2' else 'COLUMNA')
        assert (col['vertical_bar'], col['vertical_bar_hooked']) == (e.vertical_bar, e.vertical_bar_hooked)
    req = modelo.PETICION_POR_TIPOLOGIA[tipo].model_validate(pet).model_dump(mode='json')
    assert [(c['vertical_bar'], c['vertical_bar_hooked']) for c in columnas(req, tipo)] == [
        (p.elemento(id_).vertical_bar, p.elemento(id_).vertical_bar_hooked) for id_ in miembros]


@pytest.mark.parametrize('gancho', [None, False, True])
def test_archivo_y_unidades_conservan_designacion_y_gancho(gancho):
    d = datos(); d['elementos'][1]['vertical_bar_hooked'] = gancho
    p = modelo.abrir(d); guardado = modelo.guardar(p)
    assert modelo.guardar(modelo.abrir(json.loads(json.dumps(guardado)))) == guardado
    otras = p.unidades.model_copy(update={'force': 'kN', 'length': 'cm', 'unit_weight': 'kN/m³'})
    convertido = modelo.abrir(unidades.reescribir(modelo.guardar(p), otras.model_dump(mode='json')))
    e = convertido.elemento('C2')
    assert e.vertical_bar == '3/4"' and e.vertical_bar_hooked is gancho


@pytest.mark.parametrize('tipo,miembros', CASOS)
def test_v1_con_placa_y_anclaje_migra_sin_perdida(tipo, miembros):
    p = modelo.abrir(datos())
    pet = derivacion.peticion_efectiva(p, tipo, miembros, copy.deepcopy(PLANTILLAS[tipo]))
    v1 = {'formato': 'zapata-proyecto', 'version': 1, 'tipologia': tipo, 'peticion': pet}
    migrado = modelo.migrar_v1(v1)
    assert modelo.exportar_v1(migrado) == v1
    assert [(e.tipo, e.vertical_bar, e.vertical_bar_hooked) for e in migrado.elementos] == [
        (p.elemento(id_).tipo, p.elemento(id_).vertical_bar, p.elemento(id_).vertical_bar_hooked) for id_ in miembros]


def test_barra_de_catalogo_y_error_422():
    d = datos(); d['elementos'][1]['vertical_bar'] = 'inventada'
    with pytest.raises(ValidationError):
        modelo.abrir(d)
    assert C.post('/api/planta/proyecto/abrir', json=d).status_code == 422


def test_placa_en_l_sigue_fuera_y_no_se_sustituye_por_rectangulo():
    d = datos(); d['elementos'][1].update(tipo='placa_L', seccion={
        'forma': 'L', 'alas': [{'cx_m': 0.2, 'bx_m': 0.6, 'by_m': 0.2},
                               {'cy_m': 0.2, 'bx_m': 0.2, 'by_m': 0.6}]})
    p = modelo.abrir(d)
    assert p.elemento('C2').fuera_de_alcance
    with pytest.raises(derivacion.DerivacionImposible, match='P12-10 a P12-13'):
        derivacion.peticion_efectiva(p, 'aislada', ['C2'], PLANTILLAS['aislada'])


def test_faltar_datos_no_hereda_la_barra_de_una_plantilla():
    p = modelo.abrir(_datos(PLANTA))
    base = copy.deepcopy(PLANTILLAS['aislada'])
    base['column'] = {'vertical_bar': '3/4"', 'vertical_bar_hooked': True}
    pet = derivacion.peticion_efectiva(p, 'aislada', ['C2'], base)
    assert pet['column']['vertical_bar'] is None and pet['column']['vertical_bar_hooked'] is None


def test_sin_datos_de_anclaje_se_conserva_no_verificada_con_su_causa():
    from agente.sesion import _traza_motor
    from planta.evaluacion import evaluar
    p = modelo.abrir(_datos(PLANTA))
    ev = evaluar(p, 'P12', 'aislada', ['C2'])
    assert ev.rotulo == 'NO VERIFICADA'
    anclaje = next(t for t in _traza_motor(ev) if t['id'] == 'anchorage')
    assert anclaje['status'] == 'NO VERIFICADO' and anclaje.get('open_tbd') is None
