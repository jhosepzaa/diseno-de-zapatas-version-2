"""Cuerpo rígido de un eje con N huellas (V3-f A, 2026-11-10).

Tres clases de evidencia:
- reconstrucción a mano de la recta, sin llamar al código que se prueba;
- con dos huellas, el mismo resultado que la conectada `CUERPO_RIGIDO` (`distribute_couple`), que está
  congelada y tiene sus signos corregidos y probados (`test_signos_conectada.py`);
- invariantes físicos: el diagrama cierra en cero al final del eje y la carga se conserva.
"""
import pytest

from engine.analysis.connected_statics import distribute_couple
from engine.analysis.rigid_axis import AxisFootprint, AxisLoad, solve_rigid_axis
from tests.test_signos_conectada import B1, B2, DF, GAMMA, H, L1, L2, S, SUELO, _layout


def _dos_huellas(M=0.0):
    a = 0.20
    W1, W2 = L1 * B1 * DF * GAMMA, L2 * B2 * DF * GAMMA
    huellas = [AxisFootprint("Z1", 0.0, L1, B1), AxisFootprint("Z2", a + S - L2 / 2, a + S + L2 / 2, B2)]
    cargas = [AxisLoad("Z1", a, 300.0, M), AxisLoad("Z2", a + S, 900.0)]
    return solve_rigid_axis(huellas, cargas, {"Z1": W1, "Z2": W2}), a, W1, W2


def test_la_recta_es_la_escrita_a_mano():
    sol, a, W1, W2 = _dos_huellas(M=50.0)
    x1, x2 = L1 / 2.0, a + S
    A1, A2 = L1 * B1, L2 * B2
    xc = (A1 * x1 + A2 * x2) / (A1 + A2)
    I = B1 * L1**3 / 12.0 + B2 * L2**3 / 12.0 + A1 * (x1 - xc) ** 2 + A2 * (x2 - xc) ** 2
    Pt = 300.0 + 900.0 + W1 + W2
    Mc = 300.0 * a + 50.0 + 900.0 * x2 + W1 * x1 + W2 * x2 - Pt * xc
    for s in (0.0, 0.8, L1, x2 - L2 / 2, x2 + L2 / 2):
        assert sol.pressure_kPa(s) == pytest.approx(Pt / (A1 + A2) + Mc / I * (s - xc), rel=1e-12)


@pytest.mark.parametrize("M", [0.0, 50.0, -80.0])
def test_con_dos_huellas_coincide_con_la_conectada_rigida(M):
    """X_MIN: la s de la conectada crece con +X, como la de la planta, y los momentos son los de E.050."""
    lay = _layout("X_MIN", M=M)
    d = distribute_couple(lay, lay.footprints(L1, B1, H, L2, B2, H), lay.exterior.loads.service[0],
                          lay.interior.loads.service[0], SUELO, concrete_unit_weight_kNm3=GAMMA)
    sol, a, _, _ = _dos_huellas(M=M)
    P1, M1 = sol.corrected("Z1", a)
    P2, M2 = sol.corrected("Z2", a + S)
    assert P1 == pytest.approx(d.P_ext_corrected_kN, rel=1e-9)
    assert P2 == pytest.approx(d.P_int_corrected_kN, rel=1e-9)
    assert M1 == pytest.approx(d.M_ext_corrected_kNm, abs=1e-6)
    assert M2 == pytest.approx(d.M_int_corrected_kNm, abs=1e-6)


def _tres_huellas():
    huellas = [
        AxisFootprint("A", -0.5, 0.5, 2.0),
        AxisFootprint("C", 2.0, 4.6, 2.2),
        AxisFootprint("E", 5.6, 6.6, 1.8),
    ]
    cargas = [
        AxisLoad("A", 0.15, 400.0, 30.0), AxisLoad("C", 2.65, 250.0, -20.0), AxisLoad("C", 3.95, 260.0, 10.0),
        AxisLoad("E", 6.45, 380.0, -40.0),
    ]
    return solve_rigid_axis(huellas, cargas, {"A": 60.0, "C": 140.0, "E": 55.0})


def test_con_tres_huellas_la_recta_es_la_escrita_a_mano():
    sol = _tres_huellas()
    tramos = [(-0.5, 0.5, 2.0), (2.0, 4.6, 2.2), (5.6, 6.6, 1.8)]
    A = sum((b - a) * w for a, b, w in tramos)
    xc = sum((b - a) * w * (a + b) / 2 for a, b, w in tramos) / A
    I = sum(w * (b - a) ** 3 / 12 + (b - a) * w * ((a + b) / 2 - xc) ** 2 for a, b, w in tramos)
    Pt = 400 + 250 + 260 + 380 + 60 + 140 + 55
    Mo = 0.15 * 400 + 30 + 2.65 * 250 - 20 + 3.95 * 260 + 10 + 6.45 * 380 - 40 + 60 * 0.0 + 140 * 3.3 + 55 * 6.1
    assert sol.p0 == pytest.approx(Pt / A, rel=1e-12)
    assert sol.p1 == pytest.approx((Mo - Pt * xc) / I, rel=1e-12)


def test_el_diagrama_cierra_y_la_carga_se_conserva():
    sol = _tres_huellas()
    escala = sol.P_total_kN * (sol.s_end_m - sol.s_start_m)
    assert abs(sol.V(sol.s_end_m + 1e-9)) < 1e-9 * sol.P_total_kN
    assert abs(sol.M(sol.s_end_m + 1e-9)) < 1e-9 * escala
    # Lo que cada huella recibe suma lo que bajan las columnas, en fuerza y en momento.
    refs = {"A": 0.15, "C": 2.65, "E": 6.45}
    corr = {k: sol.corrected(k, s) for k, s in refs.items()}
    assert sum(P for P, _ in corr.values()) == pytest.approx(400 + 250 + 260 + 380, rel=1e-12)
    M_corr = sum(P * refs[k] + M for k, (P, M) in corr.items())
    M_cargas = sum(c.s_m * c.P_kN + c.M_kNm for c in sol.loads)
    assert M_corr == pytest.approx(M_cargas, rel=1e-12)


def test_el_diagrama_es_la_suma_de_fuerzas_a_la_izquierda():
    """En el vano libre entre A y la combinada solo hay lo que viene de A: V y M a mano."""
    sol = _tres_huellas()
    R, primer = sol.reaction("A")
    s = 1.2
    assert sol.V(s) == pytest.approx(R - 60.0 - 400.0, rel=1e-12)
    # M = R·(s − s_R) − W·(s − c) − P·(s − 0,15) + M_col, con R·s_R = ∫ s·p dA.
    assert sol.M(s) == pytest.approx(R * s - primer - 60.0 * (s - 0.0) - 400.0 * (s - 0.15) + 30.0, rel=1e-12)


def test_huellas_solapadas_o_cargas_huerfanas_se_rechazan():
    with pytest.raises(ValueError, match="se solapan"):
        solve_rigid_axis([AxisFootprint("A", 0, 2, 1), AxisFootprint("B", 1.5, 3, 1)], [])
    with pytest.raises(ValueError, match="no existe"):
        solve_rigid_axis([AxisFootprint("A", 0, 1, 1), AxisFootprint("B", 2, 3, 1)], [AxisLoad("Z", 0.5, 10.0)])
