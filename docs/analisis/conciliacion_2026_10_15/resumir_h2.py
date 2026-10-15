"""Cruce de las 55 entradas idénticas: criterio histórico, actual y reconstrucción."""
import csv
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
old = json.loads((OUT / "h2_b39b320.json").read_text(encoding="utf-8"))
now = json.loads((OUT / "h2_actual.json").read_text(encoding="utf-8"))
assert len(old["calls"]) == len(now["calls"]) == 55
rows = []
for a, b in zip(old["calls"], now["calls"]):
    assert a["case"] == b["case"] and a["inputs"] == b["inputs"]
    assert abs(a["reconstructed_ratio"] - b["engine_ratio"]) < 1e-12
    i = b["inputs"]
    rows.append({"case": b["case"], "call": b["call"], "position": b["section"]["position"],
                 "P_column_kN": i["P_u_column_kN"], "P_field_kN": i.get("field_P_u_kN") or i["P_u_column_kN"],
                 "B_m": i["B_m"], "L_m": i["L_m"], "d_m": i["d_m"],
                 "bo_m": b["section"]["bo_m"], "Vu_kN": b["Vu_kN"],
                 "phi_Vc_kN": b["phi_Vc_kN"],
                 "M_col_x_kNm": b["M_column_kNm"][0], "M_col_y_kNm": b["M_column_kNm"][1],
                 "g_x_m": b["g_m"][0], "g_y_m": b["g_m"][1],
                 "M_S_x_kNm": b["M_about_centroid_kNm"][0], "M_S_y_kNm": b["M_about_centroid_kNm"][1],
                 "ratio_historical": a["engine_ratio"], "ratio_current": b["engine_ratio"],
                 "status_historical": a["engine_status"], "status_current": b["engine_status"],
                 "global_status_current": now["cases"][b["case"]]["overall_status"]})
with (OUT / "h2_comparacion.csv").open("w", encoding="utf-8", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
    writer.writeheader(); writer.writerows(rows)
summary = {"calls": len(rows), "identical_inputs": True,
           "changed_at_5e_minus_4": sum(abs(r["ratio_historical"]-r["ratio_current"]) >= 5e-4 for r in rows),
           "max_current_reconstruction_error": max(abs(r["engine_ratio"]-r["reconstructed_ratio"]) for r in now["calls"]),
           "punching_status_changes": [r for r in rows if r["status_historical"] != r["status_current"]],
           "cases_rejected_before_punching": {name: case for name, case in now["cases"].items() if "error" in case}}
(OUT / "h2_resumen.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
print(summary["calls"], "entradas iguales;", summary["changed_at_5e_minus_4"], "ratios cambian;",
      len(summary["punching_status_changes"]), "transiciones locales PASS/FAIL.")
