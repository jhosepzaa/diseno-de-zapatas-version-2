"""Dos defectos de signo de la conectada, corregidos el 2026-11-08 con aprobación del proyectista.

`docs/fase13_defectos_signo_conectada.md`. La referencia no llama al código que se prueba: el signo
de la excentricidad se contrasta con la recta de presión escrita a mano, y el del momento, con una
prueba de espejo, que es una propiedad física y no depende de ninguna fórmula.
"""
import pytest

from engine.analysis.connected_statics import distribute_couple
from engine.domain.column import Column
from engine.domain.connected_layout import (
    AnalysisModel,
    BeamSelfWeightMode,
    BeamSupportMode,
    ConnectedElement,
    ConnectedFootingLayout,
    ConnectingBeamSpec,
    CoupleTransferMode,
    EdgeAnchor,
)
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.soil import PressureBasis, SoilProfile

COL = Column(shape="rectangular", bx_m=0.40, by_m=0.40)
GAMMA = 20.0
DF = 1.70
SUELO = SoilProfile(qadm_kPa=245.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=GAMMA, Df_m=DF, source_notes="prueba")
S = 5.0
L1, B1, L2, B2, H = 1.60, 2.00, 2.20, 2.20, 0.60


def _cargas(P, M=0.0, eje="X"):
    campo = {"Mx_kNm": M} if eje == "X" else {"My_kNm": M}
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P, **campo)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=P, **campo)],
    )


def _layout(borde, M=0.0, modelo=AnalysisModel.CUERPO_RIGIDO, eje="X", modo=CoupleTransferMode.EQUILIBRIO_EN_CIMENTACION):
    return ConnectedFootingLayout(
        analysis_model=modelo,
        exterior=ConnectedElement(label="Z1", column=COL, loads=_cargas(300.0, M, eje), anchor=EdgeAnchor(edge=borde)),
        interior=ConnectedElement(label="Z2", column=COL, loads=_cargas(900.0, 0.0, eje)),
        beam=ConnectingBeamSpec(
            b_m=0.35, h_m=0.80, d_m=0.70, support_mode=BeamSupportMode.SIN_APOYO,
            self_weight_mode=BeamSelfWeightMode.DESPRECIADO,
        ),
        couple_transfer_mode=modo, axis_distance_m=S, longitudinal_axis=eje,
    )


def _reparto(layout):
    fp = layout.footprints(L1, B1, H, L2, B2, H)
    return distribute_couple(
        layout, fp, layout.exterior.loads.service[0], layout.interior.loads.service[0], SUELO,
        concrete_unit_weight_kNm3=GAMMA,
    )


def _excentricidades_a_mano():
    """Excentricidad hacia +s de la resultante bajo cada zapata, por la recta de presión."""
    a = 0.20
    x1, x2 = L1 / 2.0, a + S
    A1, A2 = L1 * B1, L2 * B2
    W1, W2 = A1 * DF * GAMMA, A2 * DF * GAMMA
    xc = (A1 * x1 + A2 * x2) / (A1 + A2)
    I = B1 * L1**3 / 12.0 + B2 * L2**3 / 12.0 + A1 * (x1 - xc) ** 2 + A2 * (x2 - xc) ** 2
    Pt = 300.0 + 900.0 + W1 + W2
    Mc = 300.0 * a + 900.0 * x2 + W1 * x1 + W2 * x2 - Pt * xc
    p = lambda s: Pt / (A1 + A2) + Mc / I * (s - xc)
    # Excentricidad de un trapecio: L·(p_f − p_i) / (6·(p_i + p_f)).
    e1 = L1 * (p(L1) - p(0.0)) / (6.0 * (p(0.0) + p(L1)))
    e2 = L2 * (p(x2 + L2 / 2) - p(x2 - L2 / 2)) / (6.0 * (p(x2 - L2 / 2) + p(x2 + L2 / 2)))
    assert e1 > 0.0 and e2 > 0.0, "El caso existe para que la presión crezca hacia el interior"
    return e1, e2


@pytest.mark.parametrize("borde,hacia_planta", [("X_MIN", +1.0), ("X_MAX", -1.0)])
def test_cada_zapata_recibe_la_excentricidad_con_el_signo_del_campo(borde, hacia_planta):
    """El defecto 1: la presión mayor quedaba del lado contrario de la columna."""
    lay = _layout(borde)
    d = _reparto(lay)
    off_e = lay.exterior.placement_for(L1, B1).offset_x_m
    ex_e = (d.M_ext_corrected_kNm + d.P_ext_corrected_kN * off_e) / (d.P_ext_corrected_kN + d.W_ext_kN)
    ex_i = d.M_int_corrected_kNm / (d.P_int_corrected_kN + d.W_int_kN)
    e1, e2 = _excentricidades_a_mano()
    assert ex_e == pytest.approx(hacia_planta * e1, rel=1e-9)
    assert ex_i == pytest.approx(hacia_planta * e2, rel=1e-9)


@pytest.mark.parametrize("modelo", list(AnalysisModel))
@pytest.mark.parametrize("M", [60.0, -60.0])
@pytest.mark.parametrize("par", [("X_MIN", "X_MAX", "X"), ("Y_MIN", "Y_MAX", "Y")])
def test_reflejar_la_planta_no_cambia_el_reparto(modelo, M, par):
    """El defecto 2. Reflejar cambia X_MIN por X_MAX y M por −M; ΔP no puede enterarse."""
    bajo, alto, eje = par
    d1 = _reparto(_layout(bajo, -M, modelo, eje))
    d2 = _reparto(_layout(alto, +M, modelo, eje))
    assert d2.delta_P_kN == pytest.approx(d1.delta_P_kN, rel=1e-12)
    assert d2.R_ext_kN == pytest.approx(d1.R_ext_kN, rel=1e-12)
    assert d2.P_int_corrected_kN == pytest.approx(d1.P_int_corrected_kN, rel=1e-12)


def test_reflejar_tambien_vale_en_par_puro():
    modelo, modo = AnalysisModel.ARTICULADO, CoupleTransferMode.PAR_PURO_EN_ZAPATA
    d1 = _reparto(_layout("X_MIN", -60.0, modelo, "X", modo))
    d2 = _reparto(_layout("X_MAX", +60.0, modelo, "X", modo))
    assert d2.delta_P_kN == pytest.approx(d1.delta_P_kN, rel=1e-12)


@pytest.mark.parametrize("modelo", list(AnalysisModel))
def test_el_momento_del_reflejo_cierra_la_estatica_de_la_viga(modelo):
    """El diagrama de la viga recibe el momento en s: reflejada, la viga trabaja igual."""
    from engine.analysis.connecting_beam_statics import solve_connecting_beam

    def viga(borde, M):
        lay = _layout(borde, M, modelo)
        fp = lay.footprints(L1, B1, H, L2, B2, H)
        d = distribute_couple(lay, fp, lay.exterior.loads.factored[0], lay.interior.loads.factored[0], SUELO,
                              concrete_unit_weight_kNm3=GAMMA)
        return solve_connecting_beam(lay, d, fp)

    b1, b2 = viga("X_MIN", -60.0), viga("X_MAX", +60.0)
    assert b2.M_max_negative_kNm == pytest.approx(b1.M_max_negative_kNm, rel=1e-12)
    assert b2.V_design_kN == pytest.approx(b1.V_design_kN, rel=1e-12)
