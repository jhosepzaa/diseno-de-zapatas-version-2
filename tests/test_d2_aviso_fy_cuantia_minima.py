"""D-2 (ronda del 2026-10-22): aviso del umbral de fy de la cuantía mínima, E.060 §9.7.2.

Decisión aprobada (`docs/decisiones_ronda_2026_10_22.md`): el umbral se aplica LITERAL —fy <
420 MPa → 0,0020— y se AVISA cuando fy queda a menos del 3 % por debajo, que es donde cae el
acero escrito como 4200 kgf/cm² (411,9 MPa) o 60 ksi (413,7 MPa). El aviso es una entrada
INFO: no cambia ninguna cuantía, ningún estado ni ningún caso congelado (todos usan 420 MPa).
"""

from __future__ import annotations

import copy
import json

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.codes.peru.e060_concrete import (
    FY_THRESHOLD_NOTICE_BAND,
    RHO_MIN_FY_THRESHOLD_MPA,
    E060ConcreteCode,
)
from engine.foundation.flexure import fy_threshold_trace_entry
from engine.results.status import CheckStatus
from engine.units.unit_registry import strength_to_MPa

CODE = E060ConcreteCode()


def test_la_conversion_exacta_es_la_que_motiva_el_aviso():
    """Reconstrucción independiente: 4200 kgf/cm² × 9,80665 N/kgf / 100 mm²/cm² = 411,88 MPa."""
    assert 4200 * 9.80665 / 100 == pytest.approx(411.8793)
    assert strength_to_MPa(4200, "kgf/cm²") == pytest.approx(411.8793, rel=1e-6)


@pytest.mark.parametrize(
    "fy, hay_aviso",
    [
        (407.39, False),          # justo fuera de la banda del 3 %
        (407.40, True),           # 420·0,97 = 407,4: borde inferior incluido
        (411.8793, True),         # 4200 kgf/cm²
        (413.69, True),           # 60 ksi
        (419.999, True),
        (420.0, False),           # en el umbral ya rige 0,0018: nada que avisar
        (500.0, False),
        (280.0, False),           # otro grado, lejos del umbral
    ],
)
def test_banda_del_aviso(fy, hay_aviso):
    assert RHO_MIN_FY_THRESHOLD_MPA == 420.0 and FY_THRESHOLD_NOTICE_BAND == 0.03
    assert (CODE.rho_min_threshold_note(fy, "corrugada") is not None) is hay_aviso


def test_el_umbral_sigue_siendo_literal():
    """D-2 no cambia la cuantía: sigue 0,0020 por debajo de 420 y 0,0018 desde 420."""
    assert CODE.rho_min_temperature(411.8793, "corrugada")[0] == 0.0020
    assert CODE.rho_min_temperature(420.0, "corrugada")[0] == 0.0018


def test_la_entrada_de_traza_es_info_y_lleva_hipotesis():
    e = fy_threshold_trace_entry(CODE, 411.8793, "corrugada")
    assert e is not None
    assert e.status is CheckStatus.INFO and not e.status.discards
    assert e.result_value == 0.0020 and e.hypotheses and "§9.7.2" in e.code_reference
    assert fy_threshold_trace_entry(CODE, 420.0, "corrugada") is None
    assert CODE.rho_min_threshold_note(411.88, "lisa") is None


RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined", "conectada": "/api/design-connected"}


def _respuesta(tipo, fy, unidad):
    with open(f"docs/contratos/ejemplos/{tipo}.zapata.json", encoding="utf-8") as f:
        p = copy.deepcopy(json.load(f)["peticion"])
    if unidad != "MPa":
        p["units"]["strength"] = unidad
        p["materials"]["fc_MPa"] = round(p["materials"]["fc_MPa"] * 100 / 9.80665, 4)
    p["materials"]["fy_MPa"] = fy
    r = TestClient(app).post(RUTAS[tipo], json=p)
    assert r.status_code == 200, r.text[:300]
    return r.json()


def _trazas(tipo, d):
    return d["trace"] if tipo == "conectada" else (d["top"][0]["trace"] if d["top"] else [])


@pytest.mark.parametrize("tipo, esperadas", [("aislada", 1), ("combinada", 1), ("conectada", 2)])
def test_api_avisa_con_4200_kgf_y_no_con_420_mpa(tipo, esperadas):
    con = [t for t in _trazas(tipo, _respuesta(tipo, 4200, "kgf/cm²")) if t["id"] == "rho_min_fy_threshold"]
    sin = [t for t in _trazas(tipo, _respuesta(tipo, 420, "MPa")) if t["id"] == "rho_min_fy_threshold"]
    assert len(con) == esperadas and all(t["status"] == "INFO" for t in con)
    if tipo == "conectada":
        assert {t["scope"] for t in con} == {"zap_ext", "zap_int"}
    assert sin == []
