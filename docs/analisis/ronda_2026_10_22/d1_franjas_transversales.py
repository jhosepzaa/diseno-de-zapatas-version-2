"""D-1 — franjas transversales de la zapata combinada: PROTOTIPO DE IMPACTO.

Análisis de la ronda del 2026-10-22 (`docs/decisiones_ronda_2026_10_22.md`). No modifica el
motor: usa sus funciones tal cual (`solve_combined_footing`, `design_flexure`,
`moment_at_critical_section`, `_steel_mass_kg`) y calcula al lado cada alternativa.

Casos: K1–K4 congelados (`tests/freeze/cases.py`) y dos demostraciones construidas sobre K2:
con momento transversal en C2 y con las columnas corridas en sentido transversal.

Uso, desde la raíz del repositorio:
    PYTHONIOENCODING=utf-8 py -3 -B docs/analisis/ronda_2026_10_22/d1_franjas_transversales.py
"""
from __future__ import annotations

import sys

sys.path.insert(0, ".")

from engine.domain.loads import LoadCaseSet
from engine.foundation.combined_solver import solve_combined_footing
from engine.foundation.flexure import design_flexure, moment_at_critical_section
from engine.optimization.combined_metrics import _steel_mass_kg
from engine.reinforcement.face_reinforcement import select_face_rebar
from tests.freeze.cases import COMBINED_CASES
from tests.freeze.test_freeze_isolated import CODE, CONTACT_MODEL

DENSIDAD_ACERO = 7850.0  # kg/m³, la misma de combined_metrics


def resolver(case, layout):
    return solve_combined_footing(
        layout, case.h_m, soil=case.soil, concrete=case.concrete, steel=case.steel,
        code=CODE, contact_model=CONTACT_MODEL, top_cover=case.top_cover,
    )


def longitud_union(intervalos):
    total, fin = 0.0, None
    for a, b in sorted(intervalos):
        if fin is None or a > fin:
            total, fin = total + (b - a), b
        elif b > fin:
            total, fin = total + (b - fin), b
    return total


def diseno(Mu, b, case, r, voladizo):
    return design_flexure(Mu, b_m=b, h_m=r.h_m, d_m=r.d_bottom_m, cantilever_m=voladizo,
                          fc_MPa=case.concrete.fc_MPa, fy_MPa=case.steel.fy_MPa,
                          bar_type=case.steel.bar_type, code=CODE)


def analizar(nombre, case, layout):
    r = resolver(case, layout)
    eje = r.longitudinal_direction
    transv = "Y" if eje == "X" else "X"
    W = r.L_m if transv == "Y" else r.B_m
    L = layout.longitudinal_length_m
    rec = r.bottom_face.cover_m
    tramo = max(W - 2 * rec, 0.0)
    rho, _ = CODE.rho_min_temperature(case.steel.fy_MPa, case.steel.bar_type)
    print(f"\n=== {nombre}")
    print(f"    L = {L:.2f} m · W = {W:.2f} m · h = {r.h_m:.2f} m · d = {r.d_bottom_m:.3f} m · "
          f"estado {r.overall_status.value} · masa de acero actual {_steel_mass_kg(r):.1f} kg")

    intervalos, As_franjas, Mu_banda, voladizo_max = [], 0.0, 0.0, 0.0
    for f in r.transverse_strips:
        col = next(k for k in layout.columns if k.label == f.column_label)
        b_col = layout.column_width_along(col, transv)
        s = col.offset_x_m if eje == "X" else col.offset_y_m
        intervalos.append((max(s - f.strip_width_m / 2, -L / 2), min(s + f.strip_width_m / 2, L / 2)))
        As_franjas += f.As_design_m2
        combo = max(col.loads.factored, key=lambda k: k.P_kN)
        print(f"  {f.column_label}: motor · {combo.name} P = {combo.P_kN:.0f} kN · voladizo "
              f"{f.cantilever_m:.3f} m · Mu = {f.Mu_kNm:.1f} kN·m · As = {f.As_design_m2 * 1e4:.2f} cm²")

        # D-1a: Mu = P·c²/(2W) no depende del ancho; el ancho solo cambia As_min.
        for etiqueta, b in (("ancho actual c + d", f.strip_width_m), ("ancho c + 2d", min(b_col + 2 * r.d_bottom_m, W))):
            Mu = (combo.P_kN / (b * W)) * b * f.cantilever_m ** 2 / 2
            res = diseno(Mu, b, case, r, f.cantilever_m)
            gob = "mínimo" if res.As_design_m2 <= res.As_min_m2 + 1e-12 else "flexión"
            print(f"     D-1a {etiqueta:18s} b = {b:.3f} m · Mu = {Mu:.1f} · As_req = "
                  f"{res.As_required_m2 * 1e4:.2f} · As_min = {res.As_min_m2 * 1e4:.2f} · "
                  f"As = {res.As_design_m2 * 1e4:.2f} cm² ({gob})")

        # D-1b: envolvente de TODAS las factorizadas, con la excentricidad transversal de la
        # carga de la columna: e = (M_transversal + P·desplazamiento)/P.
        off = col.offset_y_m if transv == "Y" else col.offset_x_m
        peor, cual = 0.0, ""
        for k in col.loads.factored:
            m_t = k.My_kNm if transv == "Y" else k.Mx_kNm
            e = (m_t + k.P_kN * off) / k.P_kN
            for vol, alto in ((W / 2 - off - b_col / 2, e >= 0), (W / 2 + off - b_col / 2, e < 0)):
                if vol > 0:
                    Mu = moment_at_critical_section(k.P_kN, abs(e), W, vol, near_high_edge=alto)
                    if Mu > peor:
                        peor, cual = Mu, f"{k.name}, e = {e:+.3f} m, voladizo {vol:.3f} m"
        print(f"     D-1b envolvente con e transversal: Mu = {peor:.1f} kN·m ({cual}) → "
              f"{100 * (peor / f.Mu_kNm - 1):+.1f} % frente al motor")

        # Para D-1a «banda en toda la longitud»: momento del plano en la cara, §15.4.1.
        Mu_banda += combo.P_kN * f.cantilever_m ** 2 / (2 * W)
        voladizo_max = max(voladizo_max, f.cantilever_m)

    # D-1a, opción de una sola banda en toda la longitud.
    res = diseno(Mu_banda, L, case, r, voladizo_max)
    print(f"  D-1a banda en toda la longitud: Mu = {Mu_banda:.1f} kN·m · As_req = "
          f"{res.As_required_m2 * 1e4:.2f} · As_min = {res.As_min_m2 * 1e4:.2f} · "
          f"As = {res.As_design_m2 * 1e4:.2f} cm² · masa transversal {res.As_design_m2 * tramo * DENSIDAD_ACERO:.1f} kg")

    # D-1c: mínimo de §9.7 en la longitud fuera de las franjas (unión, sin doble conteo).
    L_fuera = max(L - longitud_union(intervalos), 0.0)
    As_fuera = rho * L_fuera * r.h_m
    masa = As_fuera * tramo * DENSIDAD_ACERO
    rb = (select_face_rebar("inferior", As_fuera, width_m=L_fuera, h_m=r.h_m, cover_m=rec,
                            fy_MPa=case.steel.fy_MPa, fc_MPa=case.concrete.fc_MPa,
                            available_length_m=tramo) if L_fuera > 0 else None)
    print(f"  D-1c fuera de franjas: L_fuera = {L_fuera:.3f} m · ρ = {rho} · As_min = {As_fuera * 1e4:.2f} cm² "
          f"({rb.bar_designation + ' @ ' + format(rb.spacing_m * 100, '.0f') + ' cm' if rb else '—'}) · "
          f"+{masa:.1f} kg ({100 * masa / _steel_mass_kg(r):+.1f} % de la masa actual)")
    print(f"  Totales transversales: franjas actuales {As_franjas * tramo * DENSIDAD_ACERO:.1f} kg · "
          f"franjas + D-1c {(As_franjas * tramo * DENSIDAD_ACERO) + masa:.1f} kg")


for case in COMBINED_CASES:
    analizar(case.name, case, case.layout)

k2 = next(k for k in COMBINED_CASES if k.name.startswith("K2"))

# Demostración 1: My en C2 tal que e transversal = W/12 (dentro del núcleo, W/6).
cols = []
for col in k2.layout.columns:
    u = col.loads.factored[0]
    My = u.P_kN * k2.layout.L_m / 12 if col.label == "C2" else 0.0
    cols.append(col.model_copy(update={"loads": LoadCaseSet(
        service=col.loads.service, factored=[u.model_copy(update={"My_kNm": My})])}))
analizar("DEMO 1 · K2 con My(C2) = Pu·W/12", k2, k2.layout.model_copy(update={"columns": cols}))

# Demostración 2: columnas corridas 0,30 m en sentido transversal, sin momento.
cols = [col.model_copy(update={"placement": col.placement.model_copy(update={"offset_y_m": 0.30})})
        for col in k2.layout.columns]
analizar("DEMO 2 · K2 con columnas corridas 0,30 m transversalmente", k2, k2.layout.model_copy(update={"columns": cols}))
