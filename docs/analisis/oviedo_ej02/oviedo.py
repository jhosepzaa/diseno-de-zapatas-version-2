"""Oviedo, Ejemplo 02 (Fig. 10.15): zapata combinada de lindero. Contraste con el motor."""
import sys, json, copy, runpy, time
sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")

g = runpy.run_path("docs/analisis/aragon_ejemplos/generar_y_evaluar.py", run_name="lib")
casos, suelo = g["casos"], g["suelo"]

PET = copy.deepcopy(g["COMBINADA"])
PET["project_name"] = "Oviedo Ej. 02 — zapata combinada"
PET["columns"] = [
    {"label": "C1", "shape": "rectangular", "bx_m": 0.50, "by_m": 0.35, "distance_from_first_m": 0,
     "transverse_offset_m": 0, "combinations": [], "load_cases": casos([90, 0, 0], [25, 0, 0], [0, 0, 0], [0, 0, 0])},
    {"label": "C2", "shape": "rectangular", "bx_m": 0.80, "by_m": 0.35, "distance_from_first_m": 5.15,
     "transverse_offset_m": 0, "combinations": [], "load_cases": casos([160, 0, 0], [40, 0, 0], [0, 0, 0], [0, 0, 0])},
]
PET["soil"] = suelo(2.0, 1.2, "Oviedo Ej. 02: σt = 2,00 kg/cm² a Df = 1,20 m, γs = 1,80 t/m³; s/c 200 kg/m² no tiene campo en el motor.")
PET["soil"]["allow_temporary_increase_30pct"] = False
PET["top_cover"] = g["TAPA_COMBINADA"]
PET["search"].update(first_column_edge_distance_m=0.25, auto_ranges=True)


def correr(cli, p, titulo):
    t = time.time(); r = cli.post("/api/design-combined", json=p); j = r.json()
    print(f"\n== {titulo}: http {r.status_code}, {time.time()-t:.1f} s")
    if r.status_code != 200:
        print(json.dumps(j, ensure_ascii=False)[:800]); return j
    print("evaluadas", j.get("evaluated_count"), "aceptadas", len(j.get("top", [])), "| nota:", (j.get("search_note") or "")[:300])
    for a in j.get("top", [])[:5]:
        print("  ", a["id"], "L", a["length_m"], "B", a["width_m"], "h", a["h_m"], a.get("status_label"), "V", a.get("concrete_volume_m3"))
    for d in j.get("discard_groups", j.get("discards", []))[:8]:
        print("   descarte:", json.dumps(d, ensure_ascii=False)[:300])
    return j


if __name__ == "__main__":
    from fastapi.testclient import TestClient
    from api.server import app
    cli = TestClient(app)
    j = correr(cli, PET, "búsqueda automática")
    json.dump(j, open(sys.argv[1] if len(sys.argv) > 1 else "oviedo_auto.json", "w", encoding="utf-8"), ensure_ascii=False)
    libro = copy.deepcopy(PET)
    libro["search"] = {"length_min_m": 7.0, "length_max_m": 7.0, "length_step_m": 0.1,
                       "width_min_m": 2.6, "width_max_m": 2.6, "width_step_m": 0.1,
                       "h_min_m": 0.65, "h_max_m": 0.65, "h_step_m": 0.05,
                       "first_column_edge_distance_m": 0.25, "longitudinal_direction": "X", "auto_ranges": False}
    k = correr(cli, libro, "geometría del libro 7,00 × 2,60 × 0,65")
    json.dump(k, open("oviedo_libro.json", "w", encoding="utf-8"), ensure_ascii=False)
