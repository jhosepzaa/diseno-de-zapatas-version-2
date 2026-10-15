"""Contrasta C1 con equilibrio independiente, memoria y referencias Git. Solo lectura.

Las memorias diagnósticas se escriben en tmp, incluso para geometrías rechazadas;
no pasan a ser alternativas aceptadas ni sustituyen las fuentes bibliográficas.
"""
import copy
import hashlib
import html
import json
from pathlib import Path
import subprocess
import sys

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "docs/practica"))
from docs.analisis.c1_cortante_longitudinal import comparar
from docs.analisis.h2_diff_freeze import cambios
from engine.reports.combined_report import render_combined_report_html
from tests.freeze.cases import COMBINED_CASES
from tests.freeze.test_freeze_isolated import _solve_combined
from tests.freeze.snapshot import round_sig
from tests.test_validacion_aragon_3_5_combinada import _geometria, _peticion
from e2_combinada_wight_15_5 import peticion
from e2_traza import resolver

BASE = "b39b320483903fe64b97ed0fee5ed6818dd97df3"


def from_git(path):
    return subprocess.check_output(["git", "show", BASE + ":" + path], cwd=ROOT)


def layout_for(payload):
    from api import schemas, mapping
    from engine.domain.column import Column
    from engine.optimization.combined_generator import ColumnSpec, build_layout
    from engine.units.unit_registry import length_to_m
    req = schemas.CombinedDesignRequest(**payload)
    u, s = req.units, req.search
    columns = [ColumnSpec(label=c.label,
                          column=Column(shape=c.shape, bx_m=length_to_m(c.bx_m, u.length),
                                        by_m=length_to_m(c.by_m, u.length)),
                          distance_from_first_m=length_to_m(c.distance_from_first_m, u.length),
                          loads=mapping.build_loads(c.combinations, u, c.load_cases, req.combination_definitions))
               for c in req.columns]
    return build_layout(columns, length_to_m(s.length_min_m, u.length),
                        length_to_m(s.width_min_m, u.length),
                        length_to_m(s.first_column_edge_distance_m, u.length), "X")


def examine(name, layout, result):
    data = comparar(layout, result)
    document = render_combined_report_html(result, "DIAGNÓSTICO " + name)
    entry = result.trace.by_id("shear_longitudinal")
    assert html.escape(entry.equation_substituted) in document
    assert "Secciones críticas C1 (ver traza)" in document
    assert "<td>en la cara de la columna</td>" not in document
    for punching in result.punching:
        assert f">{punching.governing_ratio:.3f}</td>" in document
    destination = ROOT / "tmp/conciliacion_2026_10_15/memorias"
    destination.mkdir(parents=True, exist_ok=True)
    (destination / (name + ".html")).write_text(document, encoding="utf-8")
    data.update(B_m=result.B_m, L_m=result.L_m, h_m=result.h_m,
                trace_equation=entry.equation_substituted, trace_hypotheses=entry.hypotheses,
                trace_value=entry.result_value, trace_combo=entry.governing_combo,
                punching_ratios=[p.governing_ratio for p in result.punching],
                report_equation_identical=True, report_punching_values_identical=True,
                report_sha256=hashlib.sha256(document.encode()).hexdigest())
    return data


if __name__ == "__main__":
    output = {"base_commit": BASE, "cases": {}}
    for case in COMBINED_CASES:
        output["cases"][case.name] = examine(case.name, case.layout, _solve_combined(case))
    for inches in (36, 40):
        payload = peticion(inches/12, 480, 720)
        output["cases"][f"Wight_{inches}in"] = examine(f"Wight_{inches}in", layout_for(payload), resolver(inches/12, 480, 720))
    payload = _peticion((7.2, 7.2), (4.2, 4.2), (.75, .75))
    output["cases"]["Aragon_3_5"] = examine("Aragon_3_5", layout_for(payload), _geometria(7.2, 4.2, .75))

    dossier_bytes = (ROOT / "docs/analisis/h2_diff_freeze.json").read_bytes()
    assert hashlib.sha256(dossier_bytes).hexdigest() == "4b1cc58ac626703b201b58060b907be6381f8cb82ccd148ed707c33b29a81bd6"
    dossier = json.loads(dossier_bytes)
    audit = {"c1_keys": [], "h2_keys": 0, "files": {}}
    for filename in ("baseline.json", "baseline_connected.json"):
        path = "tests/freeze/" + filename
        old = json.loads(from_git(path))
        current_bytes = (ROOT / path).read_bytes()
        current = json.loads(current_bytes)
        assert old.keys() == current.keys()
        after_c1 = copy.deepcopy(old)
        if filename == "baseline.json":
            for case in COMBINED_CASES:
                independent = output["cases"][case.name]
                for key in ("shear_longitudinal.Vu_kN", "shear_longitudinal.ratio", "traza[shear_longitudinal].result_value"):
                    value = current[case.name]["numeros"][key]
                    expected = independent["ratio_actual"] if key.endswith(".ratio") else independent["Vu_actual_kN"]
                    # Comparar EXACTAMENTE con las 9 cifras del serializador
                    # vigente, sin modificar tolerancias ni archivos de freeze.
                    assert value == round_sig(expected)
                    after_c1[case.name]["numeros"][key] = value
                    audit["c1_keys"].append({"case": case.name, "key": key,
                                             "before": old[case.name]["numeros"][key], "after": value})
        diff = {case: list(cambios(after_c1[case], current[case])) for case in current}
        diff = {case: values for case, values in diff.items() if values}
        assert diff == dossier["archivos"][filename]["casos"], filename
        count = sum(len(values) for values in diff.values())
        audit["h2_keys"] += count
        audit["files"][filename] = {"sha256": hashlib.sha256(current_bytes).hexdigest(),
                                   "approved_h2_cases": len(diff), "approved_h2_keys": count,
                                   "other_changes": 0}
    path = "tests/freeze/reference_pre_5a_non_beam.json"
    assert json.loads(from_git(path)) == json.loads((ROOT / path).read_bytes())
    audit["historical_reference_sha256"] = hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
    assert len(audit["c1_keys"]) == 12 and audit["h2_keys"] == 338
    output["baseline_audit"] = audit
    (OUT / "c1_y_referencias.json").write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("C1: 7 geometrías/memorias, reconstrucción coincidente; 12 claves C1 + 338 H2 exactas, cero ajenas.")
