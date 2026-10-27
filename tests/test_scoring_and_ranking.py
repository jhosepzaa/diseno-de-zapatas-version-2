import pytest

from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.search_parameters import GeometrySearchParameters
from engine.optimization.alternative_generator import generate_alternatives
from engine.optimization.pareto import PARETO_OBJECTIVES, pareto_front
from engine.optimization.ranker import rank_alternatives, render_ranking_text
from engine.optimization.ordering import ORDER_CRITERION_NOTE, order_key
from tests.golden_cases.common import (
    CODE,
    COLUMN_40x40,
    CONCRETE_21,
    CONTACT_MODEL,
    DEPTH_PARAMS_DEFAULT,
    SOIL_150_BRUTA,
    STEEL_420,
)

LOADS = LoadCaseSet(
    service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=400.0)],
    factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=560.0)],
)
GEOM = GeometrySearchParameters(
    B_min_m=1.4, B_max_m=3.0, B_step_m=0.2, L_min_m=1.4, L_max_m=3.0, L_step_m=0.2, max_LB_ratio=1.6
)


def _alternatives():
    return generate_alternatives(
        column=COLUMN_40x40, soil=SOIL_150_BRUTA, concrete=CONCRETE_21, steel=STEEL_420,
        load_case_set=LOADS, code=CODE, contact_model=CONTACT_MODEL,
        geometry_params=GEOM, depth_params=DEPTH_PARAMS_DEFAULT,
    )


"""Orden de las alternativas (2026-10-27): menor volumen de concreto, luego menor masa de
acero, luego id. Los pesos de optimización y la puntuación ponderada se retiraron del motor."""


# --- Criterio de orden -------------------------------------------------------------

def test_la_primera_es_la_de_menor_volumen_de_concreto():
    alt_set = _alternatives()
    mejor = rank_alternatives(alt_set).best().alternative
    assert mejor.metrics.concrete_volume_m3 == min(a.metrics.concrete_volume_m3 for a in alt_set.valid)


def test_el_orden_completo_es_volumen_luego_acero_luego_id():
    """Reconstrucción independiente del orden, sin llamar a `order_key`."""
    alt_set = _alternatives()
    esperado = sorted(alt_set.valid, key=lambda a: (a.metrics.concrete_volume_m3, a.metrics.steel_mass_kg, a.id))
    obtenido = [s.alternative.id for s in rank_alternatives(alt_set).all_ranked]
    assert obtenido == [a.id for a in esperado]


def test_a_igual_volumen_desempata_el_acero_y_luego_el_id():
    class M:
        def __init__(self, v, s):
            self.concrete_volume_m3, self.steel_mass_kg = v, s
    claves = sorted([order_key(M(2.0, 90.0), "B"), order_key(M(2.0, 80.0), "C"), order_key(M(2.0, 80.0), "A"),
                     order_key(M(1.5, 200.0), "Z")])
    assert [c[2] for c in claves] == ["Z", "A", "C", "B"]


def test_ya_no_hay_puntuacion_ni_pesos():
    result = rank_alternatives(_alternatives())
    assert not hasattr(result.top[0], "score") and not hasattr(result, "weights")
    import importlib.util
    assert importlib.util.find_spec("engine.optimization.scoring") is None


def test_la_nota_del_criterio_dice_que_ordenar_no_aprueba():
    assert "menor volumen de concreto" in ORDER_CRITERION_NOTE
    assert "no aprueba" in ORDER_CRITERION_NOTE


# --- Ranking ------------------------------------------------------------------------

def test_ranking_is_sorted_and_ranks_are_sequential():
    result = rank_alternatives(_alternatives(), top_n=5)
    volumenes = [s.alternative.metrics.concrete_volume_m3 for s in result.all_ranked]
    assert volumenes == sorted(volumenes)
    assert [s.rank for s in result.all_ranked] == list(range(1, len(result.all_ranked) + 1))


def test_top_n_respected():
    result = rank_alternatives(_alternatives(), top_n=5)
    assert len(result.top) <= 5
    assert result.top[0].rank == 1


def test_ranking_is_deterministic():
    a = rank_alternatives(_alternatives(), top_n=5)
    b = rank_alternatives(_alternatives(), top_n=5)
    assert [s.alternative.id for s in a.top] == [s.alternative.id for s in b.top]


def test_render_ranking_text_includes_top_rows():
    result = rank_alternatives(_alternatives(), top_n=5)
    text = render_ranking_text(result)
    assert "SCORE" not in text
    for item in result.top:
        assert item.alternative.id in text


# --- Pareto ---------------------------------------------------------------------------

def test_pareto_front_is_non_empty_subset():
    alts = _alternatives().valid
    result = pareto_front(alts)
    assert 0 < result.front_size <= len(alts)
    front_ids = {a.id for a in result.front}
    assert front_ids.issubset({a.id for a in alts})
    assert result.dominated_count == len(alts) - result.front_size


def test_no_front_member_is_dominated_by_any_other_alternative():
    alts = _alternatives().valid
    result = pareto_front(alts)
    objectives = [PARETO_OBJECTIVES[name] for name in result.objectives]
    for member in result.front:
        member_values = [f(member) for f in objectives]
        for other in alts:
            if other.id == member.id:
                continue
            other_values = [f(other) for f in objectives]
            not_worse = all(o <= m + 1e-12 for o, m in zip(other_values, member_values))
            strictly_better = any(o < m - 1e-12 for o, m in zip(other_values, member_values))
            assert not (not_worse and strictly_better), f"{member.id} dominada por {other.id}"


def test_single_objective_front_contains_the_minimum():
    alts = _alternatives().valid
    result = pareto_front(alts, objectives=("volumen_concreto",))
    best_volume = min(a.metrics.concrete_volume_m3 for a in alts)
    assert any(a.metrics.concrete_volume_m3 == pytest.approx(best_volume) for a in result.front)


def test_unknown_objective_rejected():
    with pytest.raises(ValueError, match="no reconocido"):
        pareto_front(_alternatives().valid, objectives=("costo_monetario",))


def test_ranking_reports_how_many_alternatives_carry_warnings():
    result = rank_alternatives(_alternatives())
    assert result.n_with_warnings >= 0
    assert result.n_with_warnings <= len(result.all_ranked)
