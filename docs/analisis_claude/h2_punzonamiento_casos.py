# -*- coding: utf-8 -*-
"""H2 — análisis caso por caso de la excentricidad del cortante en punzonamiento.

NO modifica el motor ni su criterio. Instrumenta en MEMORIA (solo durante esta ejecución)
`check_punching_shear` en los dos módulos que la usan, registra exactamente las entradas
con que el motor verifica cada columna y, con la MISMA sección crítica y el MISMO campo de
presión de diseño, calcula qué daría referir el momento al centroide de la sección crítica.

Cuerpo libre (el de Codex, `D:/zapata-codex/docs/decision_h2_punzonamiento_centroides.md`,
para que los dos análisis sean comparables). Coordenadas del motor, origen en el centroide
de la zapata; S = centroide de las caras resistentes; C = eje de la columna:

    F = ∫[A] q dA,   Jx = ∫[A] x·q dA,   Jy = ∫[A] y·q dA      (A: área encerrada)
    M_Sx = Mux + P·(Cx − Sx) − (Jx − Sx·F)
    M_Sy = Muy + P·(Cy − Sy) − (Jy − Sy·F)

`P` es la carga que punzona (la de la columna); el campo lo produce `field_P_u_kN` (en la
combinada, la resultante de todas). Con sección cerrada y campo simétrico, M_S = M_col.
La verificación con momento usa la función del motor `check_punching_with_moment_transfer`
(γf/γv de la ec. 13-1, Jc de la sección), sin cambiar nada de ella.

Alcance: se analizan las llamadas que el motor HACE, es decir, con la combinación que el
motor elige para punzonamiento. Con el criterio alternativo podría gobernar otra; los casos
congelados tienen una sola combinación factorizada salvo donde se indica.
Uso: py -3 docs/analisis_claude/h2_punzonamiento_casos.py   (raíz del worktree)
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
sys.path.insert(0, str(RAIZ / "docs" / "practica"))

import engine.foundation.combined_solver as combinada  # noqa: E402
import engine.foundation.depth_solver as aislada  # noqa: E402
from engine.foundation.critical_section import build_critical_section  # noqa: E402
from engine.foundation.punching_moment_transfer import check_punching_with_moment_transfer  # noqa: E402
from engine.foundation.punching_shear import check_punching_shear as original  # noqa: E402
from engine.foundation.unilateral_contact import solve_unilateral_contact  # noqa: E402

REGISTRO: list[dict] = []
CASO = {"nombre": None}


def instrumentada(**kw):
    r = original(**kw)
    REGISTRO.append({"caso": CASO["nombre"], "kw": kw, "r": r})
    return r


aislada.check_punching_shear = instrumentada
combinada.check_punching_shear = instrumentada


def con_momento_local(kw: dict, r) -> dict:
    B, L, bx, by, d = kw["B_m"], kw["L_m"], kw["bx_m"], kw["by_m"], kw["d_m"]
    ox, oy = kw.get("offset_x_m", 0.0), kw.get("offset_y_m", 0.0)
    P = kw["P_u_column_kN"]
    sec = build_critical_section(B, L, bx, by, d, ox, oy)
    campo = solve_unilateral_contact(kw.get("field_P_u_kN") or P, B, L, kw.get("ex_m", 0.0), kw.get("ey_m", 0.0))
    F, Jx, Jy = campo.resultants_over_rectangle(sec.x_lo_m, sec.x_hi_m, sec.y_lo_m, sec.y_hi_m)
    Sx, Sy = sec.axis_x.centroid_m, sec.axis_y.centroid_m
    Mux, Muy = kw.get("Mux_kNm", 0.0), kw.get("Muy_kNm", 0.0)
    MSx = Mux + P * (ox - Sx) - (Jx - Sx * F)
    MSy = Muy + P * (oy - Sy) - (Jy - Sy * F)
    mt = check_punching_with_moment_transfer(
        Vu_kN=r.Vu_kN, Mux_kNm=MSx, Muy_kNm=MSy, bx_m=bx, by_m=by, d_m=d,
        Vc_kN=r.Vc_kN, phi=r.phi, section=sec,
    )
    return {
        "posicion": sec.position, "lados_recortados": sec.n_truncated_sides,
        "Vu_kN": r.Vu_kN, "phiVc_kN": r.phi_Vc_kN,
        "M_col_kNm": [Mux, Muy], "g_m": [Sx - ox, Sy - oy], "M_S_kNm": [MSx, MSy],
        # El aprovechamiento que GOBIERNA hoy: con momento de columna lo da §11.12.7
        # (`moment_transfer.ratio`); `r.ratio` es solo el cortante directo.
        "ratio_directo": r.ratio,
        "ratio_actual": r.moment_transfer.ratio if r.moment_transfer is not None else r.ratio,
        "estado_actual": r.status.value,
        "causa_actual": r.failure_cause.value if getattr(r, "failure_cause", None) else None,
        "ratio_centroide": mt.ratio, "estado_centroide": mt.status.value,
    }


def correr(nombre: str, fn) -> None:
    CASO["nombre"] = nombre
    try:
        fn()
    except Exception as exc:  # los casos que el motor rechaza antes de punzonar
        REGISTRO.append({"caso": nombre, "error": f"{type(exc).__name__}: {str(exc)[:120]}"})


if __name__ == "__main__":
    from tests.freeze import test_freeze_connected as fc
    from tests.freeze import test_freeze_isolated as fi
    from tests.freeze.cases import CASES, COMBINED_CASES, CONNECTED_CASES

    for c in CASES:
        correr(f"aislada/{c.name}", lambda c=c: fi._evaluate(c))
    for c in COMBINED_CASES:
        correr(f"combinada/{c.name}", lambda c=c: fi._solve_combined(c))
    for c in CONNECTED_CASES:
        correr(f"conectada/{c.name}", lambda c=c: fc._solve(c))
    # Ejercicios publicados (docs/practica)
    from e2_traza import resolver
    correr("practica/Wight_15-5_h36in", lambda: resolver(3.0, 480.0, 720.0))
    correr("practica/Wight_15-5_h40in", lambda: resolver(40 / 12, 480.0, 720.0))

    filas = []
    for e in REGISTRO:
        if "error" in e:
            filas.append({"caso": e["caso"], "error": e["error"]})
            continue
        fila = {"caso": e["caso"], **con_momento_local(e["kw"], e["r"])}
        filas.append(fila)
    destino = pathlib.Path(__file__).with_name("h2_punzonamiento_resultados.json")
    destino.write_text(json.dumps(filas, indent=1, ensure_ascii=False), encoding="utf-8")

    print(f"{'caso':58s} {'pos':9s} {'Vu':>9s} {'M_Sx':>9s} {'M_Sy':>9s} {'actual':>7s} {'centr.':>7s}  cambio")
    for f in filas:
        if "error" in f:
            continue
        cambio = "" if f["estado_actual"] == f["estado_centroide"] else f"{f['estado_actual']}→{f['estado_centroide']}"
        if abs(f["ratio_centroide"] - f["ratio_actual"]) < 5e-4 and not cambio:
            continue  # sin efecto: sección cerrada y campo simétrico
        print(f"{f['caso'][:58]:58s} {f['posicion'][:9]:9s} {f['Vu_kN']:9.1f} {f['M_S_kNm'][0]:9.1f} "
              f"{f['M_S_kNm'][1]:9.1f} {f['ratio_actual']:7.3f} {f['ratio_centroide']:7.3f}  {cambio}")
    sin_efecto = sum(1 for f in filas if "error" not in f and abs(f["ratio_centroide"] - f["ratio_actual"]) < 5e-4)
    print(f"\nLlamadas analizadas: {sum(1 for f in filas if 'error' not in f)}; sin efecto (|Δratio| < 5e-4): {sin_efecto}; "
          f"casos que el motor rechaza antes de punzonar: {sum(1 for f in filas if 'error' in f)}")
