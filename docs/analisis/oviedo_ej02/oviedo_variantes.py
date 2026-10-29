import sys, json, copy, runpy
sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")
S = "docs/analisis/oviedo_ej02"
base = runpy.run_path(f"{S}/oviedo.py", run_name="lib")["PET"]

def var(nombre, f):
    p = copy.deepcopy(base); f(p); return nombre, p

VARIANTES = [
    var("tal cual (ejes a 5,15 m, C1 al lindero, qa bruta)", lambda p: None),
    var("distancia 4,50 m (la luz libre de la figura) en vez de 5,15 entre ejes",
        lambda p: p["columns"][1].update(distance_from_first_m=4.50)),
    var("posición de C1 la elige el programa (sin lindero)",
        lambda p: p["search"].update(first_column_edge_distance_m=None)),
    var("qa declarada como NETA", lambda p: p["soil"].update(pressure_basis="NETA")),
    var("columnas con bx y by intercambiados",
        lambda p: [c.update(bx_m=c["by_m"], by_m=c["bx_m"]) for c in p["columns"]]),
    var("cargas sin sismo: CM y CV solamente (igual)", lambda p: None),
]

if __name__ == "__main__":
    from fastapi.testclient import TestClient
    from api.server import app
    cli = TestClient(app)
    for nombre, p in VARIANTES[:5]:
        r = cli.post("/api/design-combined", json=p); j = r.json()
        if r.status_code != 200:
            print(nombre, "->", r.status_code, json.dumps(j, ensure_ascii=False)[:300]); continue
        top = j.get("top", [])
        a = top[0] if top else None
        print(f"{nombre}:\n   recomendada", (a["length_m"], a["width_m"], a["h_m"], a["status_label"],
              "pos C1 al borde", a.get("first_column_edge_distance_m")) if a else "ninguna", "| aceptadas", j.get("accepted_count", len(top)))
    # Detalle de la geometría del libro
    libro = json.load(open(f"{S}/oviedo_libro.json", encoding="utf-8"))
    for d in libro.get("discard_groups", []):
        print("\n--", d["category"], d.get("aspect"))
        for k in ("summary", "detail", "examples", "worst"):
            if d.get(k): print("  ", k, json.dumps(d[k], ensure_ascii=False)[:700])
