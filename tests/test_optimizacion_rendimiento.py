"""Optimizaciones de rendimiento del 2026-11-23: deben dar exactamente lo mismo que el código que sustituyen."""
import math

import pytest

from engine.domain.loads import ComponentAction, component_with


def test_component_with_es_igual_a_model_copy():
    g = ComponentAction(case_name="SX", kind="CS", level="RESISTENCIA", factor=1.0, P_kN=1.5, Mx_kNm=-2.0,
                        My_kNm=3.25, Hx_kN=4.0, Hy_kN=5.0, origin="C1")
    for cambios in ({"P_kN": 9.0}, {"P_kN": 1.0, "Mx_kNm": 2.0, "My_kNm": 3.0, "Hx_kN": 0.0, "Hy_kN": 0.0},
                    {"origin": None, "Hx_kN": 0.0}):
        a, b = g.model_copy(update=cambios), component_with(g, **cambios)
        assert a == b and a.model_dump() == b.model_dump() and a.model_fields_set == b.model_fields_set
        assert b.model_dump_json() == a.model_dump_json()
    b.P_kN = 7.0                      # el objeto nuevo es independiente del original
    assert g.P_kN == 1.5


def test_momento_nominal_con_corte_temprano_y_cache_es_el_de_la_biseccion_completa():
    """La bisección de 200 pasos sin cortar, escrita aquí, da el mismo c y el mismo Mn bit a bit."""
    from engine.beam.axial_flexure import EPS_CU, SectionGeometry, nominal_at_neutral_axis
    from engine.beam.beam_detailing import face_bars, nominal_moment
    for desig, n, b, h in (('5/8"', 3, 0.30, 0.60), ('1"', 4, 0.40, 0.80), ('3/4"', 5, 0.30, 0.50)):
        fb = face_bars(desig, n, b, 0.05, 0.0095)
        sec = SectionGeometry(b_m=b, h_m=h, d_m=h - fb.centroid_m, d_prime_m=fb.first_layer_m,
                              As_bottom_m2=fb.As_m2, As_top_m2=0.0)
        lo, hi = 1e-6, h
        for _ in range(200):
            c = 0.5 * (lo + hi)
            P, _, _ = nominal_at_neutral_axis(sec, 21.0, 420.0, c)
            if P > 0:
                hi = c
            else:
                lo = c
        c = 0.5 * (lo + hi)
        _, M, _ = nominal_at_neutral_axis(sec, 21.0, 420.0, c)
        Mn, eps, c2 = nominal_moment(b, h, 21.0, 420.0, fb, None)
        assert (Mn, c2) == (abs(M), c)
        assert eps == EPS_CU * ((h - fb.first_layer_m) - c) / c


def test_solucion_en_banda_de_winkler_es_la_de_la_matriz_completa():
    """La eliminación con la matriz completa (la de antes), escrita aquí, da los mismos desplazamientos."""
    from engine.analysis.winkler_beam import _resolver_banda
    import random
    random.seed(3)
    n, w = 24, 3
    densa = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(max(0, i - w), min(n, i + w + 1)):
            densa[i][j] = densa[j][i] = densa[i][j] or random.uniform(-1, 1)
        densa[i][i] = 10.0 + random.random()
    f = [random.uniform(-5, 5) for _ in range(n)]
    A, b = [r[:] for r in densa], f[:]
    for k in range(n):
        for i in range(k + 1, min(n, k + w + 1)):
            if A[i][k] == 0.0:
                continue
            fac = A[i][k] / A[k][k]
            for j in range(k, min(n, k + w + 1)):
                A[i][j] -= fac * A[k][j]
            b[i] -= fac * b[k]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (b[i] - sum(A[i][j] * x[j] for j in range(i + 1, min(n, i + w + 1)))) / A[i][i]
    banda = [[densa[i][j] if 0 <= j < n else 0.0 for j in range(i - w, i + w + 1)] for i in range(n)]
    assert _resolver_banda(banda, f, w) == x
