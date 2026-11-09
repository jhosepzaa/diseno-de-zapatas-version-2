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
    # La conectada se regeneró con aprobación el 2026-10-23 para incorporar los campos
    # aditivos de la fase 5 (escena por terna, parrillas, viga orientativa) y la hipótesis
    # de C6; el script comprobó antes que nada más difería
    # (docs/analisis/ronda_2026_10_22/regenerar_conectada_respuesta.py).
    assert actual == anterior


def test_d9_no_modifica_las_referencias_aprobadas_de_c1_h2():
    hashes = {
        # Regenerado con aprobación el 2026-11-07: P12-20, opción A, entradas de la fase 12 y
        # estados del anclaje sin barra (docs/p12_20_revision_congelamiento.md). Hash anterior
        # a4269e94….
        "baseline.json": "14ce61f58d3f29040eaf033cc691b85937d8f4799adff3df2d2f05a4bf57a5df",
        # Regenerado con aprobación el 2026-11-08: signos de la conectada, Z3, Z12 y Z14
        # (docs/fase13_defectos_signo_conectada.md). Hash anterior a0523d43….
        "baseline_connected.json": "6c105b100280a4b29da42d9bb2de93ba308e881631206fdebafc349f37646422",
        "reference_pre_5a_non_beam.json": "89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7",
    }
    for nombre, esperado in hashes.items():
        assert hashlib.sha256((RAIZ / "tests/freeze" / nombre).read_bytes()).hexdigest() == esperado
