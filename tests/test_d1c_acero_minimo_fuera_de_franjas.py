"""D-1c (ronda del 2026-10-22): acero transversal mínimo fuera de las franjas, E.060 §15.10.4.

§15.10.4 exige en las zapatas combinadas el refuerzo mínimo de §10.5.4, que remite a la
cuantía de §9.7. Hasta D-1c el motor solo ponía acero transversal en las franjas.

    As_min = ρ(§9.7.2) · L_fuera · h,   L_fuera = L − |unión de las franjas recortadas a la zapata|

Los valores esperados se reconstruyen a mano con los datos de los casos congelados.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
from engine.foundation.combined_solver import solve_combined_footing
from engine.optimization.combined_discards import category_of
from engine.optimization.combined_metrics import _steel_mass_kg
from engine.results.status import CheckStatus
from tests.freeze.cases import COMBINED_CASES
from tests.freeze.test_freeze_isolated import CODE, CONTACT_MODEL, _solve_combined

RHO = 0.0018          # §9.7.2 con fy = 420 MPa
DENSIDAD = 7850.0     # kg/m³
K = {k.name[:2]: k for k in COMBINED_CASES}


def _resolver(case, layout):
    return solve_combined_footing(
        layout, case.h_m, soil=case.soil, concrete=case.concrete, steel=case.steel,
        code=CODE, contact_model=CONTACT_MODEL, top_cover=case.top_cover,
    )


def test_k1_a_mano():
    """K1: L = 8,0 m, h = 0,80 m, columnas de 0,50 m a 1,0 m de cada extremo, d = 0,717 m.
    Franja = 0,50 + d = 1,217 m; dos franjas separadas → L_fuera = 8,0 − 2·1,217 = 5,566 m."""
    r = _solve_combined(K["K1"])
    d = r.d_bottom_m
    ancho = 0.50 + d
    L_fuera = 8.0 - 2 * ancho
    f = r.transverse_outside_strips
    assert f.length_m == pytest.approx(L_fuera, abs=1e-12)
    assert f.rho_min == RHO
    assert f.As_min_m2 == pytest.approx(RHO * L_fuera * 0.80, abs=1e-15)
    assert f.As_min_m2 * 1e4 == pytest.approx(80.15, abs=0.01)
    assert f.rebar.As_provided_m2 >= f.As_min_m2
    assert f.rebar.spacing_m <= min(3 * 0.80, 0.40) + 1e-12, "§10.5.4: 3h y 400 mm"
    assert f.status is CheckStatus.PASS


def test_k2_la_franja_de_borde_se_recorta_a_la_zapata():
    """K2: C1 al ras (eje a 0,25 m del extremo). Su franja [−0,3585; 0,8585] desde el
    extremo se recorta a [0; 0,8585]. C2 a 5,25 m: [4,6415; 5,8585]. L = 7,20 m."""
    r = _solve_combined(K["K2"])
    ancho = 0.50 + r.d_bottom_m
    c1 = min(0.25 + ancho / 2, 7.20) - max(0.25 - ancho / 2, 0.0)
    c2 = ancho
    assert r.transverse_outside_strips.length_m == pytest.approx(7.20 - c1 - c2, abs=1e-12)


def _layout_con(B, posiciones, L=3.6):
    col = Column(shape="cuadrada", bx_m=0.5, by_m=0.5)
    base = K["K1"].layout.columns[0]
    return CombinedFootingLayout(B_m=B, L_m=L, columns=[
        ColumnOnFooting(label=f"C{i + 1}", loads=base.loads,
                        placement=ColumnPlacement(column=col, offset_x_m=x))
        for i, x in enumerate(posiciones)
    ])


def test_franjas_que_se_solapan_no_se_cuentan_dos_veces():
    """Ejes a 0,80 m con franjas de ~1,22 m: la unión mide 0,80 + 1,22, no 2·1,22."""
    r = _resolver(K["K1"], _layout_con(6.0, [-0.4, 0.4]))
    ancho = 0.50 + r.d_bottom_m
    assert r.transverse_outside_strips.length_m == pytest.approx(6.0 - (0.80 + ancho), abs=1e-12)


def test_sin_longitud_libre_no_hay_grupo():
    """Si las franjas cubren toda la longitud no queda nada fuera de ellas."""
    r = _resolver(K["K1"], _layout_con(2.4, [-0.6, 0.6]))
    assert r.transverse_outside_strips is None
    assert not [e for e in r.trace.entries if e.id == "transverse_outside_strips"]


def test_traza_y_masa_de_acero():
    r = _solve_combined(K["K1"])
    e = r.trace.by_id("transverse_outside_strips")
    assert e.hypotheses and "§15.10.4" in e.code_reference and "§9.7.6" in e.code_reference
    f = r.transverse_outside_strips
    barra = 3.60 - 2 * r.bottom_face.cover_m
    sin_grupo = _steel_mass_kg(r.model_copy(update={"transverse_outside_strips": None}))
    assert _steel_mass_kg(r) - sin_grupo == pytest.approx(f.rebar.As_provided_m2 * barra * DENSIDAD, rel=1e-12)


def test_un_fallo_del_grupo_descarta_con_su_propia_categoria():
    """Voladizo transversal de 0,15 m: la barra no se desarrolla (§9.7.6) y el grupo FALLA."""
    r = _resolver(K["K1"], _layout_con(8.0, [-3.0, 3.0], L=0.80))
    f = r.transverse_outside_strips
    assert f.status is CheckStatus.FAIL and f.rebar.development_ok is False
    registro = [d for d in r.discard_records if d.check_id == "transverse_outside_strips"]
    assert registro and registro[0].aspect == "longitud_desarrollo"
    assert category_of("transverse_outside_strips")[0] == "ACERO_MINIMO_TRANSVERSAL"


def test_api_entrega_el_grupo():
    import copy
    import json

    from api.server import app

    with open("docs/contratos/ejemplos/combinada.zapata.json", encoding="utf-8") as fh:
        p = copy.deepcopy(json.load(fh)["peticion"])
    d = TestClient(app).post("/api/design-combined", json=p).json()
    g = d["top"][0]["transverse_outside_strips"]
    assert g["length_m"] > 0 and g["As_min_cm2"] > 0 and g["bar_designation"] and g["status"] == "PASS"
