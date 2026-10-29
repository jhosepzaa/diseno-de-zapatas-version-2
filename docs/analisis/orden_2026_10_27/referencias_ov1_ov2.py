"""Actualización DIRIGIDA de las referencias de contrato por OV-1 y OV-2 (2026-10-29).

Lo único que cambia, y el script se DETIENE ante cualquier otra diferencia:
- los tres `*.zapata.json` ganan `soil.surcharge_kPa = 0`, el campo nuevo de OV-2 con el valor
  que significa «sin sobrecarga»;
- `combinada.respuesta.json` cambia el TEXTO de la hipótesis del ancho de franja (OV-1). Sus
  columnas son cuadradas, así que ningún número se mueve.

Uso, desde la raíz: py -3 -B docs/analisis/orden_2026_10_27/referencias_ov1_ov2.py
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

from fastapi.testclient import TestClient  # noqa: E402

from api.server import app  # noqa: E402

E = Path("docs/contratos/ejemplos")
TEXTO_FRANJA = "Ancho de la franja transversal = "


def escribir(ruta: Path, datos) -> None:
    # Las referencias se guardan con CRLF (`git ls-files --eol`).
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\r\n")


def diferencias(a, b, ruta=""):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k == "elapsed_seconds":
                continue
            if k not in a or k not in b:
                yield ("clave", f"{ruta}.{k}", None, None)
            else:
                yield from diferencias(a[k], b[k], f"{ruta}.{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            yield ("largo", ruta, None, None)
        for i, (x, y) in enumerate(zip(a, b)):
            yield from diferencias(x, y, f"{ruta}[{i}]")
    elif a != b:
        yield ("valor", ruta, a, b)


def main():
    for tipo in ("aislada", "combinada", "conectada"):
        p = E / f"{tipo}.zapata.json"
        archivo = json.loads(p.read_text(encoding="utf-8"))
        peticion = archivo.get("peticion", archivo)
        if "surcharge_kPa" not in peticion["soil"]:
            peticion["soil"]["surcharge_kPa"] = 0.0
            escribir(p, archivo)
            print(f"{tipo}.zapata.json: + soil.surcharge_kPa = 0")

    p = E / "combinada.zapata.json"
    archivo = json.loads(p.read_text(encoding="utf-8"))
    peticion = archivo.get("peticion", archivo)
    anterior = json.loads((E / "combinada.respuesta.json").read_text(encoding="utf-8"))
    actual = TestClient(app).post("/api/design-combined", json=peticion).json()
    difs = list(diferencias(anterior, actual))
    for clase, ruta, a, b in difs:
        esperada = clase == "valor" and ruta.endswith("hypotheses[0]") and str(a).startswith(TEXTO_FRANJA) \
            and str(b).startswith(TEXTO_FRANJA)
        print(("  ok  " if esperada else "  ¡NO!"), ruta)
        if not esperada:
            raise SystemExit("DETENIDO: diferencia no aprobada en combinada.respuesta.json")
    actual["elapsed_seconds"] = anterior.get("elapsed_seconds", actual.get("elapsed_seconds"))
    if isinstance(anterior.get("summary"), dict) and "elapsed_seconds" in anterior["summary"]:
        actual["summary"]["elapsed_seconds"] = anterior["summary"]["elapsed_seconds"]
    if "elapsed_seconds" not in anterior:
        actual.pop("elapsed_seconds", None)
    escribir(E / "combinada.respuesta.json", actual)
    print(f"combinada.respuesta.json: {len(difs)} textos de hipótesis actualizados")


if __name__ == "__main__":
    main()
