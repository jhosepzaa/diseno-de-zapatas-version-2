"""Aplicación dirigida aprobada por el usuario el 2026-10-13: 12 claves K1–K4.

Por defecto revisa. --aplicar escribe solo si el diff COMPLETO del baseline
coincide con los casos/claves aprobados. No usa FREEZE_REGEN ni actualiza otras
referencias. Preserva bytes/formato ajenos mediante sustituciones localizadas.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from tests.freeze.test_freeze_isolated import _build_all  # noqa: E402

CASOS = {"K1_dos_columnas_simetricas", "K2_columna_en_limite_de_propiedad",
         "K3_tres_columnas_desiguales", "K4_voladizos_largos_sin_momento_negativo"}
CLAVES = {"shear_longitudinal.Vu_kN", "shear_longitudinal.ratio",
          "traza[shear_longitudinal].result_value"}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--aplicar", action="store_true")
    args = parser.parse_args()
    destino = RAIZ / "tests/freeze/baseline.json"
    original = destino.read_bytes()
    texto = original.decode("utf-8")
    previo = json.loads(texto)
    actual = _build_all()
    if previo == actual:
        assert hashlib.sha256(original).hexdigest() == (
            "ae9825bdc5ec578ed4c4f3a37886dbb56ecbb4920bc82555966d4aed63aeb9b2"
        ), "Snapshot coincide, pero sus bytes no son el freeze C1 aprobado"
        print("Freeze C1 ya aplicado; snapshot y hash aprobados verificados. Archivo intacto.")
        return
    assert hashlib.sha256(original).hexdigest() == (
        "f8eb32f26c242e3610b14be12262eb19fac9829d50ebec57d42f9196b725934c"
    ), "El baseline de origen no coincide con el revisado para C1"
    diferencias = []
    assert previo.keys() == actual.keys(), "Cambió el conjunto de casos"
    for caso in previo:
        assert previo[caso].keys() == actual[caso].keys(), caso
        for seccion in previo[caso]:
            e, o = previo[caso][seccion], actual[caso][seccion]
            if isinstance(e, dict) and isinstance(o, dict):
                assert e.keys() == o.keys(), (caso, seccion)
                diferencias.extend((caso, seccion, clave, e[clave], o[clave])
                                   for clave in e if e[clave] != o[clave])
            else:
                assert e == o, (caso, seccion)
    esperado = {(caso, "numeros", clave) for caso in CASOS for clave in CLAVES}
    observado = {(caso, seccion, clave) for caso, seccion, clave, _, _ in diferencias}
    assert observado == esperado, f"Diff fuera del alcance aprobado: {diferencias}"
    for caso, seccion, clave, e, o in diferencias:
        print(f"{caso}: {seccion}.{clave}: {e} -> {o}")
        # Cada caso es un bloque de nivel raíz y cada clave ocurre una sola vez
        # en él. El formato y todos los demás bytes permanecen intactos.
        patron_caso = r'(?ms)^  "' + re.escape(caso) + r'": \{.*?(?=^  "|^\}\s*$)'
        bloque = re.search(patron_caso, texto)
        assert bloque is not None, caso
        patron_clave = r'("' + re.escape(clave) + r'": )([^,\r\n]+)'
        nuevo, n = re.subn(patron_clave, lambda m: m[1] + json.dumps(o), bloque[0])
        assert n == 1, (caso, clave, n)
        texto = texto[:bloque.start()] + nuevo + texto[bloque.end():]
    assert json.loads(texto) == actual, "Resultado dirigido no coincide con el snapshot revisado"
    assert hashlib.sha256(texto.encode("utf-8")).hexdigest() == (
        "ae9825bdc5ec578ed4c4f3a37886dbb56ecbb4920bc82555966d4aed63aeb9b2"
    ), "Los valores propuestos no coinciden con el diff C1 aprobado"
    print("SHA256 anterior:", hashlib.sha256(original).hexdigest())
    print("SHA256 propuesto:", hashlib.sha256(texto.encode("utf-8")).hexdigest())
    if args.aplicar:
        # No sobrescribir si otro proceso cambió el baseline después de revisarlo.
        assert destino.read_bytes() == original, "Baseline modificado concurrentemente"
        destino.write_bytes(texto.encode("utf-8"))
        print("Aplicadas únicamente las 12 claves aprobadas.")
    else:
        print("Solo revisión; archivo intacto.")


if __name__ == "__main__":
    main()
