"""Regeneración DIRIGIDA de `docs/contratos/ejemplos/aislada.respuesta.json` (M8, 2026-11-23).

Aprobación del proyectista (2026-11-23): incorporar a la referencia los 10 campos ADITIVOS de la flexión por
metro de ancho (M8). Qué hace, y nada más:
- obtiene la respuesta actual de la API a `aislada.zapata.json`;
- comprueba que, quitando esos 10 campos de `top[0]`, todo lo demás es IDÉNTICO a la referencia vigente (salvo la
  duración del barrido); si algo más difiere, aborta sin escribir;
- escribe la referencia vigente con los 10 campos insertados en el orden de la respuesta, conservando su
  `elapsed_seconds` y su formato (UTF-8, sangría de 2, finales de línea del archivo).

Uso, desde la raíz del repositorio:
    py -3 -B docs/analisis/evaluacion_externa_2026_11_23/regenerar_aislada_respuesta_m8.py
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys

sys.path.insert(0, ".")

REFERENCIA = pathlib.Path("docs/contratos/ejemplos/aislada.respuesta.json")
PETICION = pathlib.Path("docs/contratos/ejemplos/aislada.zapata.json")
NUEVOS = ("flexure_width_x_m", "flexure_width_y_m", "cantilever_x_m", "cantilever_y_m", "Mu_x_kNm_per_m",
          "Mu_y_kNm_per_m", "As_req_x_cm2_per_m", "As_req_y_cm2_per_m", "As_min_x_cm2_per_m", "As_min_y_cm2_per_m")


def main() -> None:
    from fastapi.testclient import TestClient

    from api.server import app

    crudo = REFERENCIA.read_bytes()
    crlf = b"\r\n" in crudo
    anterior = json.loads(crudo.decode("utf-8"))
    actual = TestClient(app).post("/api/design", json=json.loads(PETICION.read_text(encoding="utf-8"))["peticion"]).json()
    assert len(actual["top"]) == len(anterior["top"]) == 1
    sin = copy.deepcopy(actual)
    for k in NUEVOS:
        sin["top"][0].pop(k)
    a, b = copy.deepcopy(anterior), sin
    for d in (a, b):
        d.pop("elapsed_seconds", None)
        d["summary"].pop("elapsed_seconds", None)
    assert a == b, "Algo más que los 10 campos de M8 difiere: no se escribe."
    nuevo = copy.deepcopy(anterior)
    fila = {}
    for k in actual["top"][0]:
        fila[k] = actual["top"][0][k] if k in NUEVOS else anterior["top"][0][k]
    nuevo["top"][0] = fila
    texto = json.dumps(nuevo, ensure_ascii=False, indent=2) + "\n"
    REFERENCIA.write_bytes((texto.replace("\n", "\r\n") if crlf else texto).encode("utf-8"))
    print("escrito", REFERENCIA, "con", len(NUEVOS), "campos nuevos")


if __name__ == "__main__":
    main()
