"""Reproduce las ocho pruebas C1 y cuatro casos numéricos, sin escribir freeze.

Requiere exportar b39b320 a tmp/conciliacion_2026_10_15/b39b320 con git archive.
Los XML y logs son evidencia de ejecución, no referencias de ingeniería.
"""
from pathlib import Path
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent
HISTORICAL = ROOT / "tmp/conciliacion_2026_10_15/b39b320"


def run(root, historical):
    cv = "tests/test_combined_shear_concrete_only_cv.py::"
    ar = "tests/test_validacion_aragon_3_5_combinada.py::"
    nodes = ["tests/test_combined_footing_phase2.py::test_el_cortante_sale_del_diagrama_y_no_de_una_formula_de_voladizo",
             cv + "test_la_verificacion_es_vu_contra_phi_vc_del_concreto_a_mano"]
    counts = "test_recuentos_y_aceptadas_iguales_a_los_previos" if historical else "test_recuentos_y_aceptadas_del_criterio_c1_aprobado"
    nodes += [cv + counts + f"[{letter}]" for letter in "ABC"]
    nodes += [cv + ("test_la_geometria_que_solo_falla_por_cortante_sigue_descartada" if historical else "test_c1_cortante_065_pasa_pero_h2_punzonamiento_descarta"),
              ar + ("test_la_geometria_recomendada_esta_aceptada" if historical else "test_h2_rechaza_la_geometria_historica_y_el_top_conserva_estado"),
              ar + "test_cada_efecto_lo_gobierna_su_propia_combinacion"]
    cases = ["K1_dos_columnas_simetricas", "K2_columna_en_limite_de_propiedad",
             "K3_tres_columnas_desiguales", "K4_voladizos_largos_sin_momento_negativo"]
    nodes += [f"tests/freeze/test_freeze_isolated.py::test_numeros_congelados[{case}]" for case in cases]
    name = "b39b320" if historical else "actual"
    xml = OUT / f"pruebas_{name}.xml"
    command = [sys.executable, "-B", "-m", "pytest", "-q", *nodes, "--tb=short", f"--junitxml={xml}"]
    proc = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", errors="replace")
    (OUT / f"pruebas_{name}.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")
    suite = ET.parse(xml).getroot().find("testsuite")
    data = {"root": str(root), "command": command, "exit_code": proc.returncode,
            "tests": int(suite.attrib["tests"]), "failures": int(suite.attrib["failures"]),
            "errors": int(suite.attrib["errors"]), "seconds": float(suite.attrib["time"]),
            "cases": [{"name": case.attrib["name"], "failed": case.find("failure") is not None}
                      for case in suite.findall("testcase")]}
    print(name, data["tests"], "tests;", data["failures"], "fallos;", data["seconds"], "s", flush=True)
    return data


if __name__ == "__main__":
    if not HISTORICAL.exists():
        HISTORICAL.parent.mkdir(parents=True, exist_ok=True)
        archive = HISTORICAL.parent / "b39b320.zip"
        subprocess.run(["git", "archive", "--format=zip", "--output=" + str(archive),
                        "b39b320483903fe64b97ed0fee5ed6818dd97df3", "engine", "api", "tests", "docs/practica"],
                       cwd=ROOT, check=True)
        with zipfile.ZipFile(archive) as exported:
            exported.extractall(HISTORICAL)
    results = {"historical": run(HISTORICAL, True), "current": run(ROOT, False)}
    (OUT / "pruebas_resumen.json").write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    assert results["historical"]["failures"] == 12 and not results["historical"]["errors"]
    assert results["current"]["failures"] == results["current"]["errors"] == 0
