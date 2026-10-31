"""Fase 7 (2026-10-31): la primera pasada de la aislada se reparte entre procesos.

El resultado tiene que ser EXACTAMENTE el del recorrido secuencial: mismas alternativas con
los mismos identificadores, mismos descartes y misma traza. Se compara la respuesta completa
de la API, sin el tiempo de cálculo, con 1 proceso y con 3.
"""

import copy
import json

from fastapi.testclient import TestClient

import engine.optimization.alternative_generator as ag
from api.server import app


def _caso(name, kind, level, P, Mx, My):
    return {"name": name, "kind": kind, "level": level, "P_kN": P, "Mx_kNm": Mx, "My_kNm": My, "Hx_kN": 0, "Hy_kN": 0}


# El ejemplo de la aislada de la pantalla (Aragón CR2 §3.4.1), con un rango acotado a 81
# plantas para que el camino secuencial no alargue la batería.
PETICION = {
    "project_name": "paralelo aislada",
    "column": {"shape": "cuadrada", "bx_m": 0.45, "by_m": 0.45},
    "materials": {"fc_MPa": 210, "fy_MPa": 4200, "bar_type": "corrugada", "concrete_unit_weight_kNm3": 2.4},
    "soil": {"qadm_kPa": 2.2, "pressure_basis": "BRUTA", "gamma_kNm3": 1.8, "Df_m": 1.0,
             "allow_temporary_increase_30pct": True},
    "search": {"B_min_m": 3.2, "B_max_m": 4.0, "B_step_m": 0.1, "L_min_m": 2.4, "L_max_m": 3.2,
               "L_step_m": 0.1, "max_LB_ratio": 2.0, "h_min_m": None, "h_max_m": None, "h_step_m": 0.05,
               "hook_type_x": "ninguno", "hook_type_y": "ninguno"},
    "units": {"force": "tonf", "moment": "tonf·m", "pressure": "kgf/cm²", "strength": "kgf/cm²",
              "length": "m", "unit_weight": "tonf/m³"},
    "combinations": [],
    "load_cases": [_caso("CM", "CM", None, 100, 8, 0), _caso("CV", "CV", None, 60, 5, 0),
                   _caso("SX", "CS", "RESISTENCIA", 15, 65, 0), _caso("SY", "CS", "RESISTENCIA", 10, 0, 50)],
    "combination_set": "E060_E030",
    "top_n": 5,
    "min_depth_interpretation": "EFFECTIVE_DEPTH",
}


def _sin_tiempo(d):
    d.pop("elapsed_seconds", None)
    if isinstance(d.get("summary"), dict):
        d["summary"].pop("elapsed_seconds", None)
    return d


def _con_procesos(monkeypatch, n):
    original = ag._resolver_plantas
    usados = []

    def forzado(plantas, contexto, workers):
        usados.append(len(plantas))
        return original(plantas, contexto, n)

    monkeypatch.setattr(ag, "_resolver_plantas", forzado)
    r = TestClient(app).post("/api/design", json=copy.deepcopy(PETICION))
    monkeypatch.setattr(ag, "_resolver_plantas", original)
    assert r.status_code == 200, r.text[:300]
    assert usados and usados[0] >= ag._UMBRAL_PLANTAS, "el caso tiene que superar el umbral del paralelo"
    return json.dumps(_sin_tiempo(r.json()), sort_keys=True, ensure_ascii=False)


def test_el_barrido_en_paralelo_da_exactamente_lo_mismo_que_el_secuencial(monkeypatch):
    secuencial = _con_procesos(monkeypatch, 1)
    paralelo = _con_procesos(monkeypatch, 3)
    assert json.loads(secuencial)["top"], "la igualdad tiene que comparar alternativas"
    assert paralelo == secuencial
