"""Poda de la búsqueda de h por presión de contacto (defecto corregido el 2026-10-27).

La búsqueda de h de la aislada se interrumpe cuando la presión ya no puede cumplir con
ningún h mayor. Comparaba el qmax BRUTO con el qadm declarado tal cual, y no con el criterio
de la verificación de presión: se saltaba el +30 % de E.060 §15.2.4 en las combinaciones con
sismo y la conversión a base NETA. Con el ejemplo de Aragón §3.4.1 cortaba 3,40 × 3,40 m en
h = 0,50 m, cuando con h = 0,65 m esa zapata es CONFORME.
"""
from __future__ import annotations

import copy
import runpy

import pytest
from fastapi.testclient import TestClient

from api.server import app

EJEMPLO = runpy.run_path("docs/analisis/aragon_ejemplos/generar_y_evaluar.py", run_name="lib")["AISLADA"]
cliente = TestClient(app)


def _disenar(B: float, L: float, h_min: float, h_max: float, **suelo) -> dict:
    p = copy.deepcopy(EJEMPLO)
    p["search"].update(B_min_m=B, B_max_m=B, L_min_m=L, L_max_m=L, h_min_m=h_min, h_max_m=h_max)
    p["soil"].update(suelo)
    # P12-20 (2026-11-07): barra vertical declarada; sin ella el anclaje (P12-5) queda NO
    # VERIFICADO por dato faltante y ninguna alternativa sale CONFORME.
    p["column"].update(vertical_bar='1/2"', vertical_bar_hooked=True)
    r = cliente.post("/api/design", json=p)
    assert r.status_code == 200, r.text
    return r.json()


def test_el_rango_de_h_ya_no_corta_antes_de_la_solucion():
    """Con el rango 0,50–1,00 m se llega a h = 0,65 m, la misma que con h fijo."""
    amplio = _disenar(3.4, 3.4, 0.50, 1.00)
    fijo = _disenar(3.4, 3.4, 0.65, 0.65)
    assert amplio["top"] and fijo["top"]
    assert amplio["top"][0]["h_m"] == pytest.approx(0.65)
    assert amplio["top"][0]["status_label"] == fijo["top"][0]["status_label"] == "CONFORME"


def test_en_el_h_donde_antes_se_cortaba_la_presion_cumple():
    """Reconstrucción del motivo, sin la poda: a h = 0,50 m la presión PASA con el +30 %, de
    modo que interrumpir allí por presión era un error. Lo que falla son cortante y
    punzonamiento, que un h mayor sí corrige."""
    j = _disenar(3.4, 3.4, 0.50, 0.50)
    assert not j["top"]
    motivos = {d["reason"] for d in j["discarded"]}
    assert not any("qmax > qadm" in m for m in motivos), motivos


def test_sin_el_30_por_ciento_la_poda_sigue_actuando_cuando_corresponde():
    """Sin el +30 %, la combinación con sismo sí excede qadm: la poda debe seguir cortando
    —es correcta cuando la verificación de presión falla— y no aparece ninguna alternativa."""
    j = _disenar(3.4, 3.4, 0.50, 1.00, allow_temporary_increase_30pct=False)
    assert not j["top"]
    assert any("Búsqueda de h interrumpida" in (d.get("example_explanation") or "") for d in j["discarded"])
