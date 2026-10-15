"""Registra procedencia de código y resultados XML existentes; no ejecuta freeze."""
import hashlib
import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()


if __name__ == "__main__":
    xml = ET.parse(OUT / "suite_completa.xml").getroot().find("testsuite")
    stats = {key: int(xml.attrib[key]) for key in ("tests", "failures", "errors", "skipped")}
    stats["passed"] = stats["tests"] - stats["failures"] - stats["errors"] - stats["skipped"]
    assert stats == {"tests": 2340, "failures": 0, "errors": 0, "skipped": 2, "passed": 2338}
    files = ["engine/optimization/connected_generator.py", "engine/reports/combined_report.py",
             "tests/test_connected_search_budget.py", "tests/test_conciliacion_c1_h2_2026_10_15.py",
             "tests/freeze/baseline.json", "tests/freeze/baseline_connected.json",
             "tests/freeze/reference_pre_5a_non_beam.json",
             "docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf"]
    hashes = {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in files}
    main, claude = git("rev-parse", "main"), git("rev-parse", "claude/tarea")
    assert main == "b39b320483903fe64b97ed0fee5ed6818dd97df3"
    output = {"client_date": "2026-10-15", "branch": git("branch", "--show-current"),
              "code_commit": git("rev-parse", "HEAD"), "main": main, "claude": claude,
              "claude_at_start": "5c7cf75a4e32656abc0cb1f9256dbc714ef07879",
              "claude_advanced_externally": claude != "5c7cf75a4e32656abc0cb1f9256dbc714ef07879",
              "new_merges": git("rev-list", "--merges", "19d788b..HEAD").splitlines(),
              "python_full": stats, "python_stdout_duration_s": 717.83,
              "ui": {"vitest_passed": 47, "vitest_files": 9, "vitest_duration_s": 53.83,
                     "node_passed": 5, "build_exit_code": 0, "build_modules": 672,
                     "vite_duration_s": 18.05, "typecheck_exit_code": 0, "lint_exit_code": 0},
              "sha256": hashes}
    assert not output["new_merges"]
    (OUT / "procedencia.json").write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    print("Procedencia registrada; 2338 correctas, 2 omisiones; main intacta, sin merges nuevos; HEAD externo de Claude registrado.")
