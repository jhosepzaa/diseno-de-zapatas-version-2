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
    if tipo == "conectada":
        # Fase 5 (2026-10-23): campos ADITIVOS de presentación posteriores a la referencia
        # —escena por terna del Top-N, parrillas y viga orientativa— y el texto de alcance
        # de la escena, que es prosa. Ningún número ni estado cambia; la referencia no se
        # regenera sin aprobación y el resto se compara íntegro.
        assert "bars" not in anterior["scene"] and actual["scene"]["bars"]
        for fila in actual["accepted"]:
            assert fila.pop("scene") is not None
        for fila in actual["comparison"]:
            assert fila.pop("scene") is None
        actual["scene"].pop("bars")
        actual["scene"].pop("bars_note")
        actual["scene"]["scope_note"] = anterior["scene"]["scope_note"]
        # La referencia histórica no se regenera. C6 corrigió SOLO esta hipótesis
        # de presentación obsoleta sobre H2 ya aprobado. La igualdad íntegra abajo
        # sigue exigiendo todos los números, estados y demás campos sin tolerancia.
        entradas = [e for e in anterior["trace"]
                    if e["id"] == "column_placement" and e["scope"] == "zap_ext"]
        assert len(entradas) == 1
        antigua = ("Holgura menor que d/2: el perímetro se truncaría, caso fuera del "
                   "alcance de esta fase (ver punzonamiento).")
        nueva = ("Holgura menor que d/2: el perímetro resistente es abierto. "
                 "La verificación de punzonamiento evalúa sus lados resistentes "
                 "y el momento local; allí se indica el estado y el alcance aplicable.")
        hipotesis = entradas[0]["hypotheses"]
        assert hipotesis.count(antigua) == 1
        hipotesis[hipotesis.index(antigua)] = nueva
    assert actual == anterior


def test_d9_no_modifica_las_referencias_aprobadas_de_c1_h2():
    hashes = {
        # Regenerado con aprobación en la fase 4 de la ronda del 2026-10-22: solo K1–K4
        # (docs/decisiones_ronda_2026_10_22.md). Hash anterior 3e5b4c38….
        "baseline.json": "a4269e948c7cbaba305f3ddd3996a98cf2a610ecb38a69fcd0dafe001f20d0f2",
        "baseline_connected.json": "9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e",
        "reference_pre_5a_non_beam.json": "89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7",
    }
    for nombre, esperado in hashes.items():
        assert hashlib.sha256((RAIZ / "tests/freeze" / nombre).read_bytes()).hexdigest() == esperado
