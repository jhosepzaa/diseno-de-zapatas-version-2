"""Valores por defecto con unidad en la API general (defecto corregido el 2026-11-03).

Los contratos declaran sus valores por defecto en SI (24 kN/m³, pasos de 0,1 m, columna de
0,4 m…), pero cada número de una petición se lee en las unidades que declara. Una petición en
tonf/m³ que omitía el peso del concreto lo tomaba como 24 tonf/m³; una en cm que omitía el paso
de la búsqueda lo tomaba como 0,1 cm. Ahora el valor por defecto llega convertido
(`api.unit_fields.request_with_unit_defaults`), con el redondeo declarado del registro.

Las conversiones esperadas se escriben a mano, sin llamar al registro.
"""

import copy

import pytest
from fastapi.testclient import TestClient

from api import schemas
from api.server import app
from api.unit_fields import request_with_unit_defaults

cliente = TestClient(app)
G = 9.80665                  # kN por tonf
TONF_M3_DE_24 = 2.44732      # 24 kN/m³ en tonf/m³, a 6 cifras significativas
EN_TONF = {"force": "tonf", "moment": "tonf·m", "pressure": "kgf/cm²", "strength": "kgf/cm²",
           "length": "m", "unit_weight": "tonf/m³"}


def _aislada(unidades=None, materiales=None, busqueda=None):
    """Una aislada de 450 kN en servicio, escrita en las unidades pedidas."""
    f = 1 / G if unidades and unidades.get("force") == "tonf" else 1.0
    p = 1 / 98.0665 if unidades and unidades.get("pressure") == "kgf/cm²" else 1.0
    s = 1 / 0.0980665 if unidades and unidades.get("strength") == "kgf/cm²" else 1.0
    w = 1 / G if unidades and unidades.get("unit_weight") == "tonf/m³" else 1.0
    largo = 100.0 if unidades and unidades.get("length") == "cm" else 1.0
    combo = lambda n, t, P: {"name": n, "type": t, "P_kN": P * f, "Mx_kNm": 0.0, "My_kNm": 0.0,
                             "Hx_kN": 0.0, "Hy_kN": 0.0, "includes_seismic_loads": False,
                             "includes_wind_loads": False}
    datos = {
        "combinations": [combo("S1", "SERVICIO", 450.0), combo("U1", "FACTORIZADA", 630.0)],
        "soil": {"qadm_kPa": 150.0 * p, "pressure_basis": "BRUTA", "gamma_kNm3": 18.0 * w,
                 "Df_m": 1.2 * largo, "source_notes": ""},
        "materials": {"fc_MPa": 21.0 * s, "fy_MPa": 420.0 * s, "bar_type": "corrugada",
                      **(materiales or {})},
        "search": busqueda if busqueda is not None else
        {k: v * largo for k, v in {"B_min_m": 1.6, "B_max_m": 3.0, "L_min_m": 1.6, "L_max_m": 3.0,
                                   "h_min_m": 0.4, "h_max_m": 0.8}.items()},
    }
    if unidades:
        datos["units"] = unidades
    return datos


def test_el_peso_del_concreto_omitido_llega_en_las_unidades_de_la_peticion():
    r = schemas.DesignRequest.model_validate(_aislada(EN_TONF))
    assert r.materials.concrete_unit_weight_kNm3 == pytest.approx(TONF_M3_DE_24, abs=1e-9)


def test_lo_declarado_no_se_toca():
    r = schemas.DesignRequest.model_validate(_aislada(EN_TONF, {"concrete_unit_weight_kNm3": 2.5}))
    assert r.materials.concrete_unit_weight_kNm3 == 2.5


def test_en_cm_los_pasos_y_la_columna_por_defecto_son_los_mismos_metros():
    """El bloque `search` y el `column`, que el contrato construye por defecto, también."""
    cm = {"length": "cm"}
    datos = _aislada(cm)
    del datos["search"]
    r = schemas.DesignRequest.model_validate(datos)
    assert (r.search.B_step_m, r.search.L_step_m, r.search.h_step_m) == (10.0, 10.0, 5.0)
    assert (r.column.bx_m, r.column.by_m) == (40.0, 40.0)


def test_sin_unidades_o_en_si_la_peticion_no_cambia():
    for datos in (_aislada(), _aislada({"force": "kN", "length": "m"})):
        r = schemas.DesignRequest.model_validate(datos)
        assert r.materials.concrete_unit_weight_kNm3 == 24.0 and r.search.B_step_m == 0.1


def test_no_inventa_un_bloque_obligatorio_ni_uno_que_por_defecto_es_none():
    datos = _aislada({"length": "cm", "unit_weight": "tonf/m³"})
    del datos["materials"]
    salida = request_with_unit_defaults(schemas.CombinedDesignRequest, datos)
    assert "materials" not in salida and "site_limits" not in salida
    with pytest.raises(Exception, match="materials"):
        schemas.DesignRequest.model_validate(datos)


def test_no_modifica_la_peticion_recibida():
    datos = _aislada(EN_TONF)
    antes = copy.deepcopy(datos)
    schemas.DesignRequest.model_validate(datos)
    assert datos == antes


def test_combinada_conectada_y_viga_tambien():
    cm = {"length": "cm", "unit_weight": "tonf/m³"}
    comb = request_with_unit_defaults(schemas.CombinedDesignRequest, {
        "units": cm, "columns": [{"id": "C1"}, {"id": "C2", "bx_m": 30.0}], "materials": {}, "search": {}})
    assert [c.get("bx_m") for c in comb["columns"]] == [50.0, 30.0]
    assert comb["search"]["h_min_m"] == 50.0 and comb["search"]["h_max_m"] == 120.0
    assert comb["search"]["first_column_edge_distance_m"] == 25.0
    assert comb["materials"]["concrete_unit_weight_kNm3"] == pytest.approx(TONF_M3_DE_24, abs=1e-9)
    con = request_with_unit_defaults(schemas.ConnectedDesignRequest, {
        "units": cm, "exterior": {}, "interior": {}, "beam": {}, "materials": {}, "search": {}})
    assert con["exterior"]["bx_m"] == 50.0 and con["search"]["h_step_m"] == 10.0
    assert con["beam"]["concrete_unit_weight_kNm3"] == pytest.approx(TONF_M3_DE_24, abs=1e-9)
    viga = request_with_unit_defaults(schemas.BeamDesignRequest, {"units": cm, "materials": {}})
    assert viga["materials"]["concrete_unit_weight_kNm3"] == pytest.approx(TONF_M3_DE_24, abs=1e-9)


def test_la_misma_aislada_en_tonf_y_en_si_da_la_misma_zapata_y_el_mismo_peso_propio():
    """Antes, en tonf, el concreto pesaba 24 tonf/m³ y el peso propio salía 9,8 veces mayor."""
    si = cliente.post("/api/design", json=_aislada()).json()
    tonf = cliente.post("/api/design", json=_aislada(EN_TONF)).json()
    a, b = si["top"][0], tonf["top"][0]
    assert (a["B_m"], a["L_m"], a["h_m"]) == (b["B_m"], b["L_m"], b["h_m"])
    peso = lambda fila: next(e["result_value"] for e in fila["trace"] if e["id"] == "self_weight")
    # La traza va en SI: el mismo peso en kN, salvo el redondeo declarado de 2,44732 tonf/m³.
    assert peso(b) == pytest.approx(peso(a), rel=5e-6)

