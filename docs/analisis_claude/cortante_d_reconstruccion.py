# -*- coding: utf-8 -*-
"""Reconstrucción INDEPENDIENTE del cortante longitudinal de la combinada a d de la cara.

Solo usa la biblioteca estándar para el cálculo. Del motor se LEEN únicamente los datos de
entrada (posiciones, cargas, momentos, anchos de columna, longitud y d); ni el diagrama ni
`critical_one_way_shear` intervienen. Sirve para contrastar la conciliación C1 de Codex
(`D:/zapata-codex/docs/decision_c1_cortante_longitudinal.md`) sin tocar el motor.

Modelo (el mismo que declara el motor, E.060 §15.10.3 «lineal» como hipótesis):
    w(x) = w0 + (w1 − w0)·x/L,  ∫w = ΣPi,  ∫x·w = Σ(Pi·xi + Mi)
    V(x) = ∫₀ˣ w − Σ_{xi ≤ x} Pi
Criterio a d (E.060 §15.5.2, §11.1.3, §11.1.3.1): a cada lado de cada columna, la sección a
d de la cara; si otra columna queda entre la cara y la sección, la cara (§11.1.3 c); si la
sección cae fuera de la zapata, no hay sección. Con w < 0 en algún extremo, máx |V|.
Uso: py -3 docs/analisis_claude/cortante_d_reconstruccion.py   (desde la raíz del worktree)
"""
from __future__ import annotations

import json
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))


def campo(L, cargas):
    P = sum(c[1] for c in cargas)
    xr = (sum(c[1] * c[0] for c in cargas) + sum(c[2] for c in cargas)) / P
    k, r = 2.0 * P / L, xr / L
    return k * (2.0 - 3.0 * r), k * (3.0 * r - 1.0)


def V(x, L, w0, w1, cargas):
    v = w0 * x + (w1 - w0) * x * x / (2.0 * L)
    return v - sum(c[1] for c in cargas if c[0] <= x + 1e-9)


def maximo_diagrama(L, w0, w1, cargas):
    """Máximo |V| muestreando los mismos puntos que el criterio anterior: extremos, ejes,
    caras y cortante nulo no hacen falta para el máximo con w ≥ 0 (|V| máximo en un eje)."""
    xs = [0.0, L] + [c[0] for c in cargas] + [c[0] + s * c[3] / 2 for c in cargas for s in (-1, 1)]
    return max(abs(V(min(max(x, 0.0), L), L, w0, w1, cargas)) for x in xs)


def a_d(L, d, cargas):
    w0, w1 = campo(L, cargas)
    if min(w0, w1) < -1e-9:
        return maximo_diagrama(L, w0, w1, cargas), "maximo_del_diagrama", None
    mejor = (0.0, None, None)
    for i, (x, P, M, b, et) in enumerate(cargas):
        for s, lado in ((-1, "izquierda"), (1, "derecha")):
            cara = x + s * b / 2
            sec = cara + s * d
            lo, hi = sorted((cara, min(max(sec, 0.0), L)))
            otra = any(j != i and (xj + bj / 2) > lo + 1e-9 and (xj - bj / 2) < hi - 1e-9
                       for j, (xj, _, _, bj, _) in enumerate(cargas))
            if otra:
                xx = min(max(cara, 0.0), L)
            elif sec < -1e-9 or sec > L + 1e-9:
                continue
            else:
                xx = sec
            v = abs(V(xx, L, w0, w1, cargas))
            if v > mejor[0]:
                mejor = (v, f"{et} {lado}{' (cara)' if otra else ''}", xx)
    return mejor[0], mejor[1], mejor[2]


def cargas_de(layout, combo):
    """Adaptador: lee del layout del motor posiciones, P, M y anchos (sin calcular nada)."""
    L = layout.longitudinal_length_m
    X = layout.longitudinal_direction == "X"
    out = []
    for c in layout.columns:
        cb = next(k for k in c.loads.factored if k.name == combo)
        pos = (c.placement.offset_x_m if X else c.placement.offset_y_m) + L / 2
        b = c.placement.column.bx_m if X else c.placement.column.by_m
        M = cb.Mx_kNm if X else cb.My_kNm
        out.append((pos, cb.P_kN, M, b, c.label))
    return L, out


if __name__ == "__main__":
    from engine.optimization.combined_generator import build_layout
    from tests.test_combined_footing_phase2 import _specs
    from tests.freeze.cases import COMBINED_CASES
    from tests.test_validacion_aragon_3_5_combinada import _geometria

    salida = {}
    # K1–K4 (freeze): d = h − recubrimiento − db/2 del propio caso (0,075 y 16 mm)
    for caso in COMBINED_CASES:
        lay = caso.layout
        d = caso.h_m - 0.075 - 0.016 / 2
        L, cs = cargas_de(lay, lay.columns[0].loads.factored[0].name)
        w0, w1 = campo(L, cs)
        v, donde, x = a_d(L, d, cs)
        salida[caso.name] = {"Vu_a_d_kN": v, "seccion": donde, "x_m": x, "max_diagrama_kN": maximo_diagrama(L, w0, w1, cs)}
    # Barrido B, geometría 7,2 × 4,2 × 0,65 (la única que cambia de aceptación)
    lay = build_layout(_specs(), 7.2, 4.2, 0.25)
    d = 0.65 - 0.075 - 0.016 / 2
    L, cs = cargas_de(lay, lay.columns[0].loads.factored[0].name)
    salida["B_7.2x4.2x0.65"] = dict(zip(("Vu_a_d_kN", "seccion", "x_m"), a_d(L, d, cs)))
    # Aragón §3.5, 7,20 × 4,20 × 0,75: las cinco combinaciones factorizadas (envolvente)
    from api import mapping, schemas
    from engine.domain.column import Column
    from engine.optimization.combined_generator import ColumnSpec
    from tests.test_validacion_aragon_3_5_combinada import _peticion

    r = _geometria(7.20, 4.20, 0.75)            # solo para LEER el d del motor
    req = schemas.CombinedDesignRequest(**_peticion((7.2, 7.2), (4.2, 4.2), (0.75, 0.75)))
    specs = [ColumnSpec(label=c.label, column=Column(shape="cuadrada", bx_m=0.5, by_m=0.5),
                        distance_from_first_m=c.distance_from_first_m, transverse_offset_m=0.0,
                        loads=mapping.build_loads(c.combinations, req.units, c.load_cases,
                                                  req.combination_definitions))
             for c in req.columns]
    lay = build_layout(specs, 7.2, 4.2, 0.25, "X")
    aragon = {}
    for combo in ("U1", "U2", "U3", "U4", "U5"):
        L, cs = cargas_de(lay, combo)
        w0, w1 = campo(L, cs)
        v, donde, x = a_d(L, r.d_bottom_m, cs)
        aragon[combo] = {"Vu_a_d_kN": v, "seccion": donde, "x_m": x,
                         "max_diagrama_kN": maximo_diagrama(L, w0, w1, cs)}
    salida["Aragon_3_5_7.2x4.2x0.75"] = {"d_m": r.d_bottom_m, "combinaciones": aragon,
                                         "motor_Vu_kN": r.shear_longitudinal.Vu_kN,
                                         "motor_phiVc_kN": r.shear_longitudinal.phi_Vc_kN}
    destino = pathlib.Path(__file__).with_name("cortante_d_resultados.json")
    destino.write_text(json.dumps(salida, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(salida, indent=1, ensure_ascii=False))
