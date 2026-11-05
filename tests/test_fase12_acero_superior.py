"""Fase 12 · acero de la cara superior (P12-6 A; decisiones P12-14 a P12-19, 2026-11-05).

Las reconstrucciones se escriben a mano, sin llamar al código que se prueba (CLAUDE.md §12):
el momento del campo triangular se integra con Simpson sobre la fórmula cerrada del bloque.
"""

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.domain.load_cases import (
    ActionLevel,
    CombinationDefinition,
    LoadCase,
    LoadCaseKind,
    derive_load_case_set,
)
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.search_parameters import DepthSearchParameters
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.depth_solver import evaluate_candidate
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel

SERV = LoadCombinationType.SERVICIO
FACT = LoadCombinationType.FACTORIZADA
FC, FY = 21.0, 420.0
B, L, H = 3.0, 2.0, 0.6
GAMMA_S, DF = 18.0, 1.5


def _suelo() -> SoilProfile:
    return SoilProfile(qadm_kPa=400.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=GAMMA_S, Df_m=DF)


def _evaluar(cargas, **params):
    return evaluate_candidate(
        B_m=B, L_m=L, h_m=H, column=Column(shape="cuadrada", bx_m=0.4, by_m=0.4),
        soil=_suelo(), concrete=MaterialConcrete(fc_MPa=FC), steel=MaterialSteel(fy_MPa=FY),
        load_case_set=cargas, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        depth_params=DepthSearchParameters(h_min_m=0.5, h_max_m=1.0, h_step_m=0.1, **params),
    )


def _directas(P_u, M_u, sismo=False) -> LoadCaseSet:
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=SERV, P_kN=500.0, Mx_kNm=50.0)],
        factored=[LoadCombination(name="U1", type=FACT, P_kN=P_u, Mx_kNm=M_u, includes_seismic_loads=sismo)],
    )


def _peso_a_mano() -> float:
    gamma_c = MaterialConcrete(fc_MPa=FC).unit_weight_kNm3
    return B * L * (gamma_c * H + GAMMA_S * (DF - H))


def _momento_superior_a_mano(P_u: float, M_u: float, f: float) -> float:
    """M⁻ en la cara −x (x0 = −0,20 m), campo triangular uniaxial con la carga total.

        Wu = f·W;  Pt = Pu + Wu;  e_t = Mu/Pt (W en el centroide)
        a = 3·(B/2 − e_t);  q(x) = q0·(x − x_s)/a desde x_s = B/2 − a;  q0 = 2·Pt/(a·L)
        M⁻ = wu·L·c²/2 − L·∫ q(x)·(x0 − x) dx,  wu = Wu/(B·L),  c = x0 + B/2
    """
    Wu = f * _peso_a_mano()
    Pt = P_u + Wu
    e_t = M_u / Pt
    a = 3.0 * (B / 2 - e_t)
    assert a < B, "el caso debe despegar"
    x_s = B / 2 - a
    q0 = 2.0 * Pt / (a * L)
    x0 = -0.20
    n = 2000
    lo, hi = max(x_s, -B / 2), x0
    hpaso = (hi - lo) / n
    def g(x):
        return q0 * (x - x_s) / a * (x0 - x)
    s = g(lo) + g(hi) + sum((4 if i % 2 else 2) * g(lo + i * hpaso) for i in range(1, n))
    Mq = L * s * hpaso / 3.0
    c = x0 + B / 2
    return Wu / (B * L) * L * c * c / 2.0 - Mq


def test_con_contacto_total_no_hay_acero_superior():
    cand = _evaluar(_directas(600.0, 100.0), self_weight_dead_load_factor=1.25)
    assert cand.top_reinforcement is None
    for d in ("x", "y"):
        e = cand.trace.by_id(f"top_reinforcement_{d}")
        assert e.status is CheckStatus.INFO
        assert e.result_value <= 0.0  # M⁻ = −M⁺ por superposición


def test_despegue_uniaxial_reconstruccion_a_mano_del_momento_negativo():
    P_u, M_u, f = 600.0, 600.0, 1.25
    cand = _evaluar(_directas(P_u, M_u), self_weight_dead_load_factor=f)
    sup = cand.top_reinforcement
    assert sup is not None and sup.x.required
    esperado = _momento_superior_a_mano(P_u, M_u, f)
    assert esperado > 0.0
    assert sup.x.Mu_kNm == pytest.approx(esperado, rel=1e-6)
    assert sup.x.governing_face == "-x"
    # Y: el campo no varía con y, de modo que M⁻ = (Wu − Pt)·c²/(2L) = −Pu·c²/(2L) < 0.
    c_y = L / 2 - 0.2
    assert sup.y.Mu_kNm == pytest.approx(-P_u * c_y * c_y / (2 * L), rel=1e-9)
    assert not sup.y.required
    # Diseño: As ≥ mínimo y barras elegidas con su desarrollo verificado.
    assert sup.x.flexure.As_design_m2 >= sup.x.flexure.As_min_m2
    assert sup.x.rebar is not None
    assert sup.x.status in (CheckStatus.PASS, CheckStatus.FAIL)


def test_modo_directo_sin_factor_queda_no_verificado_sin_tbd():
    cand = _evaluar(_directas(600.0, 600.0))
    e = cand.trace.by_id("top_reinforcement_x")
    assert e.status is CheckStatus.NOT_VERIFIED
    assert e.open_tbd is None
    assert cand.top_reinforcement.missing_factor_combos == ["U1"]


def test_recubrimiento_superior_por_defecto_y_declarado():
    cand = _evaluar(_directas(600.0, 600.0), self_weight_dead_load_factor=1.25)
    sup = cand.top_reinforcement.x
    esperado = 50.0 if sup.rebar.diameter_mm >= 19.0 else 40.0
    assert sup.cover_mm == esperado
    cand2 = _evaluar(
        _directas(600.0, 600.0), self_weight_dead_load_factor=1.25,
        top_cover=TopCoverDeclaration(explicit_mm=60.0),
    )
    assert cand2.top_reinforcement.x.cover_mm == 60.0


def test_modo_por_casos_toma_el_factor_de_cm_de_cada_combinacion():
    casos = [
        LoadCase(name="CM", kind=LoadCaseKind.CM, P_kN=480.0),
        LoadCase(name="SX", kind=LoadCaseKind.CS, level=ActionLevel.RESISTENCIA, P_kN=0.0, Mx_kNm=600.0),
    ]
    defs = [
        CombinationDefinition(name="S1", type=SERV, factors={"CM": 1.0}),
        CombinationDefinition(name="U5", type=FACT, factors={"CM": 1.25, "SX": 1.0}),
    ]
    cargas = derive_load_case_set(casos, defs)
    cand = _evaluar(cargas)
    sup = cand.top_reinforcement
    # Mismo caso que la reconstrucción: Pu = 600, Mu = 600, f = 1,25 de la composición.
    assert sup.x.Mu_kNm == pytest.approx(_momento_superior_a_mano(600.0, 600.0, 1.25), rel=1e-6)
    assert sup.missing_factor_combos == []


def test_levantamiento_sismico_queda_verificado_sin_tbd():
    cand = _evaluar(_directas(600.0, 600.0, sismo=True), self_weight_dead_load_factor=1.25)
    e = cand.trace.by_id("uplift_top_steel")
    assert e.open_tbd is None
    assert e.status is not CheckStatus.NOT_VERIFIED
    sup = cand.top_reinforcement
    # §21.12.2.4: con levantamiento sísmico, mínimo también en la dirección sin momento negativo.
    assert sup.y.required and sup.y.flexure.As_design_m2 == pytest.approx(sup.y.flexure.As_min_m2)
    assert e.status is sup.status
