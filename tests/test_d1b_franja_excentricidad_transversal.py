"""D-1b (ronda del 2026-10-22): la franja transversal de la combinada con su carga en equilibrio.

Defecto que corrige (`docs/decisiones_ronda_2026_10_22.md`): la franja tomaba solo la
combinación de mayor P y repartía su carga uniforme. Ignoraba el momento transversal de la
columna —del lado INSEGURO: +35,5 % de Mu sin detectar en K2 con My— y su desplazamiento
transversal —del lado conservador—. Ahora: envolvente de todas las factorizadas y de los dos
voladizos, con e = (M_transversal + P·desplazamiento)/P.

Las reconstrucciones de abajo se escriben a mano —trapecio de presiones y momento del
voladizo— sin llamar al código que se prueba.
"""

from __future__ import annotations

import pytest

from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.foundation.combined_solver import solve_combined_footing
from engine.results.status import CheckStatus
from tests.freeze.cases import COMBINED_CASES
from tests.freeze.test_freeze_isolated import CODE, CONTACT_MODEL

K2 = next(k for k in COMBINED_CASES if k.name.startswith("K2"))
W = K2.layout.L_m          # dimensión transversal: la longitudinal es X
B_COL = 0.50


def _resolver(layout):
    return solve_combined_footing(
        layout, K2.h_m, soil=K2.soil, concrete=K2.concrete, steel=K2.steel,
        code=CODE, contact_model=CONTACT_MODEL, top_cover=K2.top_cover,
    )


def _franja(r, etiqueta):
    return next(f for f in r.transverse_strips if f.column_label == etiqueta)


def _con_cargas(factorizadas_por_columna: dict[str, list[LoadCombination]], offset_y: float = 0.0):
    cols = []
    for col in K2.layout.columns:
        cargas = col.loads
        if col.label in factorizadas_por_columna:
            cargas = LoadCaseSet(service=col.loads.service, factored=factorizadas_por_columna[col.label])
        cols.append(col.model_copy(update={
            "loads": cargas,
            "placement": col.placement.model_copy(update={"offset_y_m": offset_y}),
        }))
    return K2.layout.model_copy(update={"columns": cols})


def _U(nombre, P, My=0.0):
    return LoadCombination(name=nombre, type=LoadCombinationType.FACTORIZADA, P_kN=P, My_kNm=My)


def _momento_trapecio(P, e, W, c):
    """A mano: campo lineal de contacto total sobre W (|e| ≤ W/6), voladizo c del lado alto.
    q_borde = (P/W)(1 + 6e/W); q(s) decrece linealmente; M = c²/6·(2·q_borde + q_cara)."""
    q_med = P / W
    q_borde = q_med * (1 + 6 * e / W)
    q_bajo = q_med * (1 - 6 * e / W)
    q_cara = q_borde - (q_borde - q_bajo) * c / W
    return c * c / 6 * (2 * q_borde + q_cara)


def test_sin_excentricidad_es_la_formula_de_siempre():
    """K2 tal cual: Mu = P·c²/(2W) con la combinación de mayor P (los casos congelados no
    se mueven; lo comprueba también tests/freeze)."""
    r = _resolver(K2.layout)
    f = _franja(r, "C2")
    c = W / 2 - B_COL / 2
    assert f.cantilever_m == pytest.approx(c)
    assert f.Mu_kNm == pytest.approx(3024.0 * c ** 2 / (2 * W), rel=1e-12)


def test_el_momento_transversal_entra_en_el_momento_de_la_franja():
    """K2 con My(C2) = Pu·W/12 (e = W/12, dentro del núcleo): el trapecio a mano."""
    P = 3024.0
    e = W / 12
    r = _resolver(_con_cargas({"C2": [_U("U1", P, My=P * e)]}))
    f = _franja(r, "C2")
    c = W / 2 - B_COL / 2
    esperado = _momento_trapecio(P, e, W, c)
    assert esperado == pytest.approx(1468.1, abs=0.1)
    assert f.Mu_kNm == pytest.approx(esperado, rel=1e-9)
    assert f.Mu_kNm > 1.35 * P * c ** 2 / (2 * W), "el método anterior lo subestimaba un 35,5 %"


def test_el_desplazamiento_transversal_ya_no_se_trata_como_carga_uniforme():
    """Columnas corridas 0,30 m (sin momento): e = 0,30. Gobierna el voladizo LARGO
    (1,95 m), que queda del lado de MENOR presión."""
    P = 3024.0
    off = 0.30
    r = _resolver(_con_cargas({}, offset_y=off))
    f = _franja(r, "C2")
    c_largo = W / 2 + off - B_COL / 2
    c_corto = W / 2 - off - B_COL / 2
    # Lado bajo del voladizo largo: el mismo trapecio con e cambiada de signo.
    bajo = _momento_trapecio(P, -off, W, c_largo)
    alto = _momento_trapecio(P, off, W, c_corto)
    assert f.cantilever_m == pytest.approx(c_largo)
    assert f.Mu_kNm == pytest.approx(max(bajo, alto), rel=1e-9)
    assert f.Mu_kNm < P * c_largo ** 2 / (2 * W), "el uniforme sobre el voladizo largo sobrestimaba"


def test_gobierna_la_envolvente_no_la_combinacion_de_mayor_p():
    """U1 tiene más P sin momento; U2 menos P con un momento grande. Gobierna U2."""
    c = W / 2 - B_COL / 2
    U1 = _U("U1", 3024.0)
    U2 = _U("U2", 2600.0, My=2600.0 * W / 8)
    r = _resolver(_con_cargas({"C2": [U1, U2], "C1": [_U("U1", 1512.0), _U("U2", 1300.0)]}))
    f = _franja(r, "C2")
    m_u1 = 3024.0 * c ** 2 / (2 * W)
    m_u2 = _momento_trapecio(2600.0, W / 8, W, c)
    assert m_u2 > m_u1
    assert f.Mu_kNm == pytest.approx(m_u2, rel=1e-9)
    entrada = next(t for t in r.trace.entries if t.id == "transverse_strip_C2")
    assert entrada.governing_combo == "U2"


def test_carga_fuera_de_la_franja_queda_no_verificada():
    """|e| ≥ W/2: no hay campo de compresiones que la equilibre. NO VERIFICADO con motivo,
    nunca un momento inventado ni un PASS."""
    P = 3024.0
    r = _resolver(_con_cargas({"C2": [_U("U1", P), _U("U2", P, My=P * W * 0.6)]}))
    f = _franja(r, "C2")
    assert f.status is CheckStatus.NOT_VERIFIED
    entrada = next(t for t in r.trace.entries if t.id == "transverse_strip_C2")
    assert entrada.status is CheckStatus.NOT_VERIFIED
    assert any("U2" in h and "fuera de la franja" in h for h in entrada.hypotheses)
    assert r.overall_status is not CheckStatus.PASS
