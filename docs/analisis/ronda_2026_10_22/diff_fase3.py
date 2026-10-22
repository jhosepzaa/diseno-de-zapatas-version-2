"""Diff por caso de la fase 3 contra la línea base congelada (ronda del 2026-10-22).

Compara la instantánea que produce HOY el motor —con las mismas funciones de
`tests/freeze`— contra `tests/freeze/baseline.json` y `baseline_connected.json`, que la
fase 3 no tocó. Lista, caso por caso, qué claves de `numeros` y `estados` cambian, aparecen o
desaparecen, y si cambia la decisión de un barrido. No escribe nada en tests/freeze.

Uso, desde la raíz del repositorio:
    PYTHONIOENCODING=utf-8 py -3 -B docs/analisis/ronda_2026_10_22/diff_fase3.py
"""
from __future__ import annotations

import json
import pathlib
import sys

sys.path.insert(0, ".")

from tests.freeze import test_freeze_connected as conectada
from tests.freeze import test_freeze_isolated as aislada
from tests.freeze.snapshot import dumps


def comparar(nombre, modulo, base):
    actual = json.loads(dumps(modulo._build_all()))
    esperado = json.loads(pathlib.Path("tests/freeze", base).read_text(encoding="utf-8"))
    cambiados = []
    for caso in sorted(set(actual) | set(esperado)):
        a, e = actual.get(caso), esperado.get(caso)
        if a == e:
            continue
        cambiados.append(caso)
        print(f"\n  ▸ {caso}")
        if a is None or e is None:
            print(f"     caso {'nuevo' if e is None else 'desaparecido'}")
            continue
        for seccion in sorted(set(a) | set(e)):
            sa, se = a.get(seccion, {}), e.get(seccion, {})
            if sa == se:
                continue
            if isinstance(sa, dict) and isinstance(se, dict):
                nuevas = sorted(set(sa) - set(se))
                quitadas = sorted(set(se) - set(sa))
                distintas = sorted(k for k in set(sa) & set(se) if sa[k] != se[k])
                print(f"     [{seccion}] nuevas {len(nuevas)} · desaparecidas {len(quitadas)} · cambian {len(distintas)}")
                for k in nuevas:
                    print(f"        + {k} = {sa[k]}")
                for k in quitadas:
                    print(f"        - {k} = {se[k]}")
                for k in distintas:
                    print(f"        ~ {k}: {se[k]} → {sa[k]}")
            else:
                print(f"     [{seccion}] {se} → {sa}")
    print(f"\n{nombre}: {len(actual)} casos · cambian {len(cambiados)}: {cambiados}")
    return cambiados


if __name__ == "__main__":
    print("=== baseline.json (aislada, combinada, viga)")
    comparar("baseline.json", aislada, "baseline.json")
    print("\n=== baseline_connected.json (conectada)")
    comparar("baseline_connected.json", conectada, "baseline_connected.json")
