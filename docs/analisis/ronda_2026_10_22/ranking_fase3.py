"""Efecto de la fase 3 sobre el RANKING de la combinada (ronda del 2026-10-22).

D-1c suma acero transversal y puede descartar geometrías (desarrollo, separación); la masa de
acero entra en la puntuación. Este script se corre DOS veces —con el código anterior, en un
worktree de la etiqueta `pre-correcciones-2026-10-22`, y con el actual— y escribe un JSON
por corrida; `--comparar` cruza los dos por GEOMETRÍA (los ids COMB-xxx se reasignan si
cambia qué geometrías se aceptan).

Uso:
    py -3 -B ranking_fase3.py <raíz del código> <salida.json>
    py -3 -B ranking_fase3.py --comparar <antes.json> <despues.json>
"""
from __future__ import annotations

import copy
import json
import sys


def peticiones(raiz_datos):
    """Las búsquedas con muchas alternativas: el fixture de la interfaz (rangos automáticos)
    y el ejemplo con una tercera columna a 8 m."""
    with open(f"{raiz_datos}/ui/src/test/fixtures/combinada.json", encoding="utf-8") as f:
        fixture = json.load(f)["peticion"]
    with open(f"{raiz_datos}/docs/contratos/ejemplos/combinada.zapata.json", encoding="utf-8") as f:
        tres = copy.deepcopy(json.load(f)["peticion"])
    tres["search"]["auto_ranges"] = True
    for k in ("length_min_m", "length_max_m", "width_min_m", "width_max_m"):
        tres["search"][k] = None
    c3 = copy.deepcopy(tres["columns"][1])
    c3["label"] = "C3"
    c3["distance_from_first_m"] = 8.0
    tres["columns"][1]["distance_from_first_m"] = 5.0
    tres["columns"].append(c3)
    return {"fixture_auto": fixture, "tres_columnas_0_5_8": tres}


def correr(raiz, salida, raiz_datos):
    sys.path.insert(0, raiz)
    from fastapi.testclient import TestClient

    from api.server import app

    c = TestClient(app)
    out = {}
    for nombre, p in peticiones(raiz_datos).items():
        d = c.post("/api/design-combined", json=p).json()
        out[nombre] = {
            "evaluadas": d["evaluated_count"], "aceptadas": d["accepted_count"],
            "descartadas": d["discarded_count"],
            "orden": [[x["length_m"], x["width_m"], x["h_m"], x["status"], round(x["steel_mass_kg"], 3),
                       round(x["score"], 6)] for x in d["comparison"]],
            "top": [[a["length_m"], a["width_m"], a["h_m"]] for a in d["top"]],
        }
    with open(salida, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1)


def comparar(antes, despues):
    a = json.load(open(antes, encoding="utf-8"))
    b = json.load(open(despues, encoding="utf-8"))
    for nombre in a:
        x, y = a[nombre], b[nombre]
        print(f"\n=== {nombre}")
        print(f"  evaluadas {x['evaluadas']} → {y['evaluadas']} · aceptadas {x['aceptadas']} → {y['aceptadas']} · "
              f"descartadas {x['descartadas']} → {y['descartadas']}")
        ga = {tuple(r[:3]): r for r in x["orden"]}
        gb = {tuple(r[:3]): r for r in y["orden"]}
        print(f"  geometrías que dejan de aceptarse: {sorted(set(ga) - set(gb))}")
        print(f"  geometrías nuevas: {sorted(set(gb) - set(ga))}")
        print(f"  recomendada (top 1): {x['top'][0]} → {y['top'][0]}")
        print(f"  Top-5: {x['top']}")
        print(f"      → {y['top']}")
        cambia_estado = [g for g in set(ga) & set(gb) if ga[g][3] != gb[g][3]]
        print(f"  estados que cambian: {cambia_estado}")
        incr = [100 * (gb[g][4] / ga[g][4] - 1) for g in set(ga) & set(gb) if ga[g][4]]
        if incr:
            print(f"  aumento de acero: mín {min(incr):+.1f} % · máx {max(incr):+.1f} %")
        pos = {g: i for i, g in enumerate(tuple(r[:3]) for r in x["orden"])}
        movidas = sum(1 for i, r in enumerate(y["orden"]) if pos.get(tuple(r[:3])) != i)
        print(f"  geometrías que cambian de posición en el orden: {movidas} de {len(y['orden'])}")


if __name__ == "__main__":
    if sys.argv[1] == "--comparar":
        comparar(sys.argv[2], sys.argv[3])
    else:
        correr(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else sys.argv[1])
