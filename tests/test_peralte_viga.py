"""Predimensionamiento y búsqueda del peralte de la viga de conexión (V1 y V2, 2026-11-09).

Las referencias se escriben a mano con los números de E.060 §21.12.3.2 y §7.6.1.
"""
import pytest

from engine.beam.beam_depth_search import (
    BeamDepthSearch,
    effective_depth_m,
    initial_depth_m,
    minimum_beam_width_m,
    one_layer,
)
from engine.results.status import CheckStatus


# --- V1: ancho -------------------------------------------------------------------------------------

def test_en_las_vigas_largas_del_edificio_gobierna_ln_entre_20():
    # Ejes 3 a 6: 6,60 m entre ejes y columnas de 0,40 m → ln = 6,20 m → 0,31 m → 0,35 m con redondeo.
    assert minimum_beam_width_m(6.20, 0.25) == pytest.approx(0.35)
    assert minimum_beam_width_m(6.20, 0.25, round_up_m=0.0) == pytest.approx(0.31)


def test_en_las_cortas_gobierna_la_columna():
    # Ejes 1 y 2: ln = 2,65 − 0,20 − 0,15 = 2,30 m → 0,115 m < 0,25 m.
    assert minimum_beam_width_m(2.30, 0.25) == pytest.approx(0.25)


def test_no_se_exige_mas_de_450_mm():
    assert minimum_beam_width_m(12.0, 0.25, round_up_m=0.0) == pytest.approx(0.45)


# --- V2: peraltes y d -------------------------------------------------------------------------------

def test_h0_es_la_septima_parte_de_la_distancia_entre_ejes():
    assert initial_depth_m(6.60) == pytest.approx(0.942857, rel=1e-6)


def test_los_peraltes_van_de_h0_redondeado_al_tope():
    b = BeamDepthSearch(cover_mm=40.0, stirrup_designation='3/8"')
    h = b.depths(6.60)
    assert h[0] == pytest.approx(0.95) and h[-1] <= 1.5 * 6.60 / 7 + 1e-9
    assert all(y - x == pytest.approx(0.05) for x, y in zip(h, h[1:]))


def test_d_descuenta_recubrimiento_estribo_y_media_barra():
    assert effective_depth_m(0.70, 0.040, 0.0095, 15.9) == pytest.approx(0.70 - 0.040 - 0.0095 - 0.00795)


def test_la_capa_es_la_barra_mas_delgada_que_cabe_con_la_distancia_libre():
    # b = 0,25 m, rec 40 mm, estribo 9,5 mm: quedan 0,25 − 2·0,0495 = 0,151 m para las barras.
    # 5 cm² → 1/2" pide 4 barras (5,16 cm²): libre = (0,151 − 4·0,0127)/3 = 0,0334 ≥ 25 mm → cabe.
    capa = one_layer(5.0e-4, 0.25, 0.040, 0.0095)
    assert capa.bar.designation == '1/2"' and capa.count == 4
    # 3/8" pediría 8 barras: libre = (0,151 − 8·0,0095)/7 = 0,0107 < 25 mm → no cabe.


def test_si_ninguna_barra_cabe_no_hay_capa():
    assert one_layer(40e-4, 0.20, 0.050, 0.0095) is None


# --- La búsqueda en el sistema ---------------------------------------------------------------------

def _sistema(**kw):
    from tests.test_fase13_doble_lindero_sistema import (
        ACERO, CONCRETO, SUELO, E060ConcreteCode, KernCheckModel, TopCoverDeclaration, _lado, _vigas,
        solve_double_edge,
    )

    vigas = [v.model_copy(update={"depth_search": BeamDepthSearch(cover_mm=40.0, stirrup_designation='3/8"', **kw)})
             for v in _vigas()]
    return solve_double_edge(
        _lado("A", 1.2, 200.0, 30.0, -1.0), _lado("E", 1.2, 200.0, 30.0, +1.0), vigas,
        soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
    )


def _entrada(r, viga="viga_1"):
    return next(e for e in r.trace.entries if e.id == "beam_depth" and e.scope == viga)


def test_elige_el_primer_peralte_que_verifica_y_d_sale_de_su_capa():
    from engine.codes.peru.rebar_catalog_peru import rebar_by_designation

    r = _sistema()
    e = _entrada(r)
    assert e.status is CheckStatus.INFO
    v = r.beams[0]
    assert v.h_m >= initial_depth_m(6.90) - 1e-9 and v.status is not CheckStatus.FAIL
    # d = h − 40 mm − estribo de 3/8" − db/2, con db la barra de la capa elegida.
    designacion = e.equation_substituted.split("Ø")[-1].strip()
    db = rebar_by_designation(designacion).diameter_mm / 1000.0
    assert v.d_m == pytest.approx(v.h_m - 0.040 - 0.0095 - db / 2.0, abs=1e-9)


def test_los_peraltes_descartados_antes_del_elegido_fallaban():
    e = _entrada(_sistema())
    probados = e.equation_substituted.split(" | ")[2].split("; ")
    for p in probados[:-1]:
        assert "FAIL" in p or "sin capa" in p, p


def test_si_ninguno_del_rango_verifica_no_se_elige_ninguno():
    # Un tope igual a h₀ y una viga imposible: b demasiado angosta para cualquier capa.
    from tests.test_fase13_doble_lindero_sistema import (
        ACERO, CONCRETO, SUELO, E060ConcreteCode, KernCheckModel, TopCoverDeclaration, _lado, _vigas,
        solve_double_edge,
    )

    vigas = [v.model_copy(update={
        "beam": v.beam.model_copy(update={"b_m": 0.12}),
        "depth_search": BeamDepthSearch(cover_mm=40.0, stirrup_designation='3/8"', max_factor=1.0),
    }) for v in _vigas()]
    r = solve_double_edge(
        _lado("A", 1.2, 200.0, 30.0, -1.0), _lado("E", 1.2, 200.0, 30.0, +1.0), vigas,
        soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
    )
    e = _entrada(r)
    assert e.status is not CheckStatus.INFO and "elegido h" not in e.equation_substituted



def test_la_api_busca_el_peralte_y_rechaza_un_estribo_que_no_existe():
    from fastapi.testclient import TestClient

    from api.server import app
    from tests.test_fase13_doble_lindero_sistema import _peticion

    c = TestClient(app)
    p = _peticion()
    for v in p["beams"]:
        v["depth_search"] = {"cover": {"case": "contacto_suelo_barras_pequenas"}, "stirrup_designation": '3/8"'}
    r = c.post("/api/design-double-edge", json=p)
    assert r.status_code == 200, r.text[:300]
    viga = r.json()["alternatives"][0]["beams"][0]
    assert viga["status"] != "FAIL"
    p["beams"][0]["depth_search"]["stirrup_designation"] = '7/16"'
    assert c.post("/api/design-double-edge", json=p).status_code == 422
