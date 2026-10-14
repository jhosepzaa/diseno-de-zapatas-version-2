"""D9: datos técnicos explícitos en diseño, memoria y apertura de proyectos.

Comprueba el defecto real (omisión que se rellenaba silenciosamente), las cuatro
peticiones y la conservación exacta de respuestas completas anteriores a D9.
"""
from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from tests.test_e2e_phase3 import PAYLOAD_VIGA

RAIZ = Path(__file__).resolve().parents[1]
EJEMPLOS = RAIZ / "docs/contratos/ejemplos"
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined",
         "conectada": "/api/design-connected", "viga": "/api/design-beam"}
CAMPOS = ["soil", "materials", "soil.qadm_kPa", "soil.gamma_kNm3", "soil.Df_m",
          "materials.fc_MPa", "materials.fy_MPa"]


def peticion(tipo):
    if tipo == "viga":
        return copy.deepcopy(PAYLOAD_VIGA)
    return json.loads((EJEMPLOS / f"{tipo}.zapata.json").read_text(encoding="utf-8"))["peticion"]


@pytest.mark.parametrize("tipo", RUTAS)
@pytest.mark.parametrize("campo", CAMPOS)
@pytest.mark.parametrize("operacion", ["design", "report", "rewrite"])
def test_dato_omitido_es_422_y_conserva_su_ruta(tipo, campo, operacion):
    entrada = peticion(tipo)
    partes = campo.split(".")
    contenedor = entrada if len(partes) == 1 else entrada[partes[0]]
    del contenedor[partes[-1]]
    if operacion == "rewrite":
        ruta = "/api/units/rewrite"
        cuerpo = {"typology": tipo, "units": entrada["units"], "request": entrada}
        prefijo = ["body", "request"]
    else:
        ruta = RUTAS[tipo] if operacion == "design" else RUTAS[tipo].replace("design", "report")
        cuerpo, prefijo = entrada, ["body"]
    respuesta = TestClient(app).post(ruta, json=cuerpo)
    assert respuesta.status_code == 422, respuesta.text
    errores = respuesta.json()["detail"]
    assert any(e["loc"] == [*prefijo, *partes] and e["type"] == "missing" for e in errores)


@pytest.mark.parametrize("tipo", ["aislada", "combinada", "conectada"])
def test_peticion_completa_conserva_exactamente_la_respuesta_anterior_a_d9(tipo):
    anterior = json.loads((EJEMPLOS / f"{tipo}.respuesta.json").read_text(encoding="utf-8"))
    respuesta = TestClient(app).post(RUTAS[tipo], json=peticion(tipo))
    assert respuesta.status_code == 200
    actual = respuesta.json()
    # Solo la duración real del barrido es diagnóstico variable.
    for datos in (anterior, actual):
        datos.pop("elapsed_seconds", None)
        if "summary" in datos:
            datos["summary"].pop("elapsed_seconds", None)
    assert actual == anterior


def test_d9_no_modifica_las_referencias_aprobadas_de_c1_h2():
    hashes = {
        "baseline.json": "3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270",
        "baseline_connected.json": "9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e",
        "reference_pre_5a_non_beam.json": "89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7",
    }
    for nombre, esperado in hashes.items():
        assert hashlib.sha256((RAIZ / "tests/freeze" / nombre).read_bytes()).hexdigest() == esperado
