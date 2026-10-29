import sys, json, copy, runpy
sys.path.insert(0, "."); sys.stdout.reconfigure(encoding="utf-8")
S = "docs/analisis/oviedo_ej02"
import engine.optimization.combined_generator as cg
capt = []
orig = cg.solve_combined_footing
def espia(*a, **k):
    r = orig(*a, **k); capt.append(r); return r
cg.solve_combined_footing = espia
if __name__ == "__main__":
    base = runpy.run_path(f"{S}/oviedo.py", run_name="lib")["PET"]
    p = copy.deepcopy(base)
    p["search"].update(length_min_m=7.0, length_max_m=7.0, length_step_m=0.1, width_min_m=2.6, width_max_m=2.6,
                       width_step_m=0.1, h_min_m=0.65, h_max_m=0.65, h_step_m=0.05, auto_ranges=False)
    from fastapi.testclient import TestClient
    from api.server import app
    TestClient(app).post("/api/design-combined", json=p)
    r = capt[-1]
    for e in r.trace.entries:
        if e.status.value in ("FAIL",) or e.id.startswith("punching") or e.id in ("contact_pressure", "shear_longitudinal"):
            print(f"[{e.status.value}] ({e.scope}, {e.id}) = {e.result_value:.4g} {e.result_unit} | {e.code_reference}")
            print("    ", e.equation_substituted[:500])
            if e.hypotheses: print("     hip:", e.hypotheses[0][:300])
