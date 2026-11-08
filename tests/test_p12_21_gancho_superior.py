"""P12-21 B (decisión del proyectista, 2026-11-07): gancho de la barra SUPERIOR, declarado aparte.

Con la columna en el borde, la barra superior que trabaja en la cara del voladizo largo solo
dispone, hacia el borde, del ancho de la columna menos el recubrimiento: igual que la inferior.
El gancho de la parrilla inferior (`hook_type_x/_y`) no se extiende a la superior; la superior
tiene el suyo (`top_hook_type_x/_y`), sin valor por defecto. Nunca se asume.
"""

from __future__ import annotations

import math

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.foundation.depth_solver import evaluate_candidate
from engine.reinforcement.face_reinforcement import select_face_rebar
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel
from tests.freeze.cases import CASES


def _caso(nombre: str):
    return next(c for c in CASES if c.name == nombre)


def _evaluar(caso, **cambios):
    return evaluate_candidate(
        B_m=caso.B_m, L_m=caso.L_m, h_m=caso.h_m, column=caso.column, soil=caso.soil,
        concrete=caso.concrete, steel=caso.steel, load_case_set=caso.load_case_set,
        code=E060ConcreteCode(), contact_model=KernCheckModel(),
        depth_params=caso.depth_params.model_copy(update=cambios), placement=caso.placement,
        **caso.extra,
    )


def test_con_gancho_la_longitud_exigida_es_la_ldg_de_12_5_escrita_a_mano():
    """§12.5.2: ldg = 0,24·fy/√f'c·db, no menor que 8·db ni 150 mm (§12.5.1)."""
    fy, fc = 420.0, 21.0
    recta = select_face_rebar("superior", 0.004032, width_m=3.2, h_m=0.70, cover_m=0.04,
                              fy_MPa=fy, fc_MPa=fc, available_length_m=0.425)
    con = select_face_rebar("superior", 0.004032, width_m=3.2, h_m=0.70, cover_m=0.04,
                            fy_MPa=fy, fc_MPa=fc, available_length_m=0.425, hook_type="90")
    db = con.diameter_mm / 1000.0
    ldg = max(0.24 * fy / math.sqrt(fc) * db, 8 * db, 0.150)
    assert con.ld_required_m == pytest.approx(ldg, rel=1e-9)
    assert con.development_ok and con.status is CheckStatus.PASS
    assert not recta.development_ok and recta.status is CheckStatus.FAIL
    assert "Gancho de 90°" in con.development_note
    assert "no se asume ningún gancho" in recta.development_note


@pytest.mark.parametrize("nombre", ["16_columna_de_borde", "18_borde_con_momento"])
def test_columna_de_borde_el_gancho_superior_declarado_resuelve_el_desarrollo(nombre):
    con = _evaluar(_caso(nombre))  # el caso congelado ya lo declara (P12-21 B)
    sin = _evaluar(_caso(nombre), top_hook_type_x="ninguno")
    assert con.top_reinforcement.x.rebar.development_ok
    assert con.trace.by_id("top_reinforcement_x").status is not CheckStatus.FAIL
    assert sin.top_reinforcement.x.status is CheckStatus.FAIL
    assert "Acero superior X no cumple." in sin.discard_reasons
    assert "Acero superior X no cumple." not in con.discard_reasons


def test_el_gancho_inferior_no_se_extiende_a_la_barra_superior():
    """Declarar el gancho de la parrilla inferior no declara el de la superior."""
    r = _evaluar(_caso("16_columna_de_borde"), top_hook_type_x="ninguno")
    assert r.development_x.uses_hook                     # la inferior sí lo tiene
    assert not r.top_reinforcement.x.rebar.development_ok  # la superior, recta, no cabe


def test_esquina_ganchos_superiores_en_las_dos_direcciones():
    r = _evaluar(_caso("17_columna_de_esquina"))
    assert r.top_reinforcement.x.status is not CheckStatus.FAIL
    assert r.top_reinforcement.y.status is not CheckStatus.FAIL
