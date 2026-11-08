"""Regeneración DIRIGIDA aprobada el 2026-11-08: Z3, Z12 y Z14 de `baseline_connected.json`.

Motivo y diff: `docs/fase13_defectos_signo_conectada.md`. Escribe además el expediente con los
valores anteriores y actuales de cada clave, `docs/analisis/signos_conectada_diff_freeze.json`. Se
detiene si otro caso cambia, si algún estado cambia o si la clave no pertenece a lo aprobado.

Uso, desde la raíz:  py -3 -B docs/datos/fase13_regenerar_signos_conectada.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from tests.freeze.snapshot import dumps  # noqa: E402
from tests.freeze.test_freeze_connected import BASELINE, _build_all  # noqa: E402

APROBADOS = (
    "Z3_cuerpo_rigido_equilibrio",
    "Z12_aragon_p2_cuerpo_rigido",
    "Z14_cuerpo_rigido_con_momento_de_columna",
)
EXPEDIENTE = RAIZ / "docs/analisis/signos_conectada_diff_freeze.json"


def main() -> None:
    previo = json.loads(BASELINE.read_text(encoding="utf-8"))
    actual = json.loads(dumps(_build_all()))
    assert set(previo) == set(actual), "Cambió el conjunto de casos"
    cambian = {n for n in previo if previo[n] != actual[n]}
    assert cambian == set(APROBADOS), f"Casos no previstos: {sorted(cambian ^ set(APROBADOS))}"

    expediente = {}
    for nombre in APROBADOS:
        filas = []
        for seccion in previo[nombre]:
            antes, ahora = previo[nombre][seccion], actual[nombre][seccion]
            if antes == ahora:
                continue
            assert seccion == "numeros", f"{nombre}: cambia la sección {seccion}"
            assert set(antes) == set(ahora), f"{nombre}: aparecen o desaparecen claves"
            filas += [
                {"clave": f"{seccion}.{k}", "anterior": antes[k], "actual": ahora[k]}
                for k in sorted(antes) if antes[k] != ahora[k]
            ]
        expediente[nombre] = filas
        previo[nombre] = actual[nombre]

    with open(BASELINE, "w", encoding="utf-8", newline="\n") as f:
        f.write(dumps(previo))
    EXPEDIENTE.parent.mkdir(exist_ok=True)
    with open(EXPEDIENTE, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(expediente, ensure_ascii=False, indent=2, sort_keys=True) + "\n")
    print({n: len(v) for n, v in expediente.items()})


if __name__ == "__main__":
    main()
