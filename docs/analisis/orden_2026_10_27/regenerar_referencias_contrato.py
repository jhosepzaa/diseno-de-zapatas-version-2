"""Regeneración DIRIGIDA de las referencias de contrato de `docs/contratos/ejemplos/`.

Aprobada por el proyectista el 2026-10-29. Los cambios esperados vienen de la retirada de los
pesos de optimización y de E.060 §15.7 sobre el peralte efectivo, ambos del 2026-10-27
(`docs/correcciones_orden_y_suelo_2026_10_27.md`):
- desaparecen `score` y `score_breakdown` de las respuestas;
- cambia el texto de la limitación de §15.7 en la aislada;
- desaparece `weights` del proyecto de la aislada.

El script se DETIENE si encuentra cualquier otra diferencia. Conserva `elapsed_seconds` de la
referencia anterior, porque es diagnóstico variable y las pruebas lo ignoran.

Uso, desde la raíz: py -3 -B docs/analisis/orden_2026_10_27/regenerar_referencias_contrato.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient  # noqa: E402

from api.server import app  # noqa: E402

E = Path("docs/contratos/ejemplos")
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined", "conectada": "/api/design-connected"}
RETIRADOS = {"score", "score_breakdown"}


def diferencias(a, b, ruta=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            sub = f"{ruta}.{k}"
            if k not in b:
                yield ("retirado", sub)
            elif k not in a:
                yield ("nuevo", sub)
            else:
                yield from diferencias(a[k], b[k], sub)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            yield ("largo", ruta)
        for x, y in zip(a, b):
            yield from diferencias(x, y, ruta + "[]")
    elif a != b:
        yield ("valor", ruta)


def esperada(tipo, clase, ruta):
    campo = ruta.rsplit(".", 1)[-1]
    if clase == "retirado" and campo in RETIRADOS:
        return True
    return tipo == "aislada" and clase == "valor" and ruta == ".limitations[].description"


def sin_elapsed(d):
    d = json.loads(json.dumps(d))
    d.pop("elapsed_seconds", None)
    if isinstance(d.get("summary"), dict):
        d["summary"].pop("elapsed_seconds", None)
    return d


def main():
    cliente = TestClient(app)
    nuevas = {}
    for tipo, ruta in RUTAS.items():
        archivo = json.loads((E / f"{tipo}.zapata.json").read_text(encoding="utf-8"))
        peticion = archivo.get("peticion", archivo)
        if tipo == "aislada":
            peticion.pop("weights", None)
        anterior = json.loads((E / f"{tipo}.respuesta.json").read_text(encoding="utf-8"))
        r = cliente.post(ruta, json=peticion)
        assert r.status_code == 200, (tipo, r.text[:300])
        actual = r.json()
        difs = list(diferencias(sin_elapsed(anterior), sin_elapsed(actual)))
        inesperadas = [d for d in difs if not esperada(tipo, *d)]
        print(f"{tipo}: {len(difs)} diferencias, {len(inesperadas)} inesperadas")
        for d in difs:
            print("   ", d)
        if inesperadas:
            raise SystemExit(f"DETENIDO: {tipo} tiene diferencias no aprobadas")
        actual["elapsed_seconds"] = anterior.get("elapsed_seconds", actual.get("elapsed_seconds"))
        if isinstance(actual.get("summary"), dict) and isinstance(anterior.get("summary"), dict) \
                and "elapsed_seconds" in anterior["summary"]:
            actual["summary"]["elapsed_seconds"] = anterior["summary"]["elapsed_seconds"]
        if "elapsed_seconds" not in anterior:
            actual.pop("elapsed_seconds", None)
        nuevas[tipo] = (archivo, actual)

    # Las referencias están guardadas con CRLF (`git ls-files --eol`): se conserva.
    for tipo, (archivo, actual) in nuevas.items():
        (E / f"{tipo}.respuesta.json").write_text(
            json.dumps(actual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")
        if tipo == "aislada":
            (E / f"{tipo}.zapata.json").write_text(
                json.dumps(archivo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")
    print("referencias regeneradas")


if __name__ == "__main__":
    main()
