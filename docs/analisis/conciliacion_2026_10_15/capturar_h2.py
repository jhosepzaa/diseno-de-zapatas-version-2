"""Instrumentación reproducible de H2. No cambia fuentes ni baselines.

--root permite ejecutar exactamente los mismos cálculos sobre un archivo Git
exportado. La integración del contacto y las capacidades son las del motor;
se reconstruye de forma independiente el traslado de momentos del cuerpo libre.
"""
import argparse
from enum import Enum
import json
from pathlib import Path
import sys

OUT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument("--root", type=Path, default=OUT.parents[2])
parser.add_argument("--label", required=True)
args = parser.parse_args()
root = args.root.resolve()
sys.path.insert(0, str(root))
sys.path.insert(0, str(root / "docs/practica"))

from engine.foundation import depth_solver, combined_solver
from engine.foundation.punching_shear import check_punching_shear
from engine.foundation.critical_section import build_critical_section
from engine.foundation.punching_moment_transfer import check_punching_with_moment_transfer
from engine.foundation.unilateral_contact import solve_unilateral_contact

rows = []
context = {"name": None}
case_results = {}


def capture(**kw):
    result = check_punching_shear(**kw)
    row = {"case": context["name"], "call": len(rows),
           "inputs": {k: v if isinstance(v, (str, int, float, bool, type(None))) else type(v).__name__
                      for k, v in kw.items()},
           "Vu_kN": result.Vu_kN, "Vc_kN": result.Vc_kN, "phi": result.phi,
           "phi_Vc_kN": result.phi_Vc_kN, "direct_ratio": result.ratio,
           "engine_ratio": result.moment_transfer.ratio if result.moment_transfer else result.ratio,
           "engine_status": result.status.value, "engine_equation": result.equation_substituted,
           "capacity_reference": result.code_reference}
    try:
        B, L, d = kw["B_m"], kw["L_m"], kw["d_m"]
        cx, cy = kw.get("offset_x_m", 0), kw.get("offset_y_m", 0)
        section = build_critical_section(B, L, kw["bx_m"], kw["by_m"], d, cx, cy)
        field = solve_unilateral_contact(kw.get("field_P_u_kN") or kw["P_u_column_kN"], B, L,
                                        kw.get("ex_m", 0), kw.get("ey_m", 0))
        force, jx, jy = field.resultants_over_rectangle(section.x_lo_m, section.x_hi_m,
                                                       section.y_lo_m, section.y_hi_m)
        sx, sy = section.axis_x.centroid_m, section.axis_y.centroid_m
        mx, my = kw.get("Mux_kNm", 0), kw.get("Muy_kNm", 0)
        p = kw["P_u_column_kN"]
        mc = [mx - (jx - cx * force), my - (jy - cy * force)]
        ms = [mx + p * (cx - sx) - (jx - sx * force),
              my + p * (cy - sy) - (jy - sy * force)]
        g = [sx - cx, sy - cy]
        figure = [mc[0] - (p-force) * g[0], mc[1] - (p-force) * g[1]]
        assert max(abs(a-b) for a, b in zip(ms, figure)) < 1e-8
        transfer = check_punching_with_moment_transfer(
            Vu_kN=result.Vu_kN, Mux_kNm=ms[0], Muy_kNm=ms[1],
            bx_m=kw["bx_m"], by_m=kw["by_m"], d_m=d, Vc_kN=result.Vc_kN,
            phi=result.phi, section=section)
        row.update(section=section.model_dump(mode="json"), field=field.model_dump(mode="json"),
                   soil_force_kN=force, soil_first_moments_kNm=[jx, jy],
                   g_m=g, M_column_kNm=[mx, my], M_about_column_kNm=mc,
                   M_about_centroid_kNm=ms, figure_M_C_minus_Vnet_g_kNm=figure,
                   reconstructed_ratio=transfer.ratio, reconstructed_status=transfer.status.value,
                   stress_equation=transfer.equation_substituted,
                   transfer=transfer.model_dump(mode="json"))
    except Exception as error:
        row["reconstruction_error"] = f"{type(error).__name__}: {error}"
    rows.append(row)
    return result


def run(name, calculate):
    context["name"] = name
    try:
        result = calculate()
        if result is not None:
            case_results[name] = {"overall_status": result.overall_status.value,
                                  "discard_reasons": list(getattr(result, "discard_reasons", []))}
    except Exception as error:
        case_results[name] = {"error": f"{type(error).__name__}: {error}"}


if __name__ == "__main__":
    from tests.freeze import test_freeze_connected as fc, test_freeze_isolated as fi
    from tests.freeze.cases import CASES, COMBINED_CASES, CONNECTED_CASES
    from e2_traza import resolver
    depth_solver.check_punching_shear = capture
    combined_solver.check_punching_shear = capture
    for case in CASES:
        run("aislada/" + case.name, lambda case=case: fi._evaluate(case))
    for case in COMBINED_CASES:
        run("combinada/" + case.name, lambda case=case: fi._solve_combined(case))
    for case in CONNECTED_CASES:
        run("conectada/" + case.name, lambda case=case: fc._solve(case))
    run("practica/Wight_15-5_h36in", lambda: resolver(3, 480, 720))
    run("practica/Wight_15-5_h40in", lambda: resolver(40/12, 480, 720))
    output = {"root": str(root), "label": args.label, "cases": case_results, "calls": rows,
              "method": "M_S=M_col+P(C-S)-(J-SF)=M_C-(P-F)g; capacidades y contacto compartidos"}
    (OUT / f"h2_{args.label}.json").write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    errors = sum("reconstruction_error" in row for row in rows)
    print(args.label, len(rows), "llamadas;", errors, "fuera de reconstrucción")
    assert errors == 0
