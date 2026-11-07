"""Diff por caso de los congelamientos tras la Fase 12 (2026-11-04). NO regenera nada.

Clasifica cada diferencia contra `baseline.json` y `baseline_connected.json`:
- entradas de traza NUEVAS de la Fase 12 (design_field, uplift_top_steel, anchorage*,
  edge_stirrups*);
- cambios de ESTADO, separando los atribuibles al anclaje sin datos (NO VERIFICADO) de
  cualquier otro;
- cambios de NÚMEROS fuera de la traza nueva (no debería haber ninguno).

Uso, desde la raíz:  py -3 -B docs/datos/fase12_diff_congelamiento.py > salida.md
"""
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

NUEVAS = ("design_field", "uplift_top_steel", "anchorage", "edge_stirrups", "top_reinforcement")


def _es_nueva(clave: str) -> bool:
    if "traza[" in clave:
        k = clave.split("traza[", 1)[1].split("]", 1)[0]
        ident = k.split("/")[-1]
        return any(ident == n or ident.startswith(n + "_") for n in NUEVAS)
    return False


def _clasificar(esperado: dict, obtenido: dict) -> dict:
    salida = {"nuevas": [], "estados": [], "numeros": [], "orden": False, "fallo": []}
    for seccion in ("numeros", "estados"):
        e, o = esperado.get(seccion, {}), obtenido.get(seccion, {})
        for clave in sorted(set(e) | set(o)):
            if clave == "traza.orden":
                if e.get(clave) != o.get(clave):
                    salida["orden"] = True
                continue
            if e.get(clave) == o.get(clave):
                continue
            if _es_nueva(clave):
                if clave.endswith(".status"):
                    salida["nuevas"].append((clave, o.get(clave)))
                continue
            salida["estados" if seccion == "estados" else "numeros"].append(
                (clave, e.get(clave, "∅"), o.get(clave, "∅"))
            )
    if esperado.get("trazas_en_fallo") != obtenido.get("trazas_en_fallo"):
        salida["fallo"] = [esperado.get("trazas_en_fallo"), obtenido.get("trazas_en_fallo")]
    return salida


def main() -> None:
    from tests.freeze import test_freeze_connected as tc
    from tests.freeze import test_freeze_isolated as ti

    bloques = [
        ("baseline.json", ti._build_all(), json.loads(ti.BASELINE.read_text(encoding="utf-8"))),
        ("baseline_connected.json", tc._build_all(), json.loads(tc.BASELINE.read_text(encoding="utf-8"))),
    ]
    resumen = Counter()
    for nombre, actual, esperado in bloques:
        print(f"\n## {nombre}\n")
        print("| Caso | Entradas nuevas (estado) | Estados que cambian | Números que cambian | En fallo |")
        print("|---|---|---|---|---|")
        for caso in sorted(set(actual) | set(esperado)):
            if caso not in esperado or caso not in actual:
                print(f"| {caso} | caso {'nuevo' if caso not in esperado else 'desaparecido'} | | | |")
                continue
            c = _clasificar(esperado[caso], actual[caso])
            nuevas = Counter(f"{k.split('traza[')[1].split(']')[0].split('/')[-1].split('_C')[0]}={v}"
                             for k, v in c["nuevas"])
            for k in nuevas:
                resumen[k] += nuevas[k]
            est = "; ".join(f"`{k}`: {a} → {b}" for k, a, b in c["estados"]) or "—"
            num = "; ".join(f"`{k}`: {a} → {b}" for k, a, b in c["numeros"]) or "—"
            fallo = "cambia" if c["fallo"] else "—"
            print(f"| {caso} | {', '.join(f'{k} ×{n}' if n > 1 else k for k, n in sorted(nuevas.items())) or '—'} "
                  f"| {est} | {num} | {fallo} |")
            for k, a, b in c["estados"]:
                resumen[f"estado {k.split('.')[-1] if 'traza' not in k else 'traza'}: {a} → {b}"] += 1
            if c["numeros"]:
                resumen["casos con números cambiados"] += 1
    print("\n## Resumen\n")
    for k, n in sorted(resumen.items()):
        print(f"- {k}: {n}")


if __name__ == "__main__":
    main()
