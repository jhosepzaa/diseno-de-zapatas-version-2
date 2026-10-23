"""Fase 4 de la ronda del 2026-10-22: congelamiento DIRIGIDO, aprobado por el proyectista.

Aprobación (2026-10-22, «apruebo ambas»):
  1. regenerar en `tests/freeze/baseline.json` SOLO K1, K2, K3 y K4;
  2. actualizar `docs/contratos/ejemplos/combinada.respuesta.json`.

Qué hace, y nada más:
- carga `baseline.json`, sustituye las cuatro entradas K por la instantánea actual del motor
  y lo vuelve a escribir con el mismo `dumps` del congelamiento y finales LF;
- antes de escribir, COMPRUEBA que los otros 26 casos de la instantánea actual son
  idénticos a los congelados; si alguno difiere, aborta sin escribir nada;
- no toca `baseline_connected.json`, y comprueba que la conectada sigue idéntica;
- regenera `combinada.respuesta.json` con la respuesta actual de la API a
  `combinada.zapata.json`, sin `elapsed_seconds`, en el formato de siempre (UTF-8, sangría de
  2, CRLF).

Uso, desde la raíz del repositorio:
    py -3 -B docs/analisis/ronda_2026_10_22/freeze_fase4_dirigido.py
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, ".")

from tests.freeze import test_freeze_connected as conectada
from tests.freeze import test_freeze_isolated as aislada
from tests.freeze.snapshot import dumps

APROBADOS = [
    "K1_dos_columnas_simetricas",
    "K2_columna_en_limite_de_propiedad",
    "K3_tres_columnas_desiguales",
    "K4_voladizos_largos_sin_momento_negativo",
]
BASELINE = pathlib.Path("tests/freeze/baseline.json")
BASELINE_CONECTADA = pathlib.Path("tests/freeze/baseline_connected.json")
REFERENCIA = pathlib.Path("docs/contratos/ejemplos/combinada.respuesta.json")


def main() -> None:
    congelado = json.loads(BASELINE.read_text(encoding="utf-8"))
    actual = json.loads(dumps(aislada._build_all()))
    assert set(actual) == set(congelado), "el conjunto de casos cambió: no es una regeneración dirigida"
    distintos = sorted(k for k in actual if actual[k] != congelado[k])
    assert distintos == APROBADOS, f"cambian casos no aprobados: {distintos}"

    con_congelado = json.loads(BASELINE_CONECTADA.read_text(encoding="utf-8"))
    con_actual = json.loads(dumps(conectada._build_all()))
    assert con_actual == con_congelado, "la conectada cambió: no está aprobada"

    for k in APROBADOS:
        congelado[k] = actual[k]
    with open(BASELINE, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(congelado))
    print(f"baseline.json: regenerados {len(APROBADOS)} casos aprobados; los otros "
          f"{len(congelado) - len(APROBADOS)} intactos. baseline_connected.json sin tocar.")

    from fastapi.testclient import TestClient

    from api.server import app

    with open("docs/contratos/ejemplos/combinada.zapata.json", encoding="utf-8") as f:
        peticion = json.load(f)["peticion"]
    r = TestClient(app).post("/api/design-combined", json=peticion)
    assert r.status_code == 200, r.text[:300]
    datos = r.json()
    datos.pop("elapsed_seconds", None)
    texto = json.dumps(datos, indent=2, ensure_ascii=False).replace("\n", "\r\n") + "\r\n"
    REFERENCIA.write_bytes(texto.encode("utf-8"))
    print(f"{REFERENCIA}: regenerada con la respuesta actual de la API.")


if __name__ == "__main__":
    main()
