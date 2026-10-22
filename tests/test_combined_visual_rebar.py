"""Armado ORIENTATIVO de la combinada en la escena 3D (decisión del proyectista, 2026-10-22).

Lo que estos tests protegen: el dibujo toma del cálculo la cantidad, el diámetro y el
recubrimiento de cada grupo de barras, no altera nada del resultado y queda siempre dentro
de la zapata. La POSICIÓN es convención de dibujo y así se declara (`bars_note`).
"""

from __future__ import annotations

import pytest

from engine.optimization.combined_generator import build_layout, rank_combined_alternatives
from engine.visualization.combined_scene import build_combined_scene
from engine.visualization.combined_visual_rebar import (
    COMBINED_VISUAL_REBAR_NOTE,
    build_combined_visual_bars,
)
from tests.test_combined_footing_phase2 import _specs
from tests.test_combined_scene_pendiente1 import _barrido

TOL = 1e-9


def _escena(**kw):
    params, g = _barrido(**kw)
    mejor = rank_combined_alternatives(g.valid)[0].alternative
    layout = build_layout(_specs(), mejor.length_m, mejor.width_m,
                          params.first_column_edge_distance_m, params.longitudinal_direction)
    return build_combined_scene(layout, mejor), mejor.result, layout


@pytest.fixture(scope="module")
def escena():
    return _escena()


def _grupo(sc, nombre):
    return [b for b in sc.bars if b.group == nombre]


def test_la_escena_declara_que_el_armado_es_orientativo(escena):
    sc, _, _ = escena
    assert sc.bars
    assert sc.bars_note == COMBINED_VISUAL_REBAR_NOTE
    assert "orientativo" in sc.bars_note and "No es plano de construcción" in sc.bars_note


def test_cantidad_y_diametro_son_los_del_calculo(escena):
    sc, r, _ = escena
    caras = [("long_inf", r.bottom_face), ("long_sup", r.top_face)]
    caras += [(f"franja:{f.column_label}", f) for f in r.transverse_strips]
    caras += [("fuera_franjas", r.transverse_outside_strips)]  # D-1c
    for grupo, diseno in caras:
        barras = _grupo(sc, grupo)
        if diseno is None or diseno.rebar is None:
            assert barras == [], grupo
            continue
        assert len(barras) == diseno.rebar.n_bars, grupo
        assert {b.diameter_m for b in barras} == {diseno.rebar.diameter_mm / 1000.0}, grupo
        assert {b.designation for b in barras} == {diseno.rebar.bar_designation}, grupo
    assert {b.group for b in sc.bars} <= {g for g, _ in caras}


def test_las_barras_corren_en_su_direccion_y_quedan_dentro_de_la_zapata(escena):
    sc, r, _ = escena
    eje = r.longitudinal_direction
    rec = r.bottom_face.cover_m
    for b in sc.bars:
        esperado = eje if b.group.startswith("long") else ("Y" if eje == "X" else "X")
        assert b.direction == esperado
        delta = (b.end.x - b.start.x, b.end.y - b.start.y, b.end.z - b.start.z)
        a_lo_largo = delta[0] if b.direction == "X" else delta[1]
        assert abs(a_lo_largo - b.length_m) < TOL
        assert abs(delta[1 if b.direction == "X" else 0]) < TOL and abs(delta[2]) < TOL
        for p in (b.start, b.end):
            assert abs(p.x) <= r.B_m / 2 - rec + TOL
            assert abs(p.y) <= r.L_m / 2 - rec + TOL
            assert rec <= p.z - b.diameter_m / 2 + TOL
            rec_sup = r.top_face.cover_m if r.top_face is not None else rec
            assert p.z + b.diameter_m / 2 <= r.h_m - rec_sup + TOL


def test_capas_inferiores_y_superior(escena):
    sc, r, _ = escena
    z_long = {b.start.z for b in _grupo(sc, "long_inf")}
    z_franjas = {b.start.z for b in sc.bars if b.group.startswith("franja:")}
    assert len(z_long) == 1 and max(z_long) < min(z_franjas)
    if r.top_face is not None and r.top_face.rebar is not None:
        assert min(b.start.z for b in _grupo(sc, "long_sup")) > max(z_franjas)


def test_cada_franja_queda_centrada_en_su_columna_cuando_cabe(escena):
    sc, r, layout = escena
    eje = r.longitudinal_direction
    disponible = layout.longitudinal_length_m - 2 * r.bottom_face.cover_m
    for f in r.transverse_strips:
        barras = _grupo(sc, f"franja:{f.column_label}")
        if not barras:
            continue
        col = next(c for c in layout.columns if c.label == f.column_label)
        centro_col = col.offset_x_m if eje == "X" else col.offset_y_m
        pos = [b.start.x if eje == "X" else b.start.y for b in barras]
        centro = (min(pos) + max(pos)) / 2
        if abs(centro_col) + f.strip_width_m / 2 <= disponible / 2:
            assert abs(centro - centro_col) < 1e-9


def test_una_franja_que_rebasa_se_corre_hacia_dentro_y_no_se_sale(escena):
    _, r, layout = escena
    f0 = r.transverse_strips[0]
    ancha = f0.model_copy(update={"strip_width_m": layout.longitudinal_length_m * 3})
    r2 = r.model_copy(update={"transverse_strips": [ancha]})
    barras = build_combined_visual_bars(layout, r2)
    franja = [b for b in barras if b.group.startswith("franja:")]
    assert len(franja) == f0.rebar.n_bars
    eje = r.longitudinal_direction
    limite = layout.longitudinal_length_m / 2 - r.bottom_face.cover_m
    for b in franja:
        s = b.start.x if eje == "X" else b.start.y
        assert abs(s) + b.diameter_m / 2 <= limite + TOL


def test_el_armado_orientativo_no_cambia_el_resultado(escena):
    sc, r, _ = escena
    antes = r.model_dump()
    build_combined_visual_bars(escena[2], r)
    assert r.model_dump() == antes
    assert (sc.B_m, sc.L_m, sc.h_m) == (r.B_m, r.L_m, r.h_m)


def test_la_api_entrega_las_barras_en_la_escena():
    from fastapi.testclient import TestClient

    from api.server import app
    from tests.test_api_combined_phase2 import _request

    res = TestClient(app).post("/api/design-combined", json=_request())
    assert res.status_code == 200
    sc = res.json()["scene"]
    if sc is None:
        pytest.skip("sin alternativa aceptada en la petición de referencia")
    assert sc["bars"] and sc["bars_note"] == COMBINED_VISUAL_REBAR_NOTE
    assert {"group", "direction", "layer", "designation", "diameter_m", "start", "end"} <= set(sc["bars"][0])


def test_el_minimo_fuera_de_franjas_va_en_los_huecos(escena):
    """D-1c: sus barras quedan fuera de toda franja dibujada, a la misma cota que las franjas."""
    sc, r, _ = escena
    eje = r.longitudinal_direction
    pos = lambda b: b.start.x if eje == "X" else b.start.y
    franjas = {}
    for b in sc.bars:
        if b.group.startswith("franja:"):
            franjas.setdefault(b.group, []).append(pos(b))
    fuera = _grupo(sc, "fuera_franjas")
    assert len(fuera) == r.transverse_outside_strips.rebar.n_bars
    for b in fuera:
        for xs in franjas.values():
            assert not (min(xs) < pos(b) < max(xs)), "una barra de fuera de franjas cae dentro de una franja"
    # Encima de la longitudinal inferior, como las franjas: rec + db_long + db/2.
    db_long = r.bottom_face.rebar.diameter_mm / 1000.0
    db = r.transverse_outside_strips.rebar.diameter_mm / 1000.0
    for b in fuera:
        assert b.start.z == pytest.approx(r.bottom_face.cover_m + db_long + db / 2.0)
