"""Diff íntegro de H2 contra los dos baselines actuales; jamás los escribe."""
from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from tests.freeze.test_freeze_isolated import _build_all as aislada  # noqa: E402
from tests.freeze.test_freeze_connected import _build_all as conectada  # noqa: E402
from tests.test_connected_beam_statics_phase5a import DISPENSADAS, CORREGIDOS  # noqa: E402


def cambios(antes, despues, ruta=""):
    if isinstance(antes, dict) and isinstance(despues, dict):
        for clave in sorted(set(antes) | set(despues)):
            camino = f"{ruta}.{clave}" if ruta else clave
            if clave not in antes:
                yield {"clave": camino, "tipo": "añadida", "actual": despues[clave]}
            elif clave not in despues:
                yield {"clave": camino, "tipo": "retirada", "anterior": antes[clave]}
            else:
                yield from cambios(antes[clave], despues[clave], camino)
    elif antes != despues:
        yield {"clave": ruta, "tipo": "modificada", "anterior": antes, "actual": despues}


def main():
    salida = {"nota": "Diff de prototipo H2 aprobado; freeze NO autorizado ni aplicado.",
              "archivos": {}}
    actuales = {}
    for archivo, construir in (("baseline.json", aislada), ("baseline_connected.json", conectada)):
        destino = RAIZ / "tests/freeze" / archivo
        original = destino.read_bytes()
        previo = json.loads(original)
        actual = construir()
        actuales[archivo] = actual
        assert previo.keys() == actual.keys()
        por_caso = {caso: list(cambios(previo[caso], actual[caso])) for caso in previo}
        por_caso = {caso: diff for caso, diff in por_caso.items() if diff}
        assert destino.read_bytes() == original
        secciones = Counter(c["clave"].split(".", 1)[0] for diff in por_caso.values() for c in diff)
        salida["archivos"][archivo] = {"sha256_sin_modificar": hashlib.sha256(original).hexdigest(),
            "casos_afectados": len(por_caso), "claves_por_seccion": dict(secciones), "casos": por_caso}
        print(archivo, len(por_caso), "casos", dict(secciones))
        for caso, diff in por_caso.items():
            estados = [c for c in diff if c["clave"].startswith(("estados.", "estados_blandos.",
                                                               "trazas_en_fallo", "n_descartes", "barrido."))]
            print(caso, len(diff), "claves", json.dumps(estados, ensure_ascii=True))
    referencia = RAIZ / "tests/freeze/reference_pre_5a_non_beam.json"
    original = referencia.read_bytes()
    previo = json.loads(original)
    historicas = {}
    for caso in CORREGIDOS:
        actual = actuales["baseline_connected.json"][caso]
        diff = []
        for seccion in ("numeros", "estados", "referencias"):
            for clave, valor in previo[caso][seccion].items():
                if clave == "traza.orden" or (seccion, clave) in DISPENSADAS:
                    continue
                nuevo = actual[seccion].get(clave, "<AUSENTE>")
                if valor != nuevo:
                    diff.append({"clave": f"{seccion}.{clave}", "anterior": valor, "actual": nuevo})
        if diff:
            historicas[caso] = diff
    salida["referencia_historica"] = {"sha256_sin_modificar": hashlib.sha256(original).hexdigest(),
        "nota": "Requiere aprobar dispensa exacta posterior a D3; el archivo histórico no se regenera.",
        "casos": historicas}
    print("Referencia histórica:", {k: len(v) for k, v in historicas.items()})
    (Path(__file__).with_name("h2_diff_freeze.json")).write_text(
        json.dumps(salida, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
