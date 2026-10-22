"""H5 (ronda del 2026-10-22): la traza de la combinada emite lo que la aislada ya emitía.

`docs/auditoria_paridad_tipologias.md` §H5: la combinada no emitía `self_weight`,
`column_placement` ni las limitaciones del registro. No faltaba ningún cálculo; faltaba poder
auditar esos números en la memoria. Las entradas son PASS o INFO: no cambian ningún estado.
"""

from __future__ import annotations

import pytest

from engine.foundation.self_weight import compute_self_weight
from engine.results.status import CheckStatus
from tests.freeze.cases import COMBINED_CASES
from tests.freeze.test_freeze_isolated import _solve_combined

K2 = next(k for k in COMBINED_CASES if k.name.startswith("K2"))


def test_peso_propio_a_mano_y_el_mismo_que_usa_el_calculo():
    """K2: 7,20 × 3,80 m, h = 0,80 m, Df = 1,50 m, γc = 24 y γs = 18 kN/m³.
    W = 24·7,2·3,8·0,8 + 18·7,2·3,8·0,7 = 525,312 + 344,736 = 870,048 kN."""
    r = _solve_combined(K2)
    e = r.trace.by_id("self_weight")
    assert e.result_value == pytest.approx(870.048, abs=1e-9)
    s = K2.soil
    w = compute_self_weight(r.B_m, r.L_m, r.h_m, s.Df_m, K2.concrete.unit_weight_kNm3, s.gamma_kNm3)
    assert e.result_value == w.W_total_kN
    assert e.status is CheckStatus.PASS and e.hypotheses


def test_una_posicion_por_columna_con_sus_voladizos():
    r = _solve_combined(K2)
    for col in K2.layout.columns:
        e = r.trace.by_id(f"column_placement_{col.label}")
        assert e.status is CheckStatus.PASS and e.hypotheses
        assert e.result_value == pytest.approx(col.placement.min_clearance_m(r.B_m, r.L_m))
    # C1 al ras del borde: voladizo nulo de ese lado y holgura cero.
    assert r.trace.by_id("column_placement_C1").result_value == pytest.approx(0.0)


def test_el_estado_no_cambia_por_las_entradas_nuevas():
    for case in COMBINED_CASES:
        r = _solve_combined(case)
        nuevas = [e for e in r.trace.entries
                  if e.id == "self_weight" or e.id.startswith(("column_placement_", "limitation_"))]
        assert nuevas and all(not e.status.discards for e in nuevas)


def test_la_limitacion_del_registro_llega_una_sola_vez():
    """Reducción sísmica pedida en modo directo: limitación informativa, aunque la activen
    todas las columnas, una sola entrada."""
    from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
    from engine.foundation.combined_solver import solve_combined_footing
    from tests.freeze.test_freeze_isolated import CODE, CONTACT_MODEL

    cols = []
    for col in K2.layout.columns:
        s0 = col.loads.service[0]
        sismo = LoadCombination(name="S2", type=LoadCombinationType.SERVICIO, P_kN=s0.P_kN,
                                Mx_kNm=s0.Mx_kNm, includes_seismic_loads=True)
        u2 = col.loads.factored[0].model_copy(update={"name": "U2"})
        cols.append(col.model_copy(update={"loads": LoadCaseSet(
            service=[*col.loads.service, sismo], factored=[*col.loads.factored, u2])}))
    layout = K2.layout.model_copy(update={"columns": cols})
    soil = K2.soil.model_copy(update={"allow_seismic_reduction_80pct": True})
    r = solve_combined_footing(layout, K2.h_m, soil=soil, concrete=K2.concrete, steel=K2.steel,
                               code=CODE, contact_model=CONTACT_MODEL, top_cover=K2.top_cover)
    lims = [e for e in r.trace.entries if e.id == "limitation_seismic_reduction_80pct"]
    assert len(lims) == 1 and lims[0].status is CheckStatus.INFO and lims[0].hypotheses
