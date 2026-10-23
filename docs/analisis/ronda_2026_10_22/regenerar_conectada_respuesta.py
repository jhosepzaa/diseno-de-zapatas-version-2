"""Regeneración DIRIGIDA de `docs/contratos/ejemplos/conectada.respuesta.json` (2026-10-23).

Aprobación del proyectista (2026-10-23, «apruebo el inciso 2»): incorporar a la referencia
los campos ADITIVOS de presentación de la fase 5 —escena por terna del Top-N, parrillas de
las zapatas y viga orientativa— que hoy `test_d9` retira antes de comparar.

Qué hace, y nada más:
- obtiene la respuesta actual de la API a `conectada.zapata.json`;
- ANTES de escribir, le retira esos campos (y normaliza las dos prosas ya corregidas: el
  texto de alcance de la escena y la hipótesis de C6) y comprueba que el resto es IDÉNTICO a
  la referencia vigente; si algo más difiere, aborta sin escribir;
- escribe la respuesta actual, sin `elapsed_seconds`, en el formato de siempre (UTF-8,
  sangría de 2, CRLF).

Uso, desde la raíz del repositorio:
    py -3 -B docs/analisis/ronda_2026_10_22/regenerar_conectada_respuesta.py
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys

sys.path.insert(0, ".")

REFERENCIA = pathlib.Path("docs/contratos/ejemplos/conectada.respuesta.json")
PETICION = pathlib.Path("docs/contratos/ejemplos/conectada.zapata.json")
ANTIGUA = ("Holgura menor que d/2: el perímetro se truncaría, caso fuera del "
           "alcance de esta fase (ver punzonamiento).")
NUEVA = ("Holgura menor que d/2: el perímetro resistente es abierto. "
         "La verificación de punzonamiento evalúa sus lados resistentes "
         "y el momento local; allí se indica el estado y el alcance aplicable.")


def _sin_campos_fase5(actual: dict, anterior: dict) -> dict:
    v = copy.deepcopy(actual)
    for fila in v["accepted"]:
        assert fila.pop("scene") is not None
    for fila in v["comparison"]:
        assert fila.pop("scene") is None
    v["scene"].pop("bars")
    v["scene"].pop("bars_note")
    v["scene"]["scope_note"] = anterior["scene"]["scope_note"]
    for e in v["trace"]:
        if e["id"] == "column_placement" and e["scope"] == "zap_ext":
            e["hypotheses"] = [ANTIGUA if h == NUEVA else h for h in e["hypotheses"]]
    return v


def main() -> None:
    from fastapi.testclient import TestClient

    from api.server import app

    anterior = json.loads(REFERENCIA.read_text(encoding="utf-8"))
    anterior.pop("elapsed_seconds", None)
    peticion = json.loads(PETICION.read_text(encoding="utf-8"))["peticion"]
    r = TestClient(app).post("/api/design-connected", json=peticion)
    assert r.status_code == 200, r.text[:300]
    actual = r.json()
    actual.pop("elapsed_seconds", None)
    assert _sin_campos_fase5(actual, anterior) == anterior, \
        "cambia algo más que los campos aditivos de la fase 5: no se escribe"

    texto = json.dumps(actual, indent=2, ensure_ascii=False).replace("\n", "\r\n") + "\r\n"
    REFERENCIA.write_bytes(texto.encode("utf-8"))
    print(f"{REFERENCIA}: regenerada. Solo se añadieron los campos de la fase 5 "
          f"({len(actual['accepted'])} escena(s) por terna, {len(actual['scene']['bars'])} barras "
          f"en la escena recomendada) y las dos prosas ya corregidas.")


if __name__ == "__main__":
    main()
