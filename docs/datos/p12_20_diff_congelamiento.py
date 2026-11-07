"""P12-20 · diff por caso de los TRES congelamientos frente al código actual. NO regenera nada.

Compara `baseline.json`, `baseline_connected.json` y `baseline_proyecto.json` con lo que produce
el código de la rama, sección por sección (`numeros`, `estados`, `referencias`,
`estados_blandos`, `trazas_en_fallo`, `n_descartes`), y clasifica cada clave en:

- TRAZA NUEVA: una entrada de traza que la referencia no tiene (`traza[...]`);
- CAMPO NUEVO: una clave fuera de la traza que la referencia no tiene (∅ → valor);
- DESAPARECE: está en la referencia y ya no;
- CAMBIA: está en las dos y el valor difiere. Es lo único que modifica algo ya congelado.

`traza.orden` se comprueba aparte: se quitan del orden actual las entradas nuevas y se exige que
lo que queda sea idéntico al orden congelado.

Uso, desde la raíz:  py -3 -B docs/datos/p12_20_diff_congelamiento.py
"""
import json
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))

SECCIONES = ("numeros", "estados", "referencias", "estados_blandos")


def _clave_traza(clave: str) -> str | None:
    if "traza[" not in clave:
        return None
    return clave.split("traza[", 1)[1].split("]", 1)[0]


def _clasificar(esperado: dict, obtenido: dict) -> dict:
    out = {"traza_nueva": set(), "campo_nuevo": [], "desaparece": [], "cambia": [],
           "orden_ok": None, "fallo": None, "n_descartes": None}
    claves_traza_ref = set()
    for seccion in SECCIONES:
        for clave in esperado.get(seccion, {}):
            k = _clave_traza(clave)
            if k:
                claves_traza_ref.add(k)
    for seccion in SECCIONES:
        e, o = esperado.get(seccion, {}), obtenido.get(seccion, {})
        for clave in sorted(set(e) | set(o)):
            if clave == "traza.orden":
                continue
            k = _clave_traza(clave)
            if clave not in e:
                if k and k not in claves_traza_ref:
                    out["traza_nueva"].add(k)
                else:
                    out["campo_nuevo"].append((seccion, clave, o[clave]))
            elif clave not in o:
                out["desaparece"].append((seccion, clave, e[clave]))
            elif e[clave] != o[clave]:
                out["cambia"].append((seccion, clave, e[clave], o[clave]))
    for seccion in SECCIONES:
        if "traza.orden" in esperado.get(seccion, {}):
            antes = esperado[seccion]["traza.orden"].split("|")
            ahora = [k for k in obtenido[seccion]["traza.orden"].split("|") if k in set(antes)]
            out["orden_ok"] = ahora == antes and set(antes) <= set(obtenido[seccion]["traza.orden"].split("|"))
    if esperado.get("trazas_en_fallo") != obtenido.get("trazas_en_fallo"):
        out["fallo"] = (esperado.get("trazas_en_fallo"), obtenido.get("trazas_en_fallo"))
    if esperado.get("n_descartes") != obtenido.get("n_descartes"):
        out["n_descartes"] = (esperado.get("n_descartes"), obtenido.get("n_descartes"))
    return out


def _bloques():
    from tests.freeze import test_freeze_connected as tc
    from tests.freeze import test_freeze_isolated as ti
    from tests.freeze import test_freeze_proyecto as tp

    yield "baseline.json", ti._build_all(), json.loads(ti.BASELINE.read_text(encoding="utf-8"))
    yield "baseline_connected.json", tc._build_all(), json.loads(tc.BASELINE.read_text(encoding="utf-8"))
    actual_p = {n: tp._instantanea(tp._disenar(p, g)) for n, (p, g, _) in tp.CASOS.items()}
    yield "baseline_proyecto.json", actual_p, json.loads(tp.BASELINE.read_text(encoding="utf-8"))


def _fmt(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def main() -> None:
    total = Counter()
    for nombre, actual, esperado in _bloques():
        print(f"\n## {nombre}\n")
        for caso in sorted(set(actual) | set(esperado)):
            if caso not in esperado or caso not in actual:
                print(f"### {caso}\n\n- caso {'NUEVO' if caso not in esperado else 'DESAPARECIDO'}\n")
                total["casos nuevos o desaparecidos"] += 1
                continue
            c = _clasificar(esperado[caso], actual[caso])
            vacio = not (c["traza_nueva"] or c["campo_nuevo"] or c["desaparece"] or c["cambia"]
                         or c["fallo"] or c["n_descartes"]) and c["orden_ok"] in (None, True)
            print(f"### {caso}\n")
            if vacio:
                print("- sin diferencias\n")
                continue
            ids = Counter(k.split("/")[-1] for k in c["traza_nueva"])
            if ids:
                print("- trazas nuevas: " + ", ".join(f"`{k}`" + (f" ×{n}" if n > 1 else "")
                                                      for k, n in sorted(ids.items())))
            nuevas_estado = [(cl, v) for s, cl, v in [] ]  # reservado
            if c["campo_nuevo"]:
                grupos = Counter(cl.split(".")[0] for _, cl, _ in c["campo_nuevo"])
                print("- campos nuevos (∅ → valor): " + ", ".join(f"`{g}.*` ×{n}" for g, n in sorted(grupos.items())))
            for s, cl, v in c["desaparece"]:
                print(f"- DESAPARECE [{s}] `{cl}` (era {_fmt(v)})")
            for s, cl, a, b in c["cambia"]:
                print(f"- CAMBIA [{s}] `{cl}`: {_fmt(a)} → {_fmt(b)}")
            if c["orden_ok"] is False:
                print("- ORDEN de las entradas existentes: CAMBIA")
            elif c["orden_ok"] is True and c["traza_nueva"]:
                print("- orden de las entradas existentes: idéntico (solo se intercalan las nuevas)")
            if c["fallo"]:
                print(f"- trazas_en_fallo: {_fmt(c['fallo'][0])} → {_fmt(c['fallo'][1])}")
            if c["n_descartes"]:
                print(f"- n_descartes: {c['n_descartes'][0]} → {c['n_descartes'][1]}")
            print()
            for k, n in ids.items():
                total[f"traza nueva {k}"] += n
            total["campos nuevos"] += len(c["campo_nuevo"])
            total["claves que desaparecen"] += len(c["desaparece"])
            total["claves que CAMBIAN"] += len(c["cambia"])
            for s, cl, a, b in c["cambia"]:
                total[f"cambia {cl.split('.')[-1]}: {a} → {b}"] += 1
            if c["orden_ok"] is False:
                total["casos con orden cambiado"] += 1
            if c["fallo"]:
                total["casos con trazas_en_fallo distinto"] += 1
            if c["n_descartes"]:
                total["casos con n_descartes distinto"] += 1
    print("\n## Resumen\n")
    for k, n in sorted(total.items()):
        print(f"- {k}: {n}")


if __name__ == "__main__":
    main()
