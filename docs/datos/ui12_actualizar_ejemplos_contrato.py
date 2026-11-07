"""Añade a las respuestas de ejemplo de `docs/contratos/ejemplos/` los dos campos de presentación
del acero superior (2026-11-07): `table[].steel_top` (aislada) y `top[].top_transverse_rebar_label`
(combinada). Es propagación de campos ya decididos (CLAUDE.md §3), aditiva.

Se DETIENE si el diff de cualquier ejemplo contiene algo más que esas claves nuevas.

Uso, desde la raíz:  py -3 -B docs/datos/ui12_actualizar_ejemplos_contrato.py
"""
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "docs" / "datos"))
sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient  # noqa: E402

import fase12_diff_ejemplos_contrato as diffmod  # noqa: E402
from api.server import app  # noqa: E402

E = RAIZ / "docs" / "contratos" / "ejemplos"
# 2026-11-07 (segunda pasada): + `top_steel_mass_kg` (MA B) en las tres.
PERMITIDAS = {"aislada": r"^(table|top)\[[^\]]+\]\.(steel_top|top_steel_mass_kg)$",
              "combinada": r"^(top|comparison)\[[^\]]+\]\.(top_transverse_rebar_label|top_steel_mass_kg)$",
              "conectada": r"^(accepted|comparison)\[[^\]]+\]\.top_steel_mass_kg$"}


def main() -> None:
    cliente = TestClient(app)
    nuevos = {}
    for tipo, ruta in diffmod.RUTAS.items():
        peticion = json.loads((E / f"{tipo}.zapata.json").read_text(encoding="utf-8"))["peticion"]
        anterior = json.loads((E / f"{tipo}.respuesta.json").read_text(encoding="utf-8"))
        r = cliente.post(ruta, json=peticion)
        assert r.status_code == 200, r.text
        actual = r.json()
        a, b = dict(anterior), dict(actual)
        for x in (a, b):
            x.pop("elapsed_seconds", None)
            if isinstance(x.get("summary"), dict):
                x["summary"] = {k: v for k, v in x["summary"].items() if k != "elapsed_seconds"}
        d = diffmod._diff(a, b)
        otras = [r for r, _ in d["nuevas"] if not re.match(PERMITIDAS[tipo], r)]
        if otras or d["desaparecen"] or d["cambian"] or d["longitud"] or d["orden"]:
            raise SystemExit(f"DETENIDO: {tipo} difiere en algo más que los campos permitidos: {otras} {d['cambian'][:3]}")
        if not d["nuevas"]:
            print(f"{tipo}: sin cambios")
            continue
        for k in ("elapsed_seconds",):
            if k in anterior:
                actual[k] = anterior[k]
            else:
                actual.pop(k, None)
        if isinstance(actual.get("summary"), dict) and isinstance(anterior.get("summary"), dict) \
                and "elapsed_seconds" in anterior["summary"]:
            actual["summary"]["elapsed_seconds"] = anterior["summary"]["elapsed_seconds"]
        nuevos[tipo] = actual
        print(f"{tipo}: +{len(d['nuevas'])} claves permitidas")
    for tipo, actual in nuevos.items():
        (E / f"{tipo}.respuesta.json").write_text(
            json.dumps(actual, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")
    print("listo")


if __name__ == "__main__":
    main()
