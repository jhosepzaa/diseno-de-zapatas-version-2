"""Impacto de la fase 3 en las respuestas de la API (ronda del 2026-10-22).

Compara la respuesta ACTUAL a las tres peticiones de ejemplo de `docs/contratos/ejemplos/`
contra la referencia `*.respuesta.json` de esa misma carpeta, que no se regenera. En la
combinada, D-1c suma acero y la masa entra en la puntuación: se mide si cambian las
aceptadas, su orden, los estados, la masa y la recomendada.

Uso, desde la raíz del repositorio:
    PYTHONIOENCODING=utf-8 py -3 -B docs/analisis/ronda_2026_10_22/diff_api_fase3.py
"""
from __future__ import annotations

import json
import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from api.server import app

RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined", "conectada": "/api/design-connected"}


def main():
    c = TestClient(app)
    for tipo, ruta in RUTAS.items():
        with open(f"docs/contratos/ejemplos/{tipo}.zapata.json", encoding="utf-8") as f:
            peticion = json.load(f)["peticion"]
        with open(f"docs/contratos/ejemplos/{tipo}.respuesta.json", encoding="utf-8") as f:
            antes = json.load(f)
        ahora = c.post(ruta, json=peticion).json()
        print(f"\n=== {tipo}")
        if tipo == "combinada":
            fa = {x["id"]: x for x in antes["comparison"]}
            fb = {x["id"]: x for x in ahora["comparison"]}
            print(f"  aceptadas: {len(fa)} → {len(fb)} · mismas ids: {set(fa) == set(fb)}")
            print(f"  orden: {[x['id'] for x in antes['comparison']]}")
            print(f"      → {[x['id'] for x in ahora['comparison']]}")
            print(f"  recomendada: {antes['top'][0]['id']} → {ahora['top'][0]['id']}")
            print(f"  estados iguales: {all(fa[i]['status'] == fb[i]['status'] for i in fa if i in fb)}")
            for i in [x["id"] for x in ahora["comparison"]]:
                a, b = fa.get(i), fb[i]
                if a:
                    print(f"    {i}: {b['length_m']}×{b['width_m']}×{b['h_m']} · acero {a['steel_mass_kg']:.1f} → "
                          f"{b['steel_mass_kg']:.1f} kg ({100 * (b['steel_mass_kg'] / a['steel_mass_kg'] - 1):+.1f} %) · "
                          f"puntuación {a['score']:.4f} → {b['score']:.4f} · {b['status']}")
            print(f"  descartadas: {antes['discarded_count']} → {ahora['discarded_count']}")
        else:
            claves = ("top", "accepted", "comparison", "table")
            for k in claves:
                if k in antes:
                    ids_a = [x.get("id") for x in antes[k]]
                    ids_b = [x.get("id") for x in ahora.get(k, [])]
                    print(f"  {k}: mismas alternativas y orden: {ids_a == ids_b}")
            estado = "overall_status"
            if estado in antes:
                print(f"  {estado}: {antes[estado]} → {ahora[estado]}")


if __name__ == "__main__":
    main()
