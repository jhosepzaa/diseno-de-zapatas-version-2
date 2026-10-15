"""Compara el generador previo y actual, incluyendo salida completa y ranking.

Solo lectura de Git. No crea ni actualiza referencias protegidas.
"""
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import types

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from engine.optimization import connected_generator as current
from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.soil.contact_pressure import KernCheckModel
from tests.freeze.cases import CONNECTED_SWEEP_CASES

REFERENCE = "19d788b10509f92d1f6baca30a2bdb53a35a837e"
source = subprocess.check_output(["git", "show", REFERENCE + ":engine/optimization/connected_generator.py"], cwd=ROOT)
previous = types.ModuleType("reference_connected_generator")
sys.modules[previous.__name__] = previous
exec(compile(source, "git:" + REFERENCE + ":connected_generator.py", "exec"), previous.__dict__)


def measure(module, case, params):
    solver = module.solve_connected_footing
    calls = 0
    def counted(*args, **kwargs):
        nonlocal calls
        calls += 1
        return solver(*args, **kwargs)
    module.solve_connected_footing = counted
    try:
        start = time.perf_counter()
        result = module.generate_connected_alternatives(
            case.layout, params, soil=case.soil, concrete=case.concrete,
            steel=case.steel, code=E060ConcreteCode(), contact_model=KernCheckModel(),
            depth_params=case.depth_params, workers=1)
        seconds = time.perf_counter() - start
    finally:
        module.solve_connected_footing = solver
    data = {"search": result.model_dump(mode="json"),
            "ranking": [item.model_dump(mode="json") for item in module.rank_connected_alternatives(result.accepted)]}
    return seconds, calls, data


if __name__ == "__main__":
    rows = []
    for case_index, budget, dense in [(1, 1, True), (1, 5, False), (1, 17, False),
                                      (1, 37, False), (1, 200, False), (2, 1, False)]:
        case = CONNECTED_SWEEP_CASES[case_index]
        update = {"max_systems": budget}
        if dense:
            update.update(h_min_m=.35, h_max_m=1, h_step_m=.05)
        params = case.params.model_copy(update=update)
        old, new = [], []
        for repeat in range(3):
            # Alternar el orden reduce el sesgo de calentamiento.
            if repeat % 2:
                b, a = measure(current, case, params), measure(previous, case, params)
            else:
                a, b = measure(previous, case, params), measure(current, case, params)
            assert a[2] == b[2], "Cambió un campo de salida o el ranking"
            old.append(a[0]); new.append(b[0])
        canonical = json.dumps(b[2], ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()
        row = {"case": case.name, "params": params.model_dump(mode="json"),
               "reference_seconds": old, "current_seconds": new,
               "reference_median_s": statistics.median(old), "current_median_s": statistics.median(new),
               "speedup": statistics.median(old)/statistics.median(new),
               "solver_calls_before": a[1], "solver_calls_after": b[1],
               "reported_evaluated": b[2]["search"]["evaluated_count"],
               "full_output_and_ranking_equal": True, "output_sha256": hashlib.sha256(canonical).hexdigest()}
        rows.append(row)
        print(case.name, budget, "solver", a[1], "->", b[1], "speedup", round(row["speedup"], 2), flush=True)
    output = {"reference_commit": REFERENCE, "reference_source_sha256": hashlib.sha256(source).hexdigest(),
              "repeats": 3, "workers": 1, "cases": rows,
              "scope": "Ahorro del trabajo sobrante al alcanzar max_systems; no aceleración general del solver"}
    Path(__file__).with_name("benchmark_busqueda.json").write_text(json.dumps(output, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
