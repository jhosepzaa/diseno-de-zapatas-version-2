"""Mejoras M1 a M10 de la evaluación con documentos externos (docs/evaluacion_documentos_externos_2026_11_23.md).

Cada prueba reconstruye su valor a mano con los datos del documento externo, sin llamar al código que se prueba para
obtener el esperado.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.server import app

G = 9.80665
UNITS = dict(force="tonf", moment="tonf·m", pressure="kgf/cm²", strength="kgf/cm²", length="m", unit_weight="tonf/m³")
DEFS = [dict(name="S1", type="SERVICIO", factors={"CM": 1.0, "CV": 1.0}),
        dict(name="U1", type="FACTORIZADA", factors={"CM": 1.4, "CV": 1.7})]


@pytest.fixture(scope="module")
def cli():
    return TestClient(app)


def pachitea_z1(**extra):
    """Expediente de Pachitea, zapata Z-1: 1,75 × 1,65 × 0,50 m, columna 0,50 × 0,40 m, Pu = 50,85 t."""
    req = dict(units=UNITS, column=dict(shape="rectangular", bx_m=0.50, by_m=0.40),
               materials=dict(fc_MPa=210.0, fy_MPa=4200.0, concrete_unit_weight_kNm3=2.40),
               soil=dict(qadm_kPa=1.41, pressure_basis="NETA", gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05),
               search=dict(B_min_m=1.75, B_max_m=1.75, L_min_m=1.65, L_max_m=1.65, h_min_m=0.50, h_max_m=0.50,
                           hook_type_x="90", hook_type_y="90"),
               load_cases=[dict(name="CM", kind="CM", P_kN=20.33), dict(name="CV", kind="CV", P_kN=13.17)],
               combination_definitions=DEFS, top_n=1)
    for k, v in extra.items():
        req[k] = {**req[k], **v} if isinstance(v, dict) else v
    return req


# ------------------------------------------------------------------ M8 · flexión por metro de ancho

def test_m8_flexion_por_metro_reproduce_la_memoria_de_pachitea(cli):
    t = cli.post("/api/design", json=pachitea_z1()).json()["top"][0]
    # Memoria: Wu = Pu/Az = 50,85/(1,75·1,65) = 17,61 t/m²; Lv = (1,75 − 0,50)/2 = 0,625 m; Mu = 17,61·0,625²/2.
    qu = (1.4 * 20.33 + 1.7 * 13.17) / (1.75 * 1.65)
    mu_x = qu * 0.625 ** 2 / 2
    assert t["Mu_x_kNm_per_m"] / G == pytest.approx(mu_x, rel=2e-3)
    assert mu_x == pytest.approx(3.44, abs=0.01)                       # el valor que escribe la memoria
    assert t["flexure_width_x_m"] == pytest.approx(1.65) and t["cantilever_x_m"] == pytest.approx(0.625)
    assert t["Mu_x_kNm_per_m"] == pytest.approx(t["Mu_x_kNm"] / 1.65)
    assert t["As_min_y_cm2_per_m"] == pytest.approx(t["As_min_y_cm2"] / 1.75)


def test_m8_la_memoria_de_la_aislada_trae_la_tabla_por_metro(cli):
    r = cli.post("/api/report", json=pachitea_z1())
    assert r.status_code == 200 and "Flexión por metro de ancho" in r.text


# ------------------------------------------------------------------ M10 · desglose de la presión de servicio

def _seccion(html: str, titulo: str, largo: int = 3000) -> str:
    import re
    i = html.find(titulo)
    assert i >= 0, titulo
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", html[i:i + largo]))


def test_m10_desglose_de_la_presion_de_servicio_en_la_memoria_de_la_aislada(cli):
    texto = _seccion(cli.post("/api/report", json=pachitea_z1()).text, "Desglose de la presión de servicio")
    A = 1.75 * 1.65
    w_zap = A * 0.50 * 2.40                     # tonf
    w_rel = A * (1.80 - 0.50) * 1.80
    sc = 0.5 * A                                # 0,05 kgf/cm² = 0,5 tonf/m²
    q = lambda f: f / A / 10                    # tonf/m² -> kgf/cm²
    assert "(S1, A = 2.888 m²)" in texto or "(S1, A = 2.887 m²)" in texto
    for fila, fuerza, presion in (("Columna(s), P/A", 33.50, q(33.50)), ("W_zap/A", w_zap, q(w_zap)),
                                  ("W_rell/A", w_rel, q(w_rel)), ("s/c", sc, q(sc))):
        assert f"{fila} | | {fuerza:.2f} | | {presion:.2f}" in texto, fila
    media = q(33.50 + w_zap + w_rel + sc)
    assert f"Presión media (suma) | | — | | {media:.2f}" in texto
    # Base NETA: se resta γ·Df = 1,80·1,80 = 3,24 tonf/m² del pico (concéntrica: pico = media).
    sobrecapa = 1.80 * 1.80 / 10                # kgf/cm²
    assert f"γ·Df (base NETA declarada) | | — | | {sobrecapa:.2f}" in texto
    assert f"{media - sobrecapa:.2f} ≤ 1.41" in texto


def test_m10_desglose_de_la_presion_de_servicio_en_la_memoria_de_la_combinada(cli):
    from tests.test_api_combined_phase2 import _request
    texto = _seccion(cli.post("/api/report-combined", json=_request()).text, "Desglose de la presión de servicio")
    # S1 de las dos columnas: 1078 + 2157 kN; sin s/c declarada.
    assert "Columna(s), P/A | | 3235.00" in texto
    assert "Sobrecarga sobre el terreno, s/c | | 0.00 | | 0.00" in texto
    assert "base NETA" not in texto.split("Términos sobre")[0]
