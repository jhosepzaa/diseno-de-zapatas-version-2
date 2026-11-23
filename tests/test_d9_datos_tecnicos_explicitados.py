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
    # (docs/analisis/ronda_2026_10_22/regenerar_conectada_respuesta.py). Regenerada otra vez el
    # 2026-11-14 con las dos entradas de §21.5.2.1 de la viga, lo único distinto
    # (docs/freeze_cuantia_maxima_viga.md).
    # La aislada se regeneró con aprobación el 2026-11-23 para incorporar los 10 campos aditivos de la
    # flexión por metro de ancho (M8); el script comprobó antes que nada más difería
    # (docs/analisis/evaluacion_externa_2026_11_23/regenerar_aislada_respuesta_m8.py).
    assert actual == anterior


def test_d9_no_modifica_las_referencias_aprobadas_de_c1_h2():
    hashes = {
        # Regenerado con aprobación el 2026-11-14: cuantía máxima de la viga, §21.5.2.1, V1 a V6
        # (docs/freeze_cuantia_maxima_viga.md). Hash anterior 14ce61f5….
        "baseline.json": "3f5560a186dbd07fe645da5d06886a9866507cbe605f817b31c0f1776ed740aa",
        # Regenerado con aprobación el 2026-11-14: cuantía máxima de la viga, §21.5.2.1, 12 casos
        # (docs/freeze_cuantia_maxima_viga.md). Hash anterior 6c105b10….
        "baseline_connected.json": "4a3635ffb1635e3437a8ad38b9fc15d3d08bef79173d35c58117c18b1d6f646b",
        "reference_pre_5a_non_beam.json": "89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7",
    }
    for nombre, esperado in hashes.items():
        assert hashlib.sha256((RAIZ / "tests/freeze" / nombre).read_bytes()).hexdigest() == esperado
