"""Diff por caso de B2 (relleno sobre la viga en el vano) contra baseline_connected.json.

Uso, desde la raíz: py -3 -B docs/analisis/no_verificado_2026_10_24/diff_b2_relleno.py
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

from tests.freeze import test_freeze_connected as conectada
from tests.freeze.snapshot import dumps


def planos(d, pref=""):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from planos(v, f"{pref}.{k}" if pref else k)
    elif isinstance(d, list):
        for i, v in enumerate(d):
            yield from planos(v, f"{pref}[{i}]")
    else:
        yield pref, d


def main() -> None:
    congelado = json.loads(pathlib.Path("tests/freeze/baseline_connected.json").read_text(encoding="utf-8"))
    actual = json.loads(dumps(conectada._build_all()))
    distintos = sorted(k for k in actual if actual[k] != congelado[k])
    print("Casos que cambian:", distintos)
    print("Casos idénticos:", len(actual) - len(distintos), "de", len(actual))
    for caso in distintos:
        a, b = dict(planos(congelado[caso])), dict(planos(actual[caso]))
        print(f"\n=== {caso}")
        for parte in ("estados", "estados_blandos", "rechazo"):
            print(f"  {parte}: {'igual' if congelado[caso].get(parte) == actual[caso].get(parte) else 'CAMBIA'}")
        solo_a, solo_b = sorted(set(a) - set(b)), sorted(set(b) - set(a))
        print(f"  claves que desaparecen: {solo_a or 'ninguna'}; claves nuevas: {solo_b or 'ninguna'}")
        for k in sorted(set(a) & set(b)):
            if a[k] != b[k]:
                if isinstance(a[k], (int, float)) and isinstance(b[k], (int, float)) and a[k]:
                    print(f"  {k}: {a[k]:.6g} -> {b[k]:.6g}  ({(b[k] - a[k]) / abs(a[k]) * 100:+.2f} %)")
                else:
                    print(f"  {k}: {a[k]!r} -> {b[k]!r}")


if __name__ == "__main__":
    main()
