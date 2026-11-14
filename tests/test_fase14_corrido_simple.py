"""Cimiento corrido de concreto simple o ciclópeo (Fase 14, E5; C1 a C3; E.060 cap. 22).

Los valores esperados se escriben a mano con las ecuaciones del capítulo 22, sin llamar al código que se prueba.
"""
from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.foundation.plain_strip import (
    PlainConcrete,
    PlainStripLayout,
    PlainStripSearch,
    WallNode,
    size_plain_strip,
    solve_plain_strip,
)
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel
from tests.freeze.cases import SOIL_CONN_250

CICLOPEO = PlainConcrete(kind="CICLOPEO", fc_design_MPa=9.8, fc_matrix_MPa=14.0)
SIMPLE = PlainConcrete(kind="SIMPLE", fc_design_MPa=14.0)


def _cargas(P, M=0.0, sismo=False, Pu=None):
    Pu = 1.4 * P if Pu is None else Pu
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P, My_kNm=M)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=Pu, My_kNm=1.4 * M,
                                  includes_seismic_loads=sismo)],
    )


def _tramo(P=18.0, M=0.0, tipo="MURO_ALBANILERIA", declarado=True, sismo=False, Pu=None, n=4):
    """Muro a lo largo de Y de 4,525 a 7,775 m (3,25 m), espesor 0,13 m, con n nudos iguales y simétricos."""
    paso = 3.25 / n
    return PlainStripLayout(
        label="MY1-2", axis="Y", start_m=4.525, end_m=7.775, across_m=0.065, wall_thickness_m=0.13, wall_type=tipo,
        rigid_body_declared=declarado,
        nodes=[WallNode(label=f"N{i}", along_m=4.525 + paso * (i + 0.5), loads=_cargas(P, M, sismo, Pu)) for i in range(n)],
    )


KW = dict(soil=SOIL_CONN_250, contact_model=KernCheckModel())


def _e(r, cid):
    return next(e for e in r.trace.entries if e.id == cid)


def test_flexion_cortante_y_aplastamiento_a_mano_muro_de_albanileria():
    # B = 1,20 m para que la sección de cortante, a h − 50 mm de la cara, caiga dentro del voladizo.
    B, h, t, L = 1.20, 0.40, 0.13, 3.25
    r = solve_plain_strip(_tramo(P=40.0), B, h, concrete=CICLOPEO, **KW)
    qu = 4 * 1.4 * 40.0 / (L * B)                       # presión neta factorizada uniforme, sin peso propio
    h_ef = h - 0.05
    raiz = math.sqrt(9.8) * 1000.0
    # Flexión en el punto medio entre el eje y el borde del muro (§22.7.5 b): voladizo B/2 − t/4.
    a = B / 2 - t / 4
    assert r.Mu_kNm_per_m == pytest.approx(qu * a**2 / 2, rel=1e-9)
    assert r.phiMn_kNm_per_m == pytest.approx(0.5 * 0.42 * raiz * h_ef**2 / 6, rel=1e-12)
    # Cortante a h − 50 mm de la cara (C3): voladizo (B − t)/2 − h_ef.
    assert r.Vu_kN_per_m == pytest.approx(qu * ((B - t) / 2 - h_ef), rel=1e-9)
    assert r.phiVn_kN_per_m == pytest.approx(0.5 * 0.11 * raiz * h_ef, rel=1e-12)
    # Aplastamiento: la carga del muro por metro = qu·B, frente a φ·0,85·f'c·t.
    bu = _e(r, "plain_bearing")
    assert bu.result_value == pytest.approx(qu * B / (0.5 * 0.85 * 9.8 * 1000.0 * t), rel=1e-9)
    assert r.overall_status is not CheckStatus.FAIL


def test_muro_de_concreto_flexion_en_la_cara_y_concreto_simple_con_phi_065():
    B, h, t = 0.80, 0.40, 0.13
    r = solve_plain_strip(_tramo(P=40.0, tipo="MURO_CONCRETO"), B, h, concrete=SIMPLE, **KW)
    qu = 4 * 1.4 * 40.0 / (3.25 * B)
    assert r.Mu_kNm_per_m == pytest.approx(qu * ((B - t) / 2) ** 2 / 2, rel=1e-9)
    assert r.phiMn_kNm_per_m == pytest.approx(0.65 * 0.42 * math.sqrt(14.0) * 1000.0 * 0.35**2 / 6, rel=1e-12)


def test_con_momento_a_lo_largo_se_disena_con_la_presion_pico():
    """Con excentricidad a lo largo, la demanda por metro sale de la presión en el extremo más cargado."""
    B, h, L = 0.80, 0.40, 3.25
    r = solve_plain_strip(_tramo(P=40.0, M=20.0), B, h, concrete=CICLOPEO, **KW)
    Pu, Mu_largo = 4 * 1.4 * 40.0, 4 * 1.4 * 20.0
    q_pico = Pu / (L * B) * (1 + 6 * (Mu_largo / Pu) / L)
    assert r.Mu_kNm_per_m == pytest.approx(q_pico * (B / 2 - 0.13 / 4) ** 2 / 2, rel=1e-9)


def test_presion_de_servicio_con_el_peso_del_cimiento_y_el_relleno():
    B, h, L = 0.80, 0.40, 3.25
    r = solve_plain_strip(_tramo(P=40.0), B, h, concrete=CICLOPEO, **KW)
    s = SOIL_CONN_250
    W = B * L * h * CICLOPEO.unit_weight_kNm3 + B * L * (s.Df_m - h) * s.gamma_kNm3
    q = (4 * 40.0 + W) / (B * L)
    assert _e(r, "contact_pressure").result_value == pytest.approx(q / s.qadm_kPa, rel=1e-9)


def test_levantamiento_sismico_es_fail_c1():
    """Con sismo y despegue del campo de diseño, el concreto simple no puede llevar refuerzo superior."""
    # e = 1,0 m: fuera del sexto (0,54 m) y dentro de la huella (1,625 m): despegue parcial, con campo.
    r = solve_plain_strip(_tramo(P=40.0, M=40.0, sismo=True), 0.80, 0.40, concrete=CICLOPEO, **KW)
    assert _e(r, "uplift_top_steel").status is CheckStatus.FAIL and r.overall_status is CheckStatus.FAIL
    # Sin sismo, el mismo despegue no es levantamiento sísmico.
    r = solve_plain_strip(_tramo(P=40.0, M=40.0, sismo=False), 0.80, 0.40, concrete=CICLOPEO, **KW)
    assert _e(r, "uplift_top_steel").status is CheckStatus.PASS


def test_espesor_minimo_300_mm_y_reparto_sin_declarar():
    r = solve_plain_strip(_tramo(), 0.60, 0.25, concrete=CICLOPEO, **KW)
    assert _e(r, "min_depth").status is CheckStatus.FAIL
    r = solve_plain_strip(_tramo(declarado=False), 0.60, 0.40, concrete=CICLOPEO, **KW)
    e = _e(r, "strip_rigid_body")
    assert e.status is CheckStatus.NOT_VERIFIED and e.open_tbd is None


def test_e5_proporcion_informativa_aunque_l_b_sea_menor_que_10():
    r = solve_plain_strip(_tramo(), 0.60, 0.40, concrete=CICLOPEO, **KW)
    e = _e(r, "shape_ratio")
    assert e.status is CheckStatus.INFO and e.result_value == pytest.approx(3.25 / 0.60) and "E5" in e.hypotheses[0]


@pytest.mark.parametrize("datos,mensaje", [
    (dict(kind="CICLOPEO", fc_design_MPa=12.0, fc_matrix_MPa=14.0), "10 MPa"),
    (dict(kind="CICLOPEO", fc_design_MPa=9.8, fc_matrix_MPa=12.0), "matriz"),
    (dict(kind="CICLOPEO", fc_design_MPa=9.8), "matriz"),
    (dict(kind="SIMPLE", fc_design_MPa=12.0), "14 MPa"),
])
def test_limites_del_material(datos, mensaje):
    with pytest.raises(ValueError, match=mensaje):
        PlainConcrete(**datos)


def test_la_busqueda_elige_el_menor_volumen_que_no_falla():
    lay = _tramo(P=60.0)
    r, n, _ = size_plain_strip(lay, PlainStripSearch(B_min_m=0.40, B_max_m=1.2, B_step_m=0.05, h_min_m=0.30,
                                                      h_max_m=0.70, h_step_m=0.10), concrete=CICLOPEO, **KW)
    assert r is not None and r.overall_status is not CheckStatus.FAIL and n >= 1
    # Ninguna geometría de menor volumen dentro de la malla cumple.
    for h in (0.30, 0.40, 0.50, 0.60, 0.70):
        for i in range(17):
            B = round(0.40 + 0.05 * i, 9)
            if B * h < r.B_m * r.h_m - 1e-12:
                assert solve_plain_strip(lay, B, h, concrete=CICLOPEO, **KW).overall_status is CheckStatus.FAIL


def test_traza_con_hipotesis():
    r = solve_plain_strip(_tramo(), 0.60, 0.40, concrete=CICLOPEO, **KW)
    assert all(e.hypotheses for e in r.trace.entries)


# ------------------------------------------------------------------ API


def _peticion(**extra):
    def casos(cm):
        return [{"name": "CM", "kind": "CM", "P_kN": cm}, {"name": "CV", "kind": "CV", "P_kN": 0.2 * cm},
                {"name": "SX", "kind": "CS", "level": "RESISTENCIA", "P_kN": 0.0},
                {"name": "SY", "kind": "CS", "level": "RESISTENCIA", "P_kN": 0.1 * cm, "My_kNm": 2.0}]

    p = {"combination_set": "E060_E030", "label": "MY1-2", "axis": "Y", "start_m": 4.525, "end_m": 7.775,
         "across_m": 0.065, "wall_thickness_m": 0.13, "rigid_body_declaration": "CUERPO_RIGIDO",
         "nodes": [{"label": f"N{i}", "along_m": 4.525 + 0.40625 * (2 * i + 1), "load_cases": casos(15.0)} for i in range(4)],
         "plain_concrete": {"kind": "CICLOPEO", "fc_design_MPa": 9.8, "fc_matrix_MPa": 14.0},
         "soil": {"qadm_kPa": 235.0, "gamma_kNm3": 18.0, "Df_m": 1.5, "mu_friction_soil_concrete": 0.5}}
    p.update(extra)
    return p


def test_api_busca_y_responde():
    r = TestClient(app).post("/api/design-plain-strip", json=_peticion())
    assert r.status_code == 200, r.text[:500]
    j = r.json()
    assert j["searched"] and j["status"] != "FAIL" and j["B_m"] >= 0.40 and j["h_m"] >= 0.30
    assert {c["id"] for c in j["checks"]} >= {"plain_flexure", "plain_shear", "plain_bearing", "contact_pressure",
                                              "uplift_top_steel", "min_depth", "sliding"}


def test_api_verifica_lo_declarado_y_en_otras_unidades_da_lo_mismo():
    c = TestClient(app)
    si = c.post("/api/design-plain-strip", json=_peticion(B_m=0.6, h_m=0.5)).json()
    assert not si["searched"] and si["B_m"] == pytest.approx(0.6)
    cm = c.post("/api/units/rewrite", json={"typology": "corrido_simple", "request": _peticion(B_m=0.6, h_m=0.5),
                                            "units": {"length": "cm", "force": "tonf", "moment": "tonf·m",
                                                      "pressure": "kgf/cm²", "strength": "kgf/cm²",
                                                      "unit_weight": "tonf/m³"}})
    assert cm.status_code == 200, cm.text[:300]
    otra = c.post("/api/design-plain-strip", json=cm.json()["request"]).json()
    assert otra["Mu_kNm_per_m"] == pytest.approx(si["Mu_kNm_per_m"], rel=1e-4)
    assert otra["phiMn_kNm_per_m"] == pytest.approx(si["phiMn_kNm_per_m"], rel=1e-4)


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda p: p["plain_concrete"].update(fc_design_MPa=14.0), "10 MPa"),
    (lambda p: p.update(B_m=0.6), "espesor h"),
    (lambda p: p["nodes"][0].update(along_m=9.0), "fuera del tramo"),
])
def test_api_rechaza_con_422(cambio, mensaje):
    p = _peticion()
    cambio(p)
    r = TestClient(app).post("/api/design-plain-strip", json=p)
    assert r.status_code == 422 and mensaje in r.text
