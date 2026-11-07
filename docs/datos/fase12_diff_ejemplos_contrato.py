"""Diff de los ejemplos de contrato (`docs/contratos/ejemplos`) tras la Fase 12. NO regenera nada.

Para cada tipología compara la respuesta guardada (`<tipo>.respuesta.json`) con la actual de la
API, y la petición guardada con la que devuelve `/api/units/rewrite` a las mismas unidades.
Clasifica cada diferencia en:
- CLAVE NUEVA: existe ahora y no en la referencia (cambio aditivo);
- CLAVE QUE DESAPARECE;
- VALOR QUE CAMBIA: la clave existe en las dos y el valor difiere.
Las listas se comparan por posición; una lista de distinta longitud se informa como tal.

Uso, desde la raíz:  py -3 -B docs/datos/fase12_diff_ejemplos_contrato.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

from fastapi.testclient import TestClient  # noqa: E402

from api.server import app  # noqa: E402

EJEMPLOS = RAIZ / "docs/contratos/ejemplos"
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined",
         "conectada": "/api/design-connected"}


def _recorrer(a, b, ruta, salida):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            r = f"{ruta}.{k}" if ruta else k
            if k not in a:
                salida["nuevas"].append((r, b[k]))
            elif k not in b:
                salida["desaparecen"].append((r, a[k]))
            else:
                _recorrer(a[k], b[k], r, salida)
    elif (isinstance(a, list) and isinstance(b, list) and a and b
          and all(isinstance(x, dict) and "id" in x for x in a + b)):
        # Listas de entradas con id (la traza): se indexan por (scope, id), como el
        # congelamiento (CLAUDE.md §7 y §11), para que una entrada insertada no desplace
        # a las demás y aparezca como un cambio de valor que no existe.
        ka = {(x.get("scope"), x["id"]): x for x in a}
        kb = {(x.get("scope"), x["id"]): x for x in b}
        for k in sorted(set(ka) | set(kb), key=str):
            r = f"{ruta}[{k[0] + '/' if k[0] else ''}{k[1]}]"
            if k not in ka:
                salida["nuevas"].append((r, kb[k]))
            elif k not in kb:
                salida["desaparecen"].append((r, ka[k]))
            else:
                _recorrer(ka[k], kb[k], r, salida)
        if [(x.get("scope"), x["id"]) for x in a] != [(x.get("scope"), x["id"]) for x in b if (x.get("scope"), x["id"]) in ka]:
            salida["orden"].append(ruta)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            salida["longitud"].append((ruta, len(a), len(b)))
        for i, (x, y) in enumerate(zip(a, b)):
            _recorrer(x, y, f"{ruta}[{i}]", salida)
    elif a != b:
        salida["cambian"].append((ruta, a, b))


def _sin_indices(ruta: str) -> str:
    import re
    return re.sub(r"\[\d+\]", "[]", ruta)


def _diff(a, b):
    salida = {"nuevas": [], "desaparecen": [], "cambian": [], "longitud": [], "orden": []}
    _recorrer(a, b, "", salida)
    return salida


def _resumen(titulo, d, limite=60):
    print(f"\n### {titulo}\n")
    nuevas = Counter(_sin_indices(r) for r, _ in d["nuevas"])
    print(f"- Claves nuevas: {len(d['nuevas'])} apariciones, {len(nuevas)} rutas distintas")
    for r, n in sorted(nuevas.items())[:limite]:
        print(f"  - `{r}` ×{n}")
    print(f"- Claves que desaparecen: {len(d['desaparecen'])}")
    for r, v in d["desaparecen"][:limite]:
        print(f"  - `{r}`")
    print(f"- Listas de distinta longitud: {len(d['longitud'])}")
    for r, la, lb in d["longitud"][:limite]:
        print(f"  - `{r}`: {la} → {lb}")
    prosa = [c for c in d["cambian"] if ".hypotheses" in c[0]]
    print(f"- Orden relativo de las entradas que ya existían cambia en: {d['orden'] or 'ninguna lista'}")
    print(f"- Prosa (`hypotheses`, no congelada) que cambia: {len(prosa)}")
    d = dict(d, cambian=[c for c in d["cambian"] if ".hypotheses" not in c[0]])
    d["longitud"] = [x for x in d["longitud"] if ".hypotheses" not in x[0]]
    print(f"- Valores que cambian (fuera de la prosa): {len(d['cambian'])}")
    for r, va, vb in d["cambian"][:limite]:
        print(f"  - `{r}`: {json.dumps(va, ensure_ascii=False)[:120]} → {json.dumps(vb, ensure_ascii=False)[:120]}")


def main():
    cliente = TestClient(app)
    for tipo, ruta in RUTAS.items():
        print(f"\n## {tipo}")
        peticion = json.loads((EJEMPLOS / f"{tipo}.zapata.json").read_text(encoding="utf-8"))["peticion"]
        anterior = json.loads((EJEMPLOS / f"{tipo}.respuesta.json").read_text(encoding="utf-8"))
        r = cliente.post(ruta, json=peticion)
        assert r.status_code == 200, r.text
        actual = r.json()
        for datos in (anterior, actual):
            datos.pop("elapsed_seconds", None)
            if "summary" in datos:
                datos["summary"].pop("elapsed_seconds", None)
        _resumen(f"Respuesta de {ruta}", _diff(anterior, actual))
        reescrita = cliente.post("/api/units/rewrite", json={
            "typology": tipo, "units": peticion["units"], "request": peticion})
        assert reescrita.status_code == 200, reescrita.text
        _resumen("Petición devuelta por /api/units/rewrite", _diff(peticion, reescrita.json()["request"]))


if __name__ == "__main__":
    main()
