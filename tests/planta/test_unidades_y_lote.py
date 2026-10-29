"""Reescritura de unidades de un proyecto v2 y ruta del lote (pedidos de la sesión principal)."""

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.units.unit_registry import to_si
from planta import modelo, unidades
from tests.planta.test_derivacion import _proyecto_con_grupo

RAIZ = Path(__file__).resolve().parents[2]
OTRAS = {"force": "tonf", "moment": "tonf·m", "pressure": "kgf/cm²", "strength": "kgf/cm²",
         "length": "cm", "unit_weight": "tonf/m³"}
SI = {"force": "kN", "moment": "kN·m", "pressure": "kPa", "strength": "MPa", "length": "m", "unit_weight": "kN/m³"}


def _si(valor, magnitud, unidades_):
    return to_si(valor, magnitud, unidades_[magnitud])


def test_el_valor_fisico_no_cambia():
    datos = _proyecto_con_grupo()
    datos["criterios"] = {"holgura_minima_m": 0.3}
    datos["grupos"][0]["peticion"]["search"]["h_max_m"] = 1.1     # dato del grupo, no derivado
    datos["plantillas"] = {"aislada": {"search": {"B_min_m": 1.0, "h_step_m": 0.05}}}
    r = TestClient(app).post("/api/planta/proyecto/unidades", json={"proyecto": datos, "unidades": OTRAS})
    assert r.status_code == 200, r.json()
    nuevo = r.json()
    assert nuevo["unidades"] == OTRAS
    tol = dict(rel=5e-6)
    e0, e1 = datos["elementos"][1], nuevo["elementos"][1]
    assert _si(e1["x_m"], "length", OTRAS) == pytest.approx(e0["x_m"], **tol)
    assert e1["x_m"] == pytest.approx(950.0)
    c0, c1 = e0["cargas"][0], e1["cargas"][0]
    assert _si(c1["P_kN"], "force", OTRAS) == pytest.approx(c0["P_kN"], **tol)
    assert _si(c1["Mx_kNm"], "moment", OTRAS) == pytest.approx(c0["Mx_kNm"], **tol)
    assert _si(nuevo["terreno"]["suelo"]["qadm_kPa"], "pressure", OTRAS) == pytest.approx(220.0, **tol)
    assert _si(nuevo["materiales"]["fc_MPa"], "strength", OTRAS) == pytest.approx(21.0, **tol)
    assert _si(nuevo["criterios"]["holgura_minima_m"], "length", OTRAS) == pytest.approx(0.3, **tol)
    assert nuevo["plantillas"]["aislada"]["search"]["B_min_m"] == pytest.approx(100.0)
    pet = nuevo["grupos"][0]["peticion"]
    assert pet["units"] == OTRAS
    assert pet["columns"][1]["distance_from_first_m"] == pytest.approx(300.0)
    assert pet["search"]["h_max_m"] == pytest.approx(110.0)
    assert _si(pet["site_limits"]["end_clearance_m"], "length", OTRAS) == pytest.approx(12 - 9.5 - 0.225, **tol)
    # La petición sigue siendo literal: sin la expansión de combination_set.
    assert "combination_definitions" not in pet and "allow_seismic_reduction_80pct" not in pet["soil"]
    # Y vuelve: ida y vuelta al SI con el mismo valor físico.
    vuelta = unidades.reescribir(nuevo, SI)
    assert vuelta["elementos"][1]["x_m"] == pytest.approx(9.5, **tol)
    assert vuelta["grupos"][0]["peticion"]["columns"][0]["load_cases"][0]["P_kN"] == pytest.approx(1000.0, **tol)


def test_un_v1_migrado_cambia_de_unidades():
    original = json.loads((RAIZ / "proyectos/Aragon-CR2-problema-2-conectada.zapata.json").read_text(encoding="utf-8"))
    v2 = modelo.guardar(modelo.abrir(original))
    nuevo = unidades.reescribir(v2, SI)
    modelo.abrir(nuevo)
    assert nuevo["grupos"][0]["peticion"]["units"] == SI


def test_proyecto_invalido_422():
    datos = _proyecto_con_grupo()
    datos["elementos"][1]["x_m"] = 9.0      # ya no casa con su grupo
    r = TestClient(app).post("/api/planta/proyecto/unidades", json={"proyecto": datos, "unidades": OTRAS})
    assert r.status_code == 422


def test_ruta_del_lote():
    c = TestClient(app)
    r = c.post("/api/planta/lote", json={"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 10, "y_m": 0}, {"x_m": 10, "y_m": 5},
                                                      {"x_m": 5, "y_m": 5}, {"x_m": 5, "y_m": 10}, {"x_m": 0, "y_m": 10}]})
    assert r.json() == {"simple": True, "defectos": [], "area": 75.0, "perimetro": 40.0}
    r = c.post("/api/planta/lote", json={"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 10, "y_m": 10},
                                                      {"x_m": 10, "y_m": 0}, {"x_m": 0, "y_m": 10}]})
    assert r.json()["simple"] is False and "autointersecta" in r.json()["defectos"][0]


def test_vs30_en_el_terreno():
    datos = copy.deepcopy(_proyecto_con_grupo())
    datos["terreno"]["vs30_m_s"] = 300.0
    assert modelo.abrir(datos).terreno.vs30_m_s == 300.0
    datos["terreno"]["vs30_m_s"] = -1
    assert TestClient(app).post("/api/planta/proyecto/abrir", json=datos).status_code == 422
