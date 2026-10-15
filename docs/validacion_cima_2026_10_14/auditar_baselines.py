"""Auditoría de lectura: C1 + expediente H2 aprobado, sin escribir baselines."""
import copy
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = "b39b320483903fe64b97ed0fee5ed6818dd97df3"
EXPECTED = {
    "baseline.json": "3e5b4c38b09d513ca47dabc8124bd85c921cc980c8a766879ff7e62346ecd270",
    "baseline_connected.json": "9ac23c21466772ac8f3988084493afd010f69f7beae518bc4d5a01d9baff9a8e",
    "reference_pre_5a_non_beam.json": "89f4f228d1c8fe6a0687e1292143b6d93a2613967c6e0c55f5c30b28d63fbbe7",
}


def owner(data, path):
    if path in data:
        return data, path
    # Los snapshots contienen claves literales con puntos, además de diccionarios.
    candidates = [k for k in data if path.startswith(k + ".")]
    if candidates:
        key = max(candidates, key=len)
        return owner(data[key], path[len(key) + 1:])
    return data, path


def main():
    dossier_bytes = (ROOT / "docs/analisis/h2_diff_freeze.json").read_bytes()
    assert hashlib.sha256(dossier_bytes).hexdigest() == "4b1cc58ac626703b201b58060b907be6381f8cb82ccd148ed707c33b29a81bd6"
    dossier = json.loads(dossier_bytes)
    c1 = json.loads((ROOT / "docs/analisis/c1_resultados.json").read_bytes())["freeze"]
    report = {"base": BASE, "c1_claves": 0, "h2_claves": 0, "archivos": {}}
    for filename, expected_hash in EXPECTED.items():
        before_bytes = subprocess.check_output(["git", "show", f"{BASE}:tests/freeze/{filename}"], cwd=ROOT)
        current_bytes = (ROOT / "tests/freeze" / filename).read_bytes()
        assert hashlib.sha256(current_bytes).hexdigest() == expected_hash, filename
        expected = copy.deepcopy(json.loads(before_bytes))
        if filename == "baseline.json":
            assert len(c1) == 4
            for case, data in c1.items():
                for key, value in (("shear_longitudinal.Vu_kN", data["Vu_actual_kN"]),
                                   ("shear_longitudinal.ratio", data["ratio_actual"]),
                                   ("traza[shear_longitudinal].result_value", data["Vu_actual_kN"])):
                    expected[case]["numeros"][key] = float(format(value, ".9g"))
                    report["c1_claves"] += 1
        cases = dossier.get("archivos", {}).get(filename, {}).get("casos", {})
        for case, changes in cases.items():
            for change in changes:
                container, key = owner(expected[case], change["clave"])
                if change["tipo"] != "añadida":
                    assert container[key] == change["anterior"], (filename, case, change)
                else:
                    assert key not in container, (filename, case, change)
                if change["tipo"] == "retirada":
                    del container[key]
                else:
                    container[key] = change["actual"]
                report["h2_claves"] += 1
        assert expected == json.loads(current_bytes), f"Delta fuera del alcance aprobado: {filename}"
        if filename.startswith("reference_"):
            assert before_bytes == current_bytes
        report["archivos"][filename] = {"sha256": expected_hash, "casos_h2": len(cases), "delta_exacto": True}
        assert (ROOT / "tests/freeze" / filename).read_bytes() == current_bytes
    assert (report["c1_claves"], report["h2_claves"]) == (12, 338)
    report["dispensas_historicas_h2"] = sum(len(x) for x in dossier["referencia_historica"]["casos"].values())
    assert report["dispensas_historicas_h2"] == 49
    print(json.dumps(report, ensure_ascii=False, indent=2))
    Path(__file__).with_name("auditoria_baselines.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
