"""Fase 5 (2026-10-23): la conectada en el visor principal, con su acero.

- Zapatas: la parrilla que resolvió el motor (`FootingRebarGeometry`), con la MISMA función
  de colocación que la aislada, llevada al sistema local de la viga.
- Viga: ORIENTATIVA por decisión del proyectista. Barras de 3/4", n = ⌈As/A_barra⌉ en cada
  cara, entre los ejes de las columnas, a la cota del peralte efectivo declarado.
- Una escena por terna del Top-N; la tabla comparativa no la lleva.
"""

from __future__ import annotations

import copy
import json
import math

import pytest
from fastapi.testclient import TestClient

from api import schemas, server
from api.server import app
from engine.visualization.connected_scene import _footing_bars, build_connected_scene

AREA_3_4 = 284.0e-6   # m², catálogo peruano: 3/4" = 284 mm²
TOL = 1e-9


def _peticion() -> dict:
    with open("docs/contratos/ejemplos/conectada.zapata.json", encoding="utf-8") as f:
        return copy.deepcopy(json.load(f)["peticion"])


@pytest.fixture(scope="module")
def sistema():
    req = schemas.ConnectedDesignRequest.model_validate(_peticion())
    layout = server._build_connected_layout(req)
    conjunto = server._run_connected_search(req)
    assert conjunto.accepted, "el ejemplo debe tener ternas aceptadas"
    alt = conjunto.accepted[0]
    return layout, alt, build_connected_scene(layout, alt)


def test_cada_zapata_lleva_su_parrilla_del_motor(sistema):
    _, alt, sc = sistema
    for cual in ("exterior", "interior"):
        g = getattr(alt.result, cual).rebar_geometry
        barras = [b for b in sc.bars if b.element == cual]
        assert len(barras) == g.layer_x.n_bars + g.layer_y.n_bars
        assert {b.diameter_m for b in barras} == {g.layer_x.bar_diameter_m, g.layer_y.bar_diameter_m}
        assert not any(b.orientative for b in barras)


def test_las_barras_de_cada_zapata_quedan_dentro_de_ella(sistema):
    _, _, sc = sistema
    for cual, caja in (("exterior", sc.exterior_footing), ("interior", sc.interior_footing)):
        cx, sx, sy, h = caja.center.x, caja.size.x, caja.size.y, caja.size.z
        for b in (b for b in sc.bars if b.element == cual):
            for p in (b.start, b.end):
                assert abs(p.x - cx) <= sx / 2 + TOL
                assert abs(p.y) <= sy / 2 + TOL
                assert 0 < p.z < h


def test_la_viga_es_orientativa_con_3_4_y_cubre_las_areas(sistema):
    layout, alt, sc = sistema
    viga = [b for b in sc.bars if b.element == "viga"]
    assert viga and all(b.orientative and b.diameter_m == pytest.approx(0.0191) for b in viga)
    for capa, As, z in (("superior", alt.result.beam.As_negative_m2, layout.beam.d_m),
                        ("inferior", alt.result.beam.As_positive_m2, layout.beam.h_m - layout.beam.d_m)):
        barras = [b for b in viga if b.layer == capa]
        esperado = math.ceil(As / AREA_3_4 - 1e-9) if As > 0 else 0
        assert len(barras) == esperado, capa
        assert all(b.start.z == pytest.approx(z) for b in barras)
        # Rectas entre los ejes de las columnas.
        assert all(b.start.x == pytest.approx(sc.exterior_column_axis_x_m) and
                   b.end.x == pytest.approx(sc.interior_column_axis_x_m) for b in barras)
    assert "orientativo" in sc.bars_note


def test_con_la_viga_sobre_y_se_giran_las_parrillas(sistema):
    _, alt, _ = sistema
    cand = alt.result.exterior
    en_x = _footing_bars(cand, 10.0, False, "exterior")
    en_y = _footing_bars(cand, 10.0, True, "exterior")
    for a, b in zip(en_x, en_y):
        assert (b.start.x - 10.0, b.start.y) == (pytest.approx(a.start.y), pytest.approx(a.start.x - 10.0))


def test_api_una_escena_por_terna_del_top_n():
    d = TestClient(app).post("/api/design-connected", json=_peticion()).json()
    assert d["accepted"]
    for a in d["accepted"]:
        assert a["scene"]["alternative_id"] == a["id"] and a["scene"]["bars"]
    assert d["scene"] == d["accepted"][0]["scene"]
    assert all(fila.get("scene") is None for fila in d["comparison"])
