"""Fase 13, paso 5: conectada de doble lindero (L1 A confirmada el 2026-11-08).

La referencia se escribe a mano aquí, sin llamar al código que se prueba: una recta de presión
sobre las dos huellas como una sola sección (`docs/fase13_paso5_doble_lindero.md` §2 bis).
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

COL = Column(shape="rectangular", bx_m=0.31, by_m=0.31)
GAMMA = 20.0
SUELO = SoilProfile(
    qadm_kPa=245.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=GAMMA, Df_m=1.70, source_notes="prueba"
)
S = 6.90
B, ELL, H = 1.20, 3.65, 0.60


def _cargas(P, M=0.0):
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P, Mx_kNm=M)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=P, Mx_kNm=M)],
    )


def _viga():
    return ConnectingBeamSpec(
        b_m=0.35, h_m=0.80, d_m=0.70, support_mode=BeamSupportMode.SIN_APOYO,
        self_weight_mode=BeamSelfWeightMode.DESPRECIADO,
    )


def _layout(P1=279.0, P2=180.0, borde_int="X_MAX", modelo=AnalysisModel.CUERPO_RIGIDO, holgura_int=0.0, M1=0.0, M2=0.0):
    return ConnectedFootingLayout(
        analysis_model=modelo,
        exterior=ConnectedElement(label="A", column=COL, loads=_cargas(P1, M1), anchor=EdgeAnchor(edge="X_MIN")),
        interior=ConnectedElement(
            label="E", column=COL, loads=_cargas(P2, M2),
            anchor=None if borde_int is None else EdgeAnchor(edge=borde_int, face_clearance_m=holgura_int),
        ),
        beam=_viga(),
        couple_transfer_mode=CoupleTransferMode.EQUILIBRIO_EN_CIMENTACION,
        axis_distance_m=S, longitudinal_axis="X",
    )


def _reparto(layout, B1=B, B2=B):
    fp = layout.footprints(B1, ELL, H, B2, ELL, H)
    return fp, distribute_couple(
        layout, fp, layout.exterior.loads.service[0], layout.interior.loads.service[0], SUELO,
        concrete_unit_weight_kNm3=GAMMA,
    )


def _recta_a_mano(P1, P2, a1, x2, B1, B2, St, M=0.0):
    """Reconstrucción independiente: dos huellas como una sección, cargas y pesos en su sitio."""
    A1, A2 = B1 * ELL, B2 * ELL
    x1c, x2c = B1 / 2.0, St - B2 / 2.0
    W1, W2 = A1 * 1.70 * GAMMA, A2 * 1.70 * GAMMA
    xc = (A1 * x1c + A2 * x2c) / (A1 + A2)
    I = ELL * (B1**3 + B2**3) / 12.0 + A1 * (x1c - xc) ** 2 + A2 * (x2c - xc) ** 2
    Pt = P1 + P2 + W1 + W2
    Mc = P1 * a1 + P2 * x2 + W1 * x1c + W2 * x2c + M - Pt * xc
    p = lambda s: Pt / (A1 + A2) + Mc / I * (s - xc)
    R1 = ELL * B1 * (p(0.0) + p(B1)) / 2.0
    R2 = ELL * B2 * (p(St - B2) + p(St)) / 2.0
    return R1, R2, W1, W2, min(p(0.0), p(St)), max(p(0.0), p(St))


def test_la_huella_anclada_termina_en_su_lindero():
    fp = _layout().footprints(B, ELL, H, B, ELL, H)
    a = 0.155
    assert fp.interior.end_m == pytest.approx(a + S + a, abs=1e-12)
    assert fp.interior.start_m == pytest.approx(a + S + a - B, abs=1e-12)


def test_la_holgura_del_segundo_lindero_mueve_la_huella():
    fp = _layout(holgura_int=0.05).footprints(B, ELL, H, B, ELL, H)
    assert fp.interior.end_m == pytest.approx(0.155 + S + 0.05 + 0.155, abs=1e-12)


def test_la_interior_sin_ancla_sigue_centrada():
    fp = _layout(borde_int=None).footprints(B, ELL, H, B, ELL, H)
    assert fp.interior.centroid_m == pytest.approx(0.155 + S, abs=1e-12)


@pytest.mark.parametrize("P1,P2,B1,B2", [(279.0, 180.0, B, B), (279.0, 90.0, B, B), (279.0, 279.0, B, 0.60)])
def test_el_reparto_coincide_con_la_recta_escrita_a_mano(P1, P2, B1, B2):
    lay = _layout(P1, P2)
    _, d = _reparto(lay, B1, B2)
    St = 0.155 + S + 0.155
    R1, R2, W1, W2, q_min, q_max = _recta_a_mano(P1, P2, 0.155, 0.155 + S, B1, B2, St)
    assert d.R_ext_kN == pytest.approx(R1, rel=1e-10)
    assert d.P_ext_corrected_kN == pytest.approx(R1 - W1, rel=1e-10)
    assert d.P_int_corrected_kN == pytest.approx(R2 - W2, rel=1e-10)
    assert d.sigma_min_kPa == pytest.approx(q_min, rel=1e-10)
    assert d.sigma_max_kPa == pytest.approx(q_max, rel=1e-10)


def test_el_momento_de_columna_entra_en_la_recta():
    M = 100.0
    _, d = _reparto(_layout(279.0, 279.0, M1=M))
    St = 0.155 + S + 0.155
    R1, _, _, _, _, _ = _recta_a_mano(279.0, 279.0, 0.155, 0.155 + S, B, B, St, M=M)
    assert d.R_ext_kN == pytest.approx(R1, rel=1e-10)


def test_con_todo_simetrico_la_viga_no_reparte_y_la_presion_es_uniforme():
    _, d = _reparto(_layout(279.0, 279.0))
    assert d.delta_P_kN == pytest.approx(0.0, abs=1e-9)
    assert d.sigma_max_kPa == pytest.approx(d.sigma_min_kPa, abs=1e-9)


def test_la_carga_se_conserva():
    _, d = _reparto(_layout())
    assert d.P_ext_corrected_kN + d.P_int_corrected_kN == pytest.approx(279.0 + 180.0, rel=1e-12)


def test_la_segunda_zapata_recibe_su_excentricidad_con_el_signo_del_campo():
    """La columna va descentrada en la segunda zapata: la excentricidad que recibe tiene que ser
    la de la recta, referida a su centro, con el signo de la planta."""
    lay = _layout(279.0, 90.0)
    fp, d = _reparto(lay)
    A = 2.0 * B * ELL
    St = 0.155 + S + 0.155
    x1c, x2c = B / 2.0, St - B / 2.0
    xc = St / 2.0
    I = 2.0 * (ELL * B**3 / 12.0 + B * ELL * (St / 2.0 - B / 2.0) ** 2)
    W = B * ELL * 1.70 * GAMMA
    Pt = 279.0 + 90.0 + 2.0 * W
    Mc = 279.0 * 0.155 + 90.0 * (0.155 + S) + W * (x1c + x2c) - Pt * xc
    p = lambda s: Pt / A + Mc / I * (s - xc)
    pi, pf = p(St - B), p(St)
    e_a_mano = B * (pf - pi) / (6.0 * (pi + pf))
    off = lay.interior.placement_for(B, ELL).offset_x_m
    assert off > 0.0, "La columna queda hacia el lindero X_MAX"
    ex = (d.M_int_corrected_kNm + d.P_int_corrected_kN * off) / (d.P_int_corrected_kN + d.W_int_kN)
    assert ex == pytest.approx(e_a_mano, rel=1e-9)
    assert fp.interior.centroid_m == pytest.approx(x2c, abs=1e-12)


def test_una_columna_que_no_cabe_se_rechaza_en_el_solver():
    from engine.codes.peru.e060_concrete import E060ConcreteCode
    from engine.domain.materials import MaterialConcrete, MaterialSteel
    from engine.domain.search_parameters import DepthSearchParameters
    from engine.foundation.connected_solver import ConnectedFootingGeometry, solve_connected_footing
    from engine.soil.contact_pressure import KernCheckModel

    geometria = ConnectedFootingGeometry(
        exterior_B_m=B, exterior_L_m=ELL, exterior_h_m=H, interior_B_m=0.20, interior_L_m=ELL, interior_h_m=H,
    )
    with pytest.raises(ValueError, match="no cabe"):
        solve_connected_footing(
            _layout(), geometria, soil=SUELO, concrete=MaterialConcrete(fc_MPa=21.0), steel=MaterialSteel(fy_MPa=420.0),
            code=E060ConcreteCode(), contact_model=KernCheckModel(), depth_params=DepthSearchParameters(h_min_m=0.6, h_max_m=0.6, h_step_m=0.1),
        )


def test_la_api_recorre_el_doble_lindero_y_rechaza_el_articulado():
    from fastapi.testclient import TestClient

    from api.server import app

    casos = [
        {"name": "S1", "type": "SERVICIO", "P_kN": 279.0, "Mx_kNm": 0.0},
        {"name": "U1", "type": "FACTORIZADA", "P_kN": 390.0, "Mx_kNm": 0.0},
    ]
    def col(label, P):
        c = [dict(k) for k in casos]
        c[0]["P_kN"], c[1]["P_kN"] = P, 1.4 * P
        return {
            "label": label, "shape": "rectangular", "bx_m": 0.31, "by_m": 0.31,
            "combinations": c, "hook_type_x": "90", "hook_type_y": "ninguno",
        }
    peticion = {
        "analysis_model": "CUERPO_RIGIDO", "couple_transfer_mode": "EQUILIBRIO_EN_CIMENTACION",
        "exterior": col("A", 279.0), "interior": col("E", 180.0),
        "anchor": {"edge": "X_MIN"}, "interior_anchor": {"edge": "X_MAX"},
        "beam": {"b_m": 0.35, "h_m": 0.80, "d_m": 0.70, "support_mode": "SIN_APOYO",
                 "self_weight_mode": "DESPRECIADO"},
        "axis_distance_m": S, "longitudinal_axis": "X",
        "materials": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "soil": {"qadm_kPa": 245.0, "gamma_kNm3": 18.0, "Df_m": 1.70},
        "search": {"ext_long_min_m": 1.2, "ext_long_max_m": 1.2, "ext_transv_min_m": 3.0, "ext_transv_max_m": 3.0,
                   "int_long_min_m": 1.2, "int_long_max_m": 1.2, "int_transv_min_m": 3.0, "int_transv_max_m": 3.0,
                   "h_min_m": 0.6, "h_max_m": 0.6},
    }
    cliente = TestClient(app)
    r = cliente.post("/api/design-connected", json=peticion)
    assert r.status_code == 200, r.text
    assert r.json()["evaluated_count"] >= 1
    r = cliente.post("/api/design-connected", json={**peticion, "analysis_model": "ARTICULADO"})
    assert r.status_code == 422
    assert "solo se admite CUERPO_RIGIDO" in r.text


def test_la_estatica_de_la_viga_cierra_contra_el_reparto():
    """Con la otra zapata anclada su centroide cae antes del corte, y su peso no es del cuerpo."""
    from engine.analysis.connecting_beam_statics import solve_connecting_beam

    lay = _layout()
    fp = lay.footprints(B, ELL, H, B, ELL, H)
    d = distribute_couple(
        lay, fp, lay.exterior.loads.factored[0], lay.interior.loads.factored[0], SUELO,
        concrete_unit_weight_kNm3=GAMMA,
    )
    v = solve_connecting_beam(lay, d, fp)
    assert v.M_at_cut_kNm == pytest.approx(v.M_cut_declared_kNm, rel=1e-9)


def test_el_momento_de_la_viga_en_la_cara_de_la_zapata_es_el_de_la_recta():
    """Cuerpo libre a mano, a la izquierda del borde interior de la zapata, con todo simétrico:
    R = P + W centrada, de modo que M = P·(B/2 − a)."""
    from engine.analysis.connecting_beam_statics import solve_connecting_beam

    lay = _layout(279.0, 279.0)
    fp = lay.footprints(B, ELL, H, B, ELL, H)
    d = distribute_couple(
        lay, fp, lay.exterior.loads.factored[0], lay.interior.loads.factored[0], SUELO,
        concrete_unit_weight_kNm3=GAMMA,
    )
    v = solve_connecting_beam(lay, d, fp)
    assert v.M_max_negative_kNm == pytest.approx(279.0 * (B / 2.0 - 0.155), rel=1e-9)


def test_el_articulado_se_rechaza():
    with pytest.raises(ValueError, match="solo se admite CUERPO_RIGIDO"):
        _layout(modelo=AnalysisModel.ARTICULADO)


def test_model_copy_no_salta_el_rechazo():
    lay = _layout().model_copy(update={"analysis_model": AnalysisModel.ARTICULADO})
    with pytest.raises(ValueError, match="solo se admite CUERPO_RIGIDO"):
        distribute_couple(
            lay, lay.footprints(B, ELL, H, B, ELL, H), lay.exterior.loads.service[0],
            lay.interior.loads.service[0], SUELO,
        )


def test_el_mismo_lindero_se_rechaza():
    with pytest.raises(ValueError, match="lindero opuesto"):
        _layout(borde_int="X_MIN")


def test_un_borde_en_otro_eje_se_rechaza():
    with pytest.raises(ValueError, match="sobre el eje de la viga"):
        _layout(borde_int="Y_MAX")
