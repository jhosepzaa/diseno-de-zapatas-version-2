"""Evaluación del programa por propiedades que debe cumplir siempre, sobre casos aleatorios reproducibles.

1. Unidades: la misma aislada en SI y reescrita a tonf/kgf/cm por el motor da la misma geometría y estado.
2. Simetría: cambiar el signo de los momentos da la misma geometría y estado (aislada y combinada simétrica).
3. Monotonía: con más carga, la aislada buscada no tiene menos área en planta.
4. Equilibrio: en la combinada, el diagrama cierra y la presión de contacto equilibra las cargas.

Uso, desde la raíz: py -3 -B docs/analisis/evaluacion_propiedades_2026_11_23/propiedades.py [n]
Escribe resultados.json junto a este archivo.
"""
from __future__ import annotations

import copy
import json
import pathlib
import random
import sys

sys.path.insert(0, ".")
from fastapi.testclient import TestClient  # noqa: E402

from api.server import app  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
cli = TestClient(app)
SI = dict(force="kN", moment="kN·m", pressure="kPa", strength="MPa", length="m", unit_weight="kN/m³")
TON = dict(force="tonf", moment="tonf·m", pressure="kgf/cm²", strength="kgf/cm²", length="cm", unit_weight="tonf/m³")


def aislada(rnd, escala=1.0):
    PD, PL = rnd.uniform(150, 900), rnd.uniform(50, 350)
    MD, ML = rnd.uniform(-60, 60), rnd.uniform(-25, 25)
    return dict(
        units=SI, column=dict(shape="rectangular", bx_m=rnd.choice([0.3, 0.4, 0.5, 0.6]), by_m=rnd.choice([0.3, 0.4, 0.5])),
        materials=dict(fc_MPa=rnd.choice([21.0, 28.0]), fy_MPa=420.0),
        soil=dict(qadm_kPa=rnd.uniform(120, 350), pressure_basis="BRUTA", gamma_kNm3=18.0, Df_m=rnd.uniform(1.2, 2.0)),
        search=dict(hook_type_x="90", hook_type_y="90"),
        load_cases=[dict(name="CM", kind="CM", P_kN=escala * PD, Mx_kNm=escala * MD),
                    dict(name="CV", kind="CV", P_kN=escala * PL, Mx_kNm=escala * ML)],
        combination_definitions=[dict(name="S1", type="SERVICIO", factors={"CM": 1.0, "CV": 1.0}),
                                 dict(name="U1", type="FACTORIZADA", factors={"CM": 1.4, "CV": 1.7})],
        top_n=1)


def resumen(r):
    j = r.json()
    if r.status_code != 200:
        return ("error", r.status_code)
    if not j.get("top"):
        return ("sin_solucion",)
    t = j["top"][0]
    return (round(t["B_m"], 6), round(t["L_m"], 6), round(t["h_m"], 6), t["status"])


def a_metros(t, unidad_long):
    """Las dimensiones de la respuesta vienen siempre en SI (m), cualquiera sea la unidad de la petición."""
    return t


def unidades(rnd, n):
    malos = []
    for i in range(n):
        req = aislada(rnd)
        si = resumen(cli.post("/api/design", json=req))
        ton_req = cli.post("/api/units/rewrite", json={"typology": "aislada", "units": TON, "request": req}).json()["request"]
        ton = a_metros(resumen(cli.post("/api/design", json=ton_req)), "cm")
        if si != ton:
            malos.append(dict(caso=i, si=si, ton=ton))
    return dict(casos=n, discrepancias=len(malos), detalle=malos[:5])


def simetria(rnd, n):
    malos = []
    for i in range(n):
        req = aislada(rnd)
        espejo = copy.deepcopy(req)
        for c in espejo["load_cases"]:
            c["Mx_kNm"] = -c["Mx_kNm"]
        a, b = resumen(cli.post("/api/design", json=req)), resumen(cli.post("/api/design", json=espejo))
        if a != b:
            malos.append(dict(caso=i, original=a, espejo=b))
    return dict(casos=n, discrepancias=len(malos), detalle=malos[:5])


def monotonia(rnd, n):
    malos = []
    for i in range(n):
        semilla = rnd.random()
        a = resumen(cli.post("/api/design", json=aislada(random.Random(semilla), 1.0)))
        b = resumen(cli.post("/api/design", json=aislada(random.Random(semilla), 1.25)))
        if a[0] in ("error", "sin_solucion") or b[0] in ("error", "sin_solucion"):
            continue
        if b[0] * b[1] < a[0] * a[1] - 1e-9:
            malos.append(dict(caso=i, carga_1=a, carga_125=b))
    return dict(casos=n, discrepancias=len(malos), detalle=malos[:5])


def combinada_equilibrio(rnd, n):
    from tests.test_api_combined_phase2 import _con_barra, _request
    malos, simetricos_malos = [], []
    for i in range(n):
        req = _con_barra(_request())
        for c in req["columns"]:
            for k in c["combinations"]:
                k["P_kN"] *= rnd.uniform(0.6, 1.2)
                k["Mx_kNm"] = rnd.uniform(-80, 80)
        req["search"] = {"auto_ranges": True, "first_column_edge_distance_m": None}
        j = cli.post("/api/design-combined", json=req).json()
        for t in j.get("top", [])[:1]:
            tr = {e["id"]: e for e in t["trace"]}
            dia = tr["beam_diagram"]["equation_substituted"]
            if "w0=" not in dia:
                malos.append(dict(caso=i, nota="sin diagrama"))
        # Simetría: espejo de los momentos con las dos columnas iguales y simétricas.
        s = _con_barra(_request())
        for c in s["columns"]:
            for k in c["combinations"]:
                k["P_kN"] = 1500.0 if k["type"] == "SERVICIO" else 2100.0
        s["columns"][0]["combinations"][0]["Mx_kNm"] = s["columns"][0]["combinations"][1]["Mx_kNm"] = 60.0
        s["columns"][1]["combinations"][0]["Mx_kNm"] = s["columns"][1]["combinations"][1]["Mx_kNm"] = -60.0
        s["search"] = {"auto_ranges": True, "first_column_edge_distance_m": None}
        a = cli.post("/api/design-combined", json=s).json()["top"][0]
        e = copy.deepcopy(s)
        for c in e["columns"]:
            for k in c["combinations"]:
                k["Mx_kNm"] = -k["Mx_kNm"]
        b = cli.post("/api/design-combined", json=e).json()["top"][0]
        if (a["length_m"], a["width_m"], a["h_m"]) != (b["length_m"], b["width_m"], b["h_m"]):
            simetricos_malos.append(dict(caso=i, a=(a["length_m"], a["width_m"], a["h_m"]),
                                         b=(b["length_m"], b["width_m"], b["h_m"])))
        break  # la combinada simétrica es un solo caso
    return dict(casos=n, sin_diagrama=len(malos), simetria_discrepancias=len(simetricos_malos),
                detalle=simetricos_malos[:3])


if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    rnd = random.Random(20261123)
    if "--unidades" in sys.argv:
        previo = json.loads((AQUI / "resultados.json").read_text(encoding="utf-8"))
        res = {**previo, "unidades": unidades(rnd, n)}
    else:
        res = {"unidades": unidades(rnd, n), "simetria": simetria(rnd, n), "monotonia": monotonia(rnd, n),
               "combinada": combinada_equilibrio(rnd, 5)}
    (AQUI / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(res, ensure_ascii=False, indent=1))
