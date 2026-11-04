"""Decisión A: la planta omite el defecto 0,25 m y conserva una declaración explícita."""
import copy

import pytest

from api.schemas import CombinedDesignRequest
from planta import derivacion, modelo, motor
from planta.evaluacion import evaluar
from tests.planta.test_c2_motor import PLANTA, _datos


@pytest.mark.parametrize('busqueda', [{}, {'auto_ranges': True}, {'first_column_edge_distance_m': None},
                                    {'first_column_edge_distance_m': 0.25}, {'first_column_edge_distance_m': 0.8}])
def test_posicion_antes_del_defecto_del_dto_y_sin_mutar_la_plantilla(busqueda):
    p = modelo.abrir(_datos(PLANTA))
    base = {'search': busqueda, 'top_cover': {'explicit_mm': 50}}
    anterior = copy.deepcopy(base)
    efectiva = derivacion.peticion_efectiva(p, 'combinada', ['C2', 'C3'], base)
    assert base == anterior
    assert efectiva['search']['first_column_edge_distance_m'] == busqueda.get('first_column_edge_distance_m')
    assert CombinedDesignRequest.model_validate(efectiva).search.first_column_edge_distance_m == busqueda.get('first_column_edge_distance_m')


def test_el_comparador_entrega_none_al_motor_si_falta_la_posicion(monkeypatch):
    datos = _datos(PLANTA)
    datos['plantillas']['combinada']['search'].pop('first_column_edge_distance_m', None)
    recibidas = []
    def disenar(tipo, dto):
        recibidas.append(dto.search.first_column_edge_distance_m)
        return motor.Resultado(tipo)
    monkeypatch.setattr(motor, 'disenar', disenar)
    ev = evaluar(modelo.abrir(datos), 'prueba', 'combinada', ['C2', 'C3'])
    assert recibidas == [None] and ev.peticion['search']['first_column_edge_distance_m'] is None
