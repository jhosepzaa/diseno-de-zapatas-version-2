import sys, json, copy, runpy
sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")
S = "docs/analisis/oviedo_ej02"
import engine.optimization.combined_generator as cg
capt = []
orig = cg.solve_combined_footing
def espia(*a, **k):
    r = orig(*a, **k); capt.append(r); return r
cg.solve_combined_footing = espia
IDS = ("contact_pressure", "shear_longitudinal", "punching_C1", "punching_C2", "transverse_strip_C1", "transverse_strip_C2", "shear_transverse")
if __name__ == "__main__":
    base = runpy.run_path(f"{S}/oviedo.py", run_name="lib")["PET"]
    from fastapi.testclient import TestClient
    from api.server import app
    cli = TestClient(app)
    for L, B in ((7.0, 2.6), (7.05, 2.6)):
        for h in (0.65, 0.70, 0.75, 0.80):
            capt.clear()
            p = copy.deepcopy(base)
            p["search"].update(length_min_m=L, length_max_m=L, length_step_m=0.05, width_min_m=B, width_max_m=B,
                               width_step_m=0.05, h_min_m=h, h_max_m=h, h_step_m=0.05, auto_ranges=False)
            cli.post("/api/design-combined", json=p)
            r = capt[-1]
            fila = []
            for e in r.trace.entries:
                if e.id in IDS:
                    fila.append(f"{e.id}={e.status.value}({e.result_value:.3g})")
            print(f"L={L} B={B} h={h}: {r.overall_status.value} | " + "  ".join(fila))
