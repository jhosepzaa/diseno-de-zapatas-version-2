"""TBD-C18 (2026-11-18): planos entre los elementos interiores de una zapata (E.060 §15.4.1) y su punzonamiento.

Valores esperados escritos a mano, sin llamar al código que se prueba: dos muros iguales de carga P en x = ±a sobre una
zapata B × L con contacto total. Presión neta uniforme q = 2P/(B·L) y, en el plano central,
    M(0) = q·L·(B/2)²/2 − P·a = P·(B/4 − a)      (negativo si a > B/4: tracción ARRIBA)
Con la carga total (P12-14 A) el peso se cancela: el mismo momento.
"""
from __future__ import annotations

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.foundation.inner_planes import InnerCombo, InnerElement, InnerForce, check_inner_planes, gaps
from engine.results.status import CheckStatus

CODE = E060ConcreteCode()
B, L, H, D = 4.0, 3.0, 0.70, 0.60
P, A = 400.0, 1.5
MUROS = [InnerElement("M1", -A, 0.0, 0.25, 2.5, "PLACA"), InnerElement("M2", A, 0.0, 0.25, 2.5, "PLACA")]
FUERZAS = (InnerForce(-A, 0.0, P), InnerForce(A, 0.0, P))


def _correr(combos, **kw):
    datos = dict(label="Z", B_m=B, L_m=L, h_m=H, d_m=D, xc_m=0.0, yc_m=0.0, elements=MUROS, combos=combos,
                 W_total_kN=150.0, fc_MPa=21.0, fy_MPa=420.0, bar_type="corrugada", code=CODE,
                 As_bottom_x_m2=20e-4, As_bottom_y_m2=20e-4, bottom_db_mm=15.9)
    datos.update(kw)
    entradas, motivos = check_inner_planes(**datos)
    return {e.id: e for e in entradas}, motivos


def test_brechas_entre_las_secciones_criticas():
    # En X: de la cara interior de M1 (−1,375) a la de M2 (+1,375). En Y los muros se solapan: no hay brecha.
    assert gaps(MUROS, 0.0, 0.0, "X") == [pytest.approx((-1.375, 1.375))]
    assert gaps(MUROS, 0.0, 0.0, "Y") == []
    # Muro de albañilería: la sección crítica está en el punto medio entre eje y cara (§15.4.2), t/4 hacia adentro.
    alb = [InnerElement("M1", -A, 0.0, 0.24, 2.5, "MURO_ALBANILERIA"), InnerElement("M2", A, 0.0, 0.24, 2.5, "MURO_ALBANILERIA")]
    assert gaps(alb, 0.0, 0.0, "X") == [pytest.approx((-1.5 + 0.06, 1.5 - 0.06))]


def test_momento_negativo_en_el_centro_igual_al_calculado_a_mano():
    por, motivos = _correr([InnerCombo("U1", FUERZAS, 1.25)])
    # M(0) = 400·(4/4 − 1,5) = −200 kN·m: tracción arriba, Mu− = 200. Es el máximo del tramo (en las caras es menor).
    assert por["inner_flexure_top_x"].result_value == pytest.approx(200.0, rel=1e-9)
    # La cara inferior no tracciona dentro de la brecha: junto a la cara, 200·0,625²/2 = 39,1 < 400·0,125 = 50 kN·m.
    assert por["inner_flexure_bottom_x"].result_value == pytest.approx(0.0, abs=1e-9)
    assert por["inner_flexure_top_x"].status is CheckStatus.PASS
    assert "inner_flexure_top_y" not in por                     # sin brecha en Y
    assert not motivos


def test_cortante_a_d_de_la_cara_interior():
    por, _ = _correr([InnerCombo("U1", FUERZAS, 1.25)])
    # Plano a d de la cara de M1: xp = −1,375 + 0,60 = −0,775. Con q·L = 2P/B = 200 kN/m:
    # V = 200·(−0,775 + 2) − 400 = −155 kN.
    assert por["inner_shear_x"].result_value == pytest.approx(155.0, rel=1e-9)


def test_sin_factor_de_cm_la_cara_superior_no_se_verifica():
    por, _ = _correr([InnerCombo("U1", FUERZAS, None)])
    assert por["inner_flexure_top_x"].status is CheckStatus.NOT_VERIFIED
    assert por["inner_flexure_top_x"].open_tbd is None          # dato faltante, no hueco del motor


def test_si_las_fuerzas_no_cierran_con_la_carga_corregida_no_se_verifica():
    por, motivos = _correr([InnerCombo("U1", FUERZAS, 1.25, corrected=(700.0, 0.0, 0.0), ref=(0.0, 0.0))])
    assert set(por) == {"inner_planes"} and por["inner_planes"].status is CheckStatus.NOT_VERIFIED
    assert not motivos


def test_acero_inferior_insuficiente_descarta():
    # Elementos cerca del centro (x = ±0,5, caras a ±0,4): tracción ABAJO entre ellos. Con q·L = 200 kN/m,
    # M(xp) = 200·(xp + 2)²/2 − 400·(xp + 0,5), convexa: el máximo de la brecha está en sus bordes,
    # M(±0,4) = 200·2,4²/2 − 400·0,9 = 216 kN·m (en el centro, 200).
    fuerzas = (InnerForce(-0.5, 0.0, P), InnerForce(0.5, 0.0, P))
    elementos = [InnerElement("E1", -0.5, 0.0, 0.2, 2.5), InnerElement("E2", 0.5, 0.0, 0.2, 2.5)]
    por, motivos = _correr([InnerCombo("U1", fuerzas, 1.25)], elements=elementos, As_bottom_x_m2=1e-4)
    assert por["inner_flexure_bottom_x"].result_value == pytest.approx(216.0, rel=1e-9)
    assert por["inner_flexure_bottom_x"].status is CheckStatus.FAIL
    assert "Acero inferior insuficiente entre los elementos interiores." in motivos


def test_punzonamiento_de_cada_elemento_con_su_propia_carga():
    por, _ = _correr([InnerCombo("U1", FUERZAS, 1.25)])
    e = por["inner_punching"]
    assert e.status in (CheckStatus.PASS, CheckStatus.INFO)
    assert 0.0 < e.result_value < 1.0
    assert e.hypotheses


def test_el_momento_de_e050_equivale_a_correr_la_carga():
    """E.050 art. 28.1: P con Mx = P·δ equivale a P corrida δ hacia +x. Con las dos versiones, el mismo Mu− y el mismo
    cierre; si el signo del momento estuviera invertido, la primera daría otro valor."""
    delta = 0.10
    con_momento = (InnerForce(-A, 0.0, P, Mx_kNm=P * delta), InnerForce(A, 0.0, P, Mx_kNm=-P * delta))
    corridas = (InnerForce(-A + delta, 0.0, P), InnerForce(A - delta, 0.0, P))
    a, _ = _correr([InnerCombo("U1", con_momento, 1.25)])
    b, _ = _correr([InnerCombo("U1", corridas, 1.25)])
    assert a["inner_flexure_top_x"].result_value == pytest.approx(b["inner_flexure_top_x"].result_value, rel=1e-12)
    # A mano: M(0) = P·(B/4 − (a − δ)) = 400·(1 − 1,4) = −160 kN·m.
    assert a["inner_flexure_top_x"].result_value == pytest.approx(160.0, rel=1e-9)
