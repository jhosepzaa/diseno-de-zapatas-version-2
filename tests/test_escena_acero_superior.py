"""Escena 3D de la aislada con la parrilla SUPERIOR (Fase 12, P12-6 A; presentación).

La escena dibuja lo que el motor ya resolvió: número de barras, diámetro, separación,
recubrimiento y gancho declarado. No recalcula nada. Sin acero superior, no cambia.
"""

from __future__ import annotations

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.foundation.depth_solver import evaluate_candidate
from engine.soil.contact_pressure import KernCheckModel
from engine.visualization.scene_dto import build_footing_scene
from tests.freeze.cases import CASES


def _candidato(nombre: str):
    c = next(x for x in CASES if x.name == nombre)
    r = evaluate_candidate(
        B_m=c.B_m, L_m=c.L_m, h_m=c.h_m, column=c.column, soil=c.soil, concrete=c.concrete,
        steel=c.steel, load_case_set=c.load_case_set, code=E060ConcreteCode(),
        contact_model=KernCheckModel(), depth_params=c.depth_params, placement=c.placement, **c.extra,
    )
    return c, r


def _escena(c, r, **extra):
    return build_footing_scene(
        alternative_id="T", status=r.overall_status, B_m=r.B_m, L_m=r.L_m, h_m=r.h_m, d_m=r.d_m,
        cover_m=0.075, column_bx_m=c.column.bx_m, column_by_m=c.column.by_m,
        column_offset_x_m=c.placement.offset_x_m if c.placement else 0.0,
        column_offset_y_m=c.placement.offset_y_m if c.placement else 0.0,
        rebar_geometry=r.rebar_geometry, designation_x=r.rebar_x.bar_designation,
        designation_y=r.rebar_y.bar_designation, label_x="x", label_y="y", **extra,
    )


def test_la_parrilla_superior_es_la_del_motor():
    c, r = _candidato("16_columna_de_borde")
    sup = r.top_reinforcement
    assert sup is not None and sup.x.rebar is not None  # el caso la requiere (P12-21 B)
    escena = _escena(c, r, top_reinforcement=sup,
                     top_hooks=(c.depth_params.top_hook_type_x, c.depth_params.top_hook_type_y))
    barras = [b for b in escena.bars if b.layer == "cara_superior" and b.direction == "X"]
    assert len(barras) == sup.x.rebar.n_bars
    assert all(b.diameter_m == pytest.approx(sup.x.rebar.diameter_mm / 1000.0) for b in barras)
    # Arriba, con el recubrimiento que usó el motor (a mano: h − rec − db/2).
    z = r.h_m - sup.x.cover_mm / 1000.0 - sup.x.rebar.diameter_mm / 2000.0
    assert all(b.start.z == pytest.approx(z) for b in barras)
    assert all(b.has_hook and b.hook_type == "90" for b in barras)
    capa = next(l for l in escena.layers if l.layer == "cara_superior" and l.direction == "X")
    assert capa.n_bars == sup.x.rebar.n_bars and capa.bar_designation == sup.x.rebar.bar_designation


def test_sin_acero_superior_la_escena_no_cambia():
    c, r = _candidato("01_cuadrada_centrada")
    assert r.top_reinforcement is None
    antes = _escena(c, r)
    despues = _escena(c, r, top_reinforcement=None)
    assert antes.model_dump() == despues.model_dump()
    assert not [b for b in despues.bars if b.layer == "cara_superior"]


def test_la_memoria_lleva_la_tabla_del_acero_superior_solo_cuando_existe():
    from types import SimpleNamespace

    from engine.reports.report_builder import _rebar_tables

    c, r = _candidato("16_columna_de_borde")
    tabla = _rebar_tables(SimpleNamespace(candidate=r))[-1]
    assert "cara superior" in tabla.title
    rb = r.top_reinforcement.x.rebar
    assert tabla.rows[0][4] == f"{rb.bar_designation} @ {rb.spacing_m * 100:.1f} cm"
    assert tabla.rows[0][7] == r.top_reinforcement.x.status.value
    c, r = _candidato("01_cuadrada_centrada")
    assert all("cara superior" not in t.title for t in _rebar_tables(SimpleNamespace(candidate=r)))
