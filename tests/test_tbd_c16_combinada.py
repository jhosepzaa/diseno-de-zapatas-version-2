"""TBD-C16 en la combinada (decisión del proyectista, 2026-11-05).

Con despegue del campo de diseño, el diagrama longitudinal usa la marginal del contacto
unilateral y no la presión lineal, que sale negativa:

- acero inferior y cortante: campo de las cargas factorizadas sin peso propio (criterio de la
  aislada);
- acero superior: campo con Pu + f_CM·W y el peso factorizado como carga descendente
  (P12-14 A); sin f_CM en modo directo, NO VERIFICADO sin `open_tbd` (P12-15);
- con levantamiento sísmico, §21.12.2.4: el mínimo arriba en las dos direcciones (P12-19).

Las reconstrucciones se escriben a mano con el bloque triangular de la marginal uniaxial, sin
llamar al código que se prueba.
"""

from __future__ import annotations

import pytest

from engine.analysis.beam_diagram import build_beam_diagram
from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation import combined_solver
from engine.foundation.combined_solver import solve_combined_footing
from engine.foundation.self_weight import compute_self_weight
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import FullContactModel

CODE = E060ConcreteCode()
COL = Column(shape="cuadrada", bx_m=0.50, by_m=0.50)
TAPA = TopCoverDeclaration(case="contacto_suelo_barras_pequenas")
B, L, H, DF, GAMMA = 8.0, 3.6, 0.80, 1.50, 18.0
X1, X2 = 1.0, 7.0
SUELO = SoilProfile(
    qadm_kPa=400.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=GAMMA, Df_m=DF,
    source_notes="prueba",
)

# U2: «sismo» que lleva la resultante a e = 2,625 m > B/6 = 1,333 m. A mano:
#   P = 200 + 1400 = 1600 kN;  x_R = (200·1 + 1400·7 + 600)/1600 = 6,625 m;  e = 6,625 − 4 = 2,625 m.
U2 = {"C1": (200.0, 0.0), "C2": (1400.0, 600.0)}


def _col(label: str, x: float, con_u2: bool) -> ColumnOnFooting:
    factorizadas = [LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=1260.0)]
    if con_u2:
        P, M = U2[label]
        factorizadas.append(
            LoadCombination(
                name="U2", type=LoadCombinationType.FACTORIZADA, P_kN=P, Mx_kNm=M,
                includes_seismic_loads=True,
            )
        )
    return ColumnOnFooting(
        label=label,
        placement=ColumnPlacement(column=COL, offset_x_m=x - B / 2.0),
        loads=LoadCaseSet(
            service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=900.0)],
            factored=factorizadas,
        ),
    )


def _layout(con_u2: bool = True) -> CombinedFootingLayout:
    return CombinedFootingLayout(B_m=B, L_m=L, columns=[_col("C1", X1, con_u2), _col("C2", X2, con_u2)])


def _resolver(con_u2: bool = True, factor: float | None = None):
    return solve_combined_footing(
        _layout(con_u2), H, soil=SUELO,
        concrete=MaterialConcrete(fc_MPa=21.0), steel=MaterialSteel(fy_MPa=420.0),
        code=CODE, contact_model=FullContactModel(), top_cover=TAPA,
        self_weight_dead_load_factor=factor,
    )


def _W() -> float:
    return compute_self_weight(B, L, H, DF, MaterialConcrete(fc_MPa=21.0).unit_weight_kNm3, GAMMA).W_total_kN


# --------------------------------------------------------------------- a mano

def _M_a_mano(s: float, P: float, e: float, wd: float) -> float:
    """M(s) con la marginal triangular de la RESULTANTE (P, e > B/6) y wd descendente."""
    a = 3.0 * (B / 2.0 - e)          # longitud comprimida, desde el borde x = B
    q0 = 2.0 * P / a                 # kN/m en x = B
    x0 = B - a
    m = 0.0
    if s > x0:
        t = s - x0
        m += q0 / a * t**3 / 6.0     # ∫ q0·(ξ − x0)/a · (s − ξ) dξ
    m -= wd * s * s / 2.0
    for x, (Pi, Mi) in ((X1, U2["C1"]), (X2, U2["C2"])):
        if x <= s:
            m -= Pi * (s - x) - Mi
    return m


def _extremos_a_mano(P: float, e: float, wd: float) -> tuple[float, float]:
    """(máx M, máx −M) refinando una malla fina con sección áurea alrededor de cada extremo."""
    n = 8000
    xs = [B * k / n for k in range(n + 1)]
    ms = [_M_a_mano(x, P, e, wd) for x in xs]

    def refinar(i: int, signo: float) -> float:
        lo, hi = xs[max(i - 1, 0)], xs[min(i + 1, n)]
        g = (5 ** 0.5 - 1) / 2
        for _ in range(100):
            c, d = hi - g * (hi - lo), lo + g * (hi - lo)
            if signo * _M_a_mano(c, P, e, wd) > signo * _M_a_mano(d, P, e, wd):
                hi = d
            else:
                lo = c
        return signo * _M_a_mano((lo + hi) / 2, P, e, wd)

    i_max = max(range(n + 1), key=lambda i: ms[i])
    i_min = min(range(n + 1), key=lambda i: ms[i])
    return refinar(i_max, 1.0), refinar(i_min, -1.0)


# --------------------------------------------------------------------- pruebas

def test_con_contacto_total_el_diagrama_es_el_lineal_de_siempre():
    r = _resolver(con_u2=False)
    assert r.diagram.partial_contact is None
    lineal = combined_solver._diagram_for(_layout(False), "U1", factored=True)
    assert r.diagram.model_dump() == lineal.model_dump()


def test_despegue_cara_inferior_reconstruida_a_mano():
    P, e = 1600.0, 2.625
    par = combined_solver._diagramas_factorizados(_layout(), "U2", _W(), 1.25)
    assert par.despega and par.inferior.partial_contact is True
    M_pos, M_neg = _extremos_a_mano(P, e, 0.0)
    assert par.inferior.M_max_positive_kNm == pytest.approx(max(M_pos, 0.0), rel=1e-6, abs=1e-6)
    assert par.inferior.M_max_negative_kNm == pytest.approx(M_neg, rel=1e-6)
    # La marginal arranca en cero en el extremo que despega y vale q0 = 2P/a en el otro.
    a = 3.0 * (B / 2.0 - e)
    assert par.inferior.w_start_kNm == pytest.approx(0.0, abs=1e-9)
    assert par.inferior.w_end_kNm == pytest.approx(2.0 * P / a, rel=1e-12)
    # El lineal habría dado presión negativa en x = 0: es lo que se corrige.
    lineal = build_beam_diagram(B, L, par.inferior.loads)
    assert lineal.w_start_kNm < 0.0


def test_despegue_cara_superior_con_peso_reconstruida_a_mano():
    """P12-14 A: campo con Pt = P + f·W y e_t = P·e/Pt; el peso f·W/B baja uniforme."""
    P, e, f, W = 1600.0, 2.625, 1.25, _W()
    Pt = P + f * W
    e_t = P * e / Pt
    assert e_t > B / 6.0  # el campo con peso también despega: la reconstrucción vale
    par = combined_solver._diagramas_factorizados(_layout(), "U2", W, f)
    _, M_neg = _extremos_a_mano(Pt, e_t, f * W / B)
    assert par.superior.M_max_negative_kNm == pytest.approx(M_neg, rel=1e-6)
    assert par.superior.equilibrium_residual_kN == pytest.approx(0.0, abs=1e-8)


def test_modo_directo_sin_factor_la_cara_superior_queda_no_verificada_sin_tbd():
    r = _resolver(factor=None)
    top = r.trace.by_id("flexure_top")
    assert top.status is CheckStatus.NOT_VERIFIED
    assert top.open_tbd is None
    lev = r.trace.by_id("uplift_top_steel")
    assert lev.status is CheckStatus.NOT_VERIFIED
    assert lev.open_tbd is None  # TBD-C16 cerrado: es dato faltante (P12-15)


def test_con_factor_el_levantamiento_queda_verificado_por_el_acero_disenado():
    r = _resolver(factor=1.25)
    lev = r.trace.by_id("uplift_top_steel")
    assert lev.open_tbd is None
    assert lev.status is not CheckStatus.NOT_VERIFIED
    # Su estado es el del acero superior de las dos direcciones, no uno propio.
    assert lev.status is CheckStatus.worst([
        r.trace.by_id("flexure_top").status, r.trace.by_id("top_reinforcement_y").status,
    ])
    # §21.12.2.4: arriba en las dos direcciones.
    assert r.top_face is not None
    assert r.top_reinforcement_transverse is not None and r.top_reinforcement_transverse.required
    assert "U2" in " ".join(r.trace.by_id("flexure_top").hypotheses)
