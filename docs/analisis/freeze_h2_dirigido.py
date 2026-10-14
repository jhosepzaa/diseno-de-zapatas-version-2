"""Revisión/aplicación dirigida del diff H2; --aplicar requiere aprobación del usuario.

Sin FREEZE_REGEN. Revisa todos los snapshots, aplica solo bloques de casos
enumerados en el expediente y conserva los bytes de todos los casos ajenos.
La referencia histórica se verifica por hash pero nunca se escribe.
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

from docs.analisis.h2_diff_freeze import cambios  # noqa: E402
from tests.freeze.test_freeze_isolated import _build_all as aislada  # noqa: E402
from tests.freeze.test_freeze_connected import _build_all as conectada  # noqa: E402

HASH_EXPEDIENTE = "4b1cc58ac626703b201b58060b907be6381f8cb82ccd148ed707c33b29a81bd6"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--aplicar", action="store_true")
    args = parser.parse_args()
    prueba = Path(__file__).with_name("h2_diff_freeze.json").read_bytes()
    assert hashlib.sha256(prueba).hexdigest() == HASH_EXPEDIENTE, "Expediente distinto del revisado"
    expediente = json.loads(prueba)
    historica = RAIZ / "tests/freeze/reference_pre_5a_non_beam.json"
    assert hashlib.sha256(historica.read_bytes()).hexdigest() == expediente["referencia_historica"]["sha256_sin_modificar"]
    propuestas = []
    for nombre, construir in (("baseline.json", aislada), ("baseline_connected.json", conectada)):
        destino = RAIZ / "tests/freeze" / nombre
        original = destino.read_bytes()
        info = expediente["archivos"][nombre]
        assert hashlib.sha256(original).hexdigest() == info["sha256_sin_modificar"], nombre
        previo, actual = json.loads(original), construir()
        assert previo.keys() == actual.keys()
        observado = {c: list(cambios(previo[c], actual[c])) for c in previo}
        observado = {c: d for c, d in observado.items() if d}
        assert observado == info["casos"], f"Cambios fuera del expediente: {nombre}"
        texto = original.decode("utf-8")
        salto = "\r\n" if "\r\n" in texto else "\n"
        for caso in info["casos"]:
            patron = r'(?ms)^  "' + re.escape(caso) + r'": \{.*?(?=^  "|^\}\s*$)'
            bloque = re.search(patron, texto)
            assert bloque is not None, caso
            coma = "," if bloque[0].rstrip().endswith(",") else ""
            lineas = json.dumps(actual[caso], ensure_ascii=False, indent=2, sort_keys=True).splitlines()
            nuevo = salto.join(["  " + json.dumps(caso, ensure_ascii=False) + ": " + lineas[0]]
                               + ["  " + linea for linea in lineas[1:]]) + coma + salto
            texto = texto[:bloque.start()] + nuevo + texto[bloque.end():]
        assert json.loads(texto) == actual
        # Cada bloque ajeno conserva exactamente sus bytes.
        for caso in set(previo)-set(info["casos"]):
            patron = r'(?ms)^  "' + re.escape(caso) + r'": \{.*?(?=^  "|^\}\s*$)'
            assert re.search(patron, original.decode("utf-8"))[0] == re.search(patron, texto)[0], caso
        nuevos_bytes = texto.encode("utf-8")
        print(nombre, "casos:", len(info["casos"]), "SHA256 propuesto:", hashlib.sha256(nuevos_bytes).hexdigest())
        propuestas.append((destino, original, nuevos_bytes))
    if args.aplicar:
        for destino, original, _ in propuestas:
            assert destino.read_bytes() == original, "Cambio concurrente"
        for destino, _, nuevo in propuestas:
            destino.write_bytes(nuevo)
        print("Freeze dirigido H2 aplicado. Referencia histórica intacta.")
    else:
        print("Solo revisión. Ningún baseline modificado.")


if __name__ == "__main__":
    main()
