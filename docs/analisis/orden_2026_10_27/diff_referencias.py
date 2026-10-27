"""Diff de las referencias de contrato tras retirar los pesos de optimización (2026-10-27).

Compara `docs/contratos/ejemplos/<tipo>.respuesta.json` con la respuesta actual de la API a
`<tipo>.zapata.json`. No escribe nada.

Uso, desde la raíz: py -3 -B docs/analisis/orden_2026_10_27/diff_referencias.py
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined", "conectada": "/api/design-connected"}
LISTAS = {"aislada": ("top", "table"), "combinada": ("top", "comparison"), "conectada": ("accepted", "comparison")}


def sin_puntuacion(o):
    if isinstance(o, dict):
        return {k: sin_puntuacion(v) for k, v in o.items() if k not in ("score", "score_breakdown")}
    if isinstance(o, list):
        return [sin_puntuacion(v) for v in o]
    return o


def main() -> None:
    from fastapi.testclient import TestClient

    from api.server import app

    ej = pathlib.Path("docs/contratos/ejemplos")
    for tipo, ruta in RUTAS.items():
        ant = json.loads((ej / f"{tipo}.respuesta.json").read_text(encoding="utf-8"))
        pet = json.loads((ej / f"{tipo}.zapata.json").read_text(encoding="utf-8"))["peticion"]
        act = TestClient(app).post(ruta, json=pet).json()
        for d in (ant, act):
            d.pop("elapsed_seconds", None)
            if isinstance(d.get("summary"), dict):
                d["summary"].pop("elapsed_seconds", None)
        principal, tabla = LISTAS[tipo]
        print(f"\n=== {tipo}")
        print("  recomendada:", ant[principal][0]["id"] if ant[principal] else None, "->",
              act[principal][0]["id"] if act[principal] else None)
        print("  orden del Top:", [a["id"] for a in ant[principal]], "->", [a["id"] for a in act[principal]])
        print("  tabla, mismas filas:", sorted(r["id"] for r in ant[tabla]) == sorted(r["id"] for r in act[tabla]))
        ids_a = {a["id"]: a for a in ant[principal]}
        mismos = [i for i in ids_a if i in {a["id"]: 1 for a in act[principal]}]
        cambian_datos = [i for i in mismos
                         if sin_puntuacion(ids_a[i]) != sin_puntuacion(next(a for a in act[principal] if a["id"] == i))]
        print("  alternativas presentes en los dos Top con datos distintos (sin contar puntuación):", cambian_datos or "ninguna")
        claves = sorted(k for k in set(ant) | set(act) if sin_puntuacion(ant.get(k)) != sin_puntuacion(act.get(k)))
        print("  claves de primer nivel que cambian además de la puntuación:", claves or "ninguna")
        print("  estados:", ant.get("overall_status"), "->", act.get("overall_status"))


if __name__ == "__main__":
    main()
