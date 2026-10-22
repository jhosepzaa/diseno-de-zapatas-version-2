"""D-3 y D-4 — entradas que el motor no rechaza: EVIDENCIA, sin modificar nada.

Análisis de la ronda del 2026-10-22 (`docs/decisiones_ronda_2026_10_22.md`).

D-3: columnas de la combinada desordenadas, encimadas o coincidentes.
D-4 (R1): carga vertical nula en las tres tipologías, por los tres caminos de entrada.

Uso, desde la raíz del repositorio:
    PYTHONIOENCODING=utf-8 py -3 -B docs/analisis/ronda_2026_10_22/d3_d4_entradas.py
"""
from __future__ import annotations

import copy
import json
import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient

from api.server import app

cliente = TestClient(app)
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined", "conectada": "/api/design-connected"}
CAMPOS = ("P_kN", "Mx_kNm", "My_kNm", "Hx_kN", "Hy_kN")


def ejemplo(tipo):
    return copy.deepcopy(json.load(open(f"docs/contratos/ejemplos/{tipo}.zapata.json", encoding="utf-8"))["peticion"])


def fixture(tipo):
    return copy.deepcopy(json.load(open(f"ui/src/test/fixtures/{tipo}.json", encoding="utf-8"))["peticion"])


def resumen(r):
    d = r.json()
    if r.status_code != 200:
        return f"{r.status_code} {json.dumps(d, ensure_ascii=False)[:150]}"
    claves = ("evaluated_count", "accepted_count", "discarded_count", "unresolved_count", "rejected_count")
    datos = {k: d[k] for k in claves if k in d}
    extra = ""
    if d.get("rejections_by_reason"):
        extra += f" · motivos {d['rejections_by_reason']}"
    if d.get("unresolved_groups"):
        extra += f" · sin resolver: «{d['unresolved_groups'][0]['reason']}»"
    if "summary" in d and isinstance(d["summary"], dict):
        datos = {k: d["summary"].get(k) for k in ("evaluated", "accepted", "discarded") if k in d["summary"]}
    return f"200 {datos}{extra}"


def main():
    # ---------------------------------------------------------------------------------- D-3
    print("=== D-3 · columnas de la combinada (rangos automáticos, C3 = copia de C2)")


    def combinada_con(distancias):
        p = ejemplo("combinada")
        p["search"]["auto_ranges"] = True
        for k in ("length_min_m", "length_max_m", "width_min_m", "width_max_m"):
            p["search"][k] = None
        c3 = copy.deepcopy(p["columns"][1])
        c3["label"] = "C3"
        p["columns"].append(c3)
        for col, d in zip(p["columns"], distancias):
            col["distance_from_first_m"] = d
        return cliente.post(RUTAS["combinada"], json=p)


    for nombre, dist in (("ordenadas 0 / 5 / 8", [0, 5, 8]),
                         ("desordenadas 0 / 5 / 2", [0, 5, 2]),
                         ("misma geometría ordenada 0 / 2 / 5", [0, 2, 5]),
                         ("C3 encimada a C2: 0 / 5 / 5,3 (lados 0,50 m)", [0, 5, 5.3]),
                         ("C3 coincide con C2: 0 / 5 / 5", [0, 5, 5])):
        r = combinada_con(dist)
        d = r.json()
        top = d.get("top") or []
        print(f"  {nombre:45s} {resumen(r)}"
              + (f" · top {top[0]['id']} {top[0]['length_m']}×{top[0]['width_m']}×{top[0]['h_m']} {top[0]['status']}" if top else ""))

    a = combinada_con([0, 5, 2]).json()["comparison"]
    b = combinada_con([0, 2, 5]).json()["comparison"]
    geo = lambda filas: sorted((x["length_m"], x["width_m"], x["h_m"], x["status"]) for x in filas)
    print(f"  ¿0/5/2 y 0/2/5 dan el mismo conjunto de aceptadas? {geo(a) == geo(b)} ({len(a)} y {len(b)})")

    # ---------------------------------------------------------------------------------- D-4
    print("\n=== D-4 · carga vertical nula (P, M y H en cero)")


    def anular(p, tipo):
        cols = [p] if tipo == "aislada" else (p["columns"] if tipo == "combinada" else [p["exterior"], p["interior"]])
        for col in cols:
            for k in (col.get("combinations") or []) + (col.get("load_cases") or []):
                for f in CAMPOS:
                    if f in k:
                        k[f] = 0
        return p


    def por_casos(p, tipo):
        casos = [{"name": "CM", "kind": "CM", "P_kN": 0}, {"name": "CV", "kind": "CV", "P_kN": 0}]
        p["combination_definitions"] = [
            {"name": "S1", "type": "SERVICIO", "factors": {"CM": 1.0, "CV": 1.0}},
            {"name": "U1", "type": "FACTORIZADA", "factors": {"CM": 1.4, "CV": 1.7}},
        ]
        if tipo == "aislada":
            p["combinations"], p["load_cases"] = [], casos
        else:
            for col in (p["columns"] if tipo == "combinada" else [p["exterior"], p["interior"]]):
                col["combinations"], col["load_cases"] = [], copy.deepcopy(casos)
        return p


    for tipo in RUTAS:
        print(f"  {tipo}")
        print(f"     ejemplo, directo          {resumen(cliente.post(RUTAS[tipo], json=anular(ejemplo(tipo), tipo)))}")
        print(f"     ejemplo, por casos        {resumen(cliente.post(RUTAS[tipo], json=por_casos(ejemplo(tipo), tipo)))}")
        if tipo != "aislada":
            p = fixture(tipo)
            print(f"     fixture UI (auto={p['search'].get('auto_ranges')})   {resumen(cliente.post(RUTAS[tipo], json=anular(p, tipo)))}")


if __name__ == "__main__":  # la búsqueda de la conectada lanza procesos hijos
    main()
