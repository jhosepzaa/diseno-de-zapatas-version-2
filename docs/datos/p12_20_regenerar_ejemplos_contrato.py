"""Regeneración DIRIGIDA de los ejemplos de contrato (`docs/contratos/ejemplos/`), P12-20.

Aprobada por el proyectista el 2026-11-07 (`docs/p12_20_revision_congelamiento.md` §4.2).

1. Peticiones (`<tipo>.zapata.json`): se sustituye `peticion` por la que devuelve
   `/api/units/rewrite` a sus mismas unidades. Solo puede AÑADIR los campos nuevos de la fase 12
   con su valor por defecto; si desaparece una clave o cambia un valor, se DETIENE.
2. Respuestas (`<tipo>.respuesta.json`): antes de escribir nada, el diff actual se compara con
   el revisado (`docs/datos/fase12_diff_ejemplos_salida.md`). Si no coincide línea por línea, se
   DETIENE. Se conserva `elapsed_seconds` de la referencia anterior (diagnóstico variable).
3. Se conservan los finales de línea CRLF de los archivos.

Uso, desde la raíz:  py -3 -B docs/datos/p12_20_regenerar_ejemplos_contrato.py
"""
import contextlib
import io
import json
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
REVISADO = RAIZ / "docs" / "datos" / "fase12_diff_ejemplos_salida.md"


def _escribir(ruta: Path, datos) -> None:
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")


def main() -> None:
    # --- 2 (comprobación previa): el diff de hoy debe ser EXACTAMENTE el revisado -------------
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        diffmod.main()
    hoy = buf.getvalue().strip().splitlines()
    revisado = REVISADO.read_text(encoding="utf-8").strip().splitlines()[1:]  # sin el título
    if [l for l in hoy if l.strip()] != [l for l in revisado if l.strip()]:
        raise SystemExit("DETENIDO: el diff de los ejemplos ya no es el revisado.")
    print("diff idéntico al revisado")

    cliente = TestClient(app)
    nuevos = {}
    for tipo, ruta in diffmod.RUTAS.items():
        archivo = json.loads((E / f"{tipo}.zapata.json").read_text(encoding="utf-8"))
        peticion = archivo["peticion"]
        # --- 1: la petición reescrita solo puede añadir claves ---------------------------------
        r = cliente.post("/api/units/rewrite", json={
            "typology": tipo, "units": peticion["units"], "request": peticion})
        assert r.status_code == 200, r.text
        reescrita = r.json()["request"]
        d = diffmod._diff(peticion, reescrita)
        if d["desaparecen"] or d["cambian"] or d["longitud"] or d["orden"]:
            raise SystemExit(f"DETENIDO: la petición de {tipo} cambia algo más que añadir campos: {d}")
        # --- la respuesta, con la petición nueva --------------------------------------------
        anterior = json.loads((E / f"{tipo}.respuesta.json").read_text(encoding="utf-8"))
        r2 = cliente.post(ruta, json=reescrita)
        assert r2.status_code == 200, r2.text
        actual = r2.json()
        r3 = cliente.post(ruta, json=peticion)
        sin = lambda x: {k: v for k, v in x.items() if k != "elapsed_seconds"}  # noqa: E731
        a, b = sin(actual), sin(r3.json())
        for x in (a, b):
            if isinstance(x.get("summary"), dict):
                x["summary"] = {k: v for k, v in x["summary"].items() if k != "elapsed_seconds"}
        if a != b:
            raise SystemExit(f"DETENIDO: {tipo} responde distinto con la petición completada.")
        if "elapsed_seconds" in anterior:
            actual["elapsed_seconds"] = anterior["elapsed_seconds"]
        else:
            actual.pop("elapsed_seconds", None)
        if isinstance(actual.get("summary"), dict) and isinstance(anterior.get("summary"), dict) \
                and "elapsed_seconds" in anterior["summary"]:
            actual["summary"]["elapsed_seconds"] = anterior["summary"]["elapsed_seconds"]
        archivo["peticion"] = reescrita
        nuevos[tipo] = (archivo, actual)
        print(f"{tipo}: petición +{len(d['nuevas'])} campos; respuesta lista")

    for tipo, (archivo, actual) in nuevos.items():
        _escribir(E / f"{tipo}.zapata.json", archivo)
        _escribir(E / f"{tipo}.respuesta.json", actual)
    print("ejemplos regenerados")


if __name__ == "__main__":
    main()
