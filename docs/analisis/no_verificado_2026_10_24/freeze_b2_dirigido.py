"""Congelamiento DIRIGIDO de B2 (relleno sobre la viga en el vano), aprobado por el proyectista.

Aprobación (2026-10-24, «apruebo aquello que mencionas»):
  1. regenerar en `tests/freeze/baseline_connected.json` SOLO Z8 y Z15;
  2. actualizar `docs/contratos/ejemplos/aislada.respuesta.json`, que difiere solo en el
     texto de la limitación `connected_beam_fill_over_span` (ahora IMPLEMENTADO).

Qué hace, y nada más:
- comprueba ANTES de escribir que los otros 16 casos conectados y los 30 de `baseline.json`
  son idénticos a los congelados, y que la respuesta de la aislada solo difiere en esa
  entrada; si algo más difiere, aborta sin escribir;
- escribe con el mismo `dumps` del congelamiento (LF) y la referencia en su formato (UTF-8,
  sangría 2, CRLF).

Uso, desde la raíz:  py -3 -B docs/analisis/no_verificado_2026_10_24/freeze_b2_dirigido.py
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys

sys.path.insert(0, ".")

from tests.freeze import test_freeze_connected as conectada
from tests.freeze import test_freeze_isolated as aislada
from tests.freeze.snapshot import dumps

APROBADOS = ["Z15_par_puro_con_peso_propio_de_viga_explicito", "Z8_peso_propio_de_viga_explicito"]
BASELINE = pathlib.Path("tests/freeze/baseline.json")
BASELINE_CONECTADA = pathlib.Path("tests/freeze/baseline_connected.json")
REFERENCIA = pathlib.Path("docs/contratos/ejemplos/aislada.respuesta.json")
LIMITACION = "connected_beam_fill_over_span"


def main() -> None:
    con_congelado = json.loads(BASELINE_CONECTADA.read_text(encoding="utf-8"))
    con_actual = json.loads(dumps(conectada._build_all()))
    assert set(con_actual) == set(con_congelado), "cambió el conjunto de casos"
    distintos = sorted(k for k in con_actual if con_actual[k] != con_congelado[k])
    assert distintos == APROBADOS, f"cambian casos no aprobados: {distintos}"
    for k in APROBADOS:
        for parte in ("estados", "estados_blandos", "rechazo"):
            assert con_actual[k].get(parte) == con_congelado[k].get(parte), (k, parte)

    ais_congelado = json.loads(BASELINE.read_text(encoding="utf-8"))
    assert json.loads(dumps(aislada._build_all())) == ais_congelado, "baseline.json cambió: no aprobado"

    from fastapi.testclient import TestClient

    from api.server import app

    peticion = json.loads(pathlib.Path("docs/contratos/ejemplos/aislada.zapata.json").read_text(encoding="utf-8"))["peticion"]
    r = TestClient(app).post("/api/design", json=peticion)
    assert r.status_code == 200, r.text[:300]
    actual = r.json()
    anterior = json.loads(REFERENCIA.read_text(encoding="utf-8"))
    # La duración del barrido es diagnóstico variable; el DTO exige el campo, así que se
    # conserva el valor de la referencia en vez de quitarlo.
    actual["summary"]["elapsed_seconds"] = anterior["summary"]["elapsed_seconds"]
    a, b = copy.deepcopy(actual), copy.deepcopy(anterior)
    for d in (a, b):
        d["limitations"] = [x for x in d["limitations"] if x["id"] != LIMITACION]
    assert a == b, "la aislada difiere en algo más que la entrada de la limitación"

    for k in APROBADOS:
        con_congelado[k] = con_actual[k]
    with open(BASELINE_CONECTADA, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(con_congelado))
    texto = json.dumps(actual, indent=2, ensure_ascii=False).replace("\n", "\r\n") + "\r\n"
    REFERENCIA.write_bytes(texto.encode("utf-8"))
    print(f"baseline_connected.json: regenerados {APROBADOS}; los otros "
          f"{len(con_congelado) - len(APROBADOS)} intactos. baseline.json sin tocar.")
    print(f"{REFERENCIA}: actualizada (solo la entrada {LIMITACION}).")


if __name__ == "__main__":
    main()
