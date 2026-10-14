"""H2: cuerpo libre local de punzonamiento referido al centroide resistente.

Equilibrio mecánico, con el campo común ya implementado. E.060 figura 11.12.7(b)
explicita el cambio de centro de momentos Mu - Vu*g en borde. Aprobado 2026-10-13.
"""
from __future__ import annotations

from dataclasses import dataclass

from engine.foundation.critical_section import CriticalSection
from engine.foundation.unilateral_contact import ContactFieldImpossible, solve_unilateral_contact


@dataclass(frozen=True)
class LocalPunchingEquilibrium:
    Mx_kNm: float
    My_kNm: float
    field_available: bool
    upward_local_resultant: bool
    equation_substituted: str


def local_punching_equilibrium(
    *, section: CriticalSection, P_column_kN: float, P_field_kN: float,
    B_m: float, L_m: float, ex_m: float, ey_m: float,
    column_x_m: float, column_y_m: float, M_column_x_kNm: float, M_column_y_kNm: float,
) -> LocalPunchingEquilibrium:
    sx, sy = section.axis_x.centroid_m, section.axis_y.centroid_m
    try:
        field = solve_unilateral_contact(P_field_kN, B_m, L_m, ex_m, ey_m)
        force, first_x, first_y = field.resultants_over_rectangle(
            section.x_lo_m, section.x_hi_m, section.y_lo_m, section.y_hi_m)
    except ContactFieldImpossible:
        return LocalPunchingEquilibrium(
            M_column_x_kNm, M_column_y_kNm, False, False,
            "H2: no existe un campo de presión de diseño en equilibrio sobre la huella; "
            "no se puede demostrar el momento del cuerpo libre local.")
    mx = M_column_x_kNm + P_column_kN * (column_x_m - sx) - (first_x - sx * force)
    my = M_column_y_kNm + P_column_kN * (column_y_m - sy) - (first_y - sy * force)
    # Mismo umbral de momento nulo que el ayudante de transferencia existente.
    mx = 0.0 if abs(mx) <= 1e-9 else mx
    my = 0.0 if abs(my) <= 1e-9 else my
    upward = force > P_column_kN + 1e-9
    note = (
        "H2: cuerpo libre local referido al CENTROIDE DE LAS CARAS RESISTENTES; "
        "M_S = M_col + P_col*(C-S) - (integral(x*q)-S*integral(q)). "
        f"P_col={P_column_kN:.6g} kN; P_campo={P_field_kN:.6g} kN; "
        f"C=({column_x_m:.6g},{column_y_m:.6g}) m; S=({sx:.6g},{sy:.6g}) m; "
        f"F_suelo={force:.6g} kN; primeros momentos suelo=({first_x:.6g},{first_y:.6g}) kN*m; "
        f"M_col=({M_column_x_kNm:.6g},{M_column_y_kNm:.6g}) kN*m; "
        f"M_S=({mx:.6g},{my:.6g}) kN*m. Cambio de centro: M_S=M_C-V_neto*g "
        "(E.060 figura 11.12.7(b)); la descarga y sus momentos usan el mismo campo unilateral."
    )
    if upward:
        note += (" Resultante local ascendente: el modelo de punzonamiento con cortante "
                 "descendente no demuestra este alcance; NO VERIFICADO si no gobierna un FAIL.")
    return LocalPunchingEquilibrium(mx, my, True, upward, note)
