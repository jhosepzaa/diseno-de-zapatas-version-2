"""Solver de zapata combinada — Fase 2.

E.060 §15.10.1 remite a "los requisitos de diseño apropiados de esta Norma". Este
módulo COMPONE esos requisitos; no introduce ecuaciones propias:

  - Momento en cualquier sección .......... §15.4.1, vía `analysis/beam_diagram.py`
  - Diseño de la sección a flexión ........ §10.2, vía `foundation/flexure.py`
  - Acero mínimo repartido en dos caras ... §10.5.4, vía `reinforcement/face_reinforcement.py`
  - Cortante unidireccional ............... ec. 11-3, vía `foundation/shear_oneway.py`
  - Punzonamiento por columna ............. §11.12, vía `foundation/punching_shear.py` (Fase 1C)
  - Presión de contacto ................... §15.2, vía `soil/contact_pressure.py`
  - Proporción de la zapata ............... E.050 art. 23.3

§15.10.2 prohíbe el Método Directo del Capítulo 13; no se usa.

LO QUE ES CRITERIO Y NO NORMA
=============================
El ancho de la franja transversal bajo cada columna. §15.4.4 reparte el acero de
la dirección corta de una zapata RECTANGULAR AISLADA, y no fija ancho de franja
para una zapata de varias columnas; §15.4 no lo cubre. El ancho «ancho de columna
más d/2 a cada lado» proviene de los apuntes de Aragón y se aplica **como criterio
de modelación declarado**, nunca como exigencia normativa.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from dataclasses import dataclass

from engine.analysis.beam_diagram import (
    BeamDiagram,
    PointLoad,
    build_beam_diagram,
    build_beam_diagram_from_field,
    critical_one_way_shear,
)
from engine.foundation.top_reinforcement import (
    TOP_REINFORCEMENT_DISCARD_REASON,
    TopCombo,
    TopDirectionResult,
    design_top_reinforcement,
    top_reinforcement_trace_entries,
)
from engine.foundation.unilateral_contact import ContactFieldImpossible, solve_unilateral_contact
from engine.foundation.element_section import element_section, element_section_trace_entry
from engine.foundation.strip_footing import (
    STRIP_NODES_NOTE,
    STRIP_PER_METER_NOTE,
    StripDeclaration,
    per_meter_transverse_demand,
    rigid_body_trace_entry,
    strip_as_combined_trace_entry,
    winkler_stiffness_trace_entry,
    wall_punching_trace_entry,
    wall_side_development_entry,
)
from engine.beam.beam_shear import BeamShearResult
from engine.foundation.depth_solver import (
    effective_qadm,
    seismic_reduction_unavailable,
    seismic_reduction_unavailable_note,
    soil_actions,
)
from engine.foundation.design_field import (
    DESIGN_FIELD_DISCARD_REASON,
    assess_design_field,
    design_field_trace_entry,
    uplift_trace_entry,
)
from engine.foundation.supported_element import (
    ANCHORAGE_DISCARD_REASON,
    anchorage_trace_entry,
    edge_stirrups_trace_entry,
)
from engine.foundation.combined_stability import (
    HYPOTHESES as STABILITY_HYPOTHESES,
    SEISMIC_HYPOTHESES as STABILITY_SEISMIC_HYPOTHESES,
    CombinedStabilityResult,
    check_combined_stability,
)
from engine.codes.base import IConcreteCode
from engine.codes.peru.e050_soils import (
    SHALLOW_FOUNDATION_EXCEEDED_NOTE,
    SHALLOW_FOUNDATION_READING,
    SHAPE_RATIO_EXCEEDED_NOTE,
    SHAPE_RATIO_READING,
    check_shallow_foundation,
    check_continuous_foundation,
    check_shape_ratio,
)
from engine.domain.combined_layout import (
    ColumnOnFooting,
    CombinedFootingLayout,
)
from engine.domain.loads import LoadCombination
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.flexure import design_flexure, fy_threshold_trace_entry, moment_at_critical_section
from engine.foundation.punching_shear import (
    PUNCHING_FAILURE_DESCRIPTIONS,
    PunchingShearResult,
    check_punching_shear,
)
from engine.foundation.self_weight import (
    compute_self_weight, compute_self_weight_tee, weight_components_kN, surcharge_applies, surcharge_trace_entry, surface_surcharge_kN,
)
from engine.soil.contact_pressure import (
    EFFECTIVE_AREA_CANNOT_AFFIRM_NOTE,
    contact_pressure_equation_symbolic,
)
from engine.foundation.shear_oneway import (
    ShearOneWayResult,
    check_shear_oneway,
    shear_force_at_d_from_face,
)
from engine.reinforcement.declared_reinforcement import DECLARED_DISCARD, DeclaredFaces, declared_failure
from engine.analysis.winkler_beam import (
    WINKLER_NOTE, WinklerDeclaration, build_beam_diagram_winkler, concrete_modulus_MPa, gross_inertia_m4, solve_winkler,
)
from engine.foundation.tee_section import (
    TEE_NOTE, TEE_STIRRUP_NOTE, TeeSection, design_flexure_tee, tee_phi_Mn_kNm,
)
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.foundation.flexure import nominal_flexural_strength_kNm
from engine.reinforcement.face_reinforcement import (
    TWO_FACE_MIN_REFERENCE,
    FaceRebar,
    TopCoverDeclaration,
    select_face_rebar,
    two_face_minimum,
)
from engine.results.calculation_trace import CalculationTrace, CalculationTraceEntry
from engine.results.limitations import collect_applicable_limitations
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import ContactPressureModel, ContactPressureResult
from engine.soil.eccentricity import AXIS_CONVENTION_NOTE, compute_total_eccentricity
from engine.soil.foundation_depth import check_foundation_depth
from engine.soil.pressure_basis import convert_pressure
from engine.soil.pressure_breakdown import ServicePressureBreakdown, service_pressure_breakdown

# CRITERIO DE MODELACIÓN, no norma. Ver el encabezado del módulo.
#
# C-V — CERRADA el 2026-09-20 (decisión 6). El criterio adoptado es el que ya estaba, y lo
# que se cierra es su ESTATUTO: deja de ser un pendiente ambiguo y pasa a ser un límite de
# alcance declarado. `Vn = Vc + Vs` no se implementa como parche; admitirlo es una decisión
# de ingeniería nueva, con sus tres preguntas normativas previas sin resolver (ramas y
# separación transversal, alcance de §11.12.3 y sección crítica de §15.5.2).
#
# Lo que esto obliga a decir, y que la nota de abajo dice: el resultado NO es una
# verificación completa del modelo de cortante de E.060. Es más estricto que la norma, de
# modo que ninguna geometría se acepta por error —solo se pierden algunas por exceso de
# rigor—, pero presentarlo como «cumple E.060 §11» sería afirmar de más.
CONCRETE_ONLY_SHEAR_CRITERION = (
    "Criterio del programa (C-V), CERRADO el 2026-09-20: el cortante longitudinal de la zapata "
    "combinada se verifica con la resistencia del CONCRETO SOLO; si Vu > φVc la verificación es "
    "FAIL. NO ES UNA VERIFICACIÓN COMPLETA DEL MODELO DE CORTANTE DE E.060: la norma admite "
    "Vn = Vc + Vs —§11.12.1.1 remite a §11.1–11.5 y §11.12.3 admite refuerzo de cortante en "
    "zapatas—, y el aporte de estribos queda FUERA DEL ALCANCE de esta versión. El criterio es "
    "más estricto que la norma: puede descartar geometrías que E.060 admitiría con refuerzo, "
    "pero no puede aceptar ninguna que no cumpla. Ampliarlo a Vn = Vc + Vs es una decisión de "
    "ingeniería abierta, no un pendiente de implementación "
    "(docs/auditoria_cv_cortante_longitudinal_combinada.md)."
)

ENVELOPE_DESIGN_NOTE = (
    "ENVOLVENTE DE COMBINACIONES. Cada efecto longitudinal se diseña para SU combinación "
    "factorizada más desfavorable, que puede no ser la misma: el momento positivo (cara "
    "inferior), el negativo (cara superior) y el cortante se toman cada uno de la "
    "combinación que lo hace máximo. E.060 §9.2 da la resistencia requerida «como mínimo» "
    "para cada combinación, y §9.1 exige φRn ≥ Ru en todas; tomar los tres efectos de una "
    "sola combinación puede dejar sin cubrir el que gobierna otra."
)

TRANSVERSE_SHEAR_NOTE = (
    "CORTANTE UNIDIRECCIONAL TRANSVERSAL. E.060 §15.5.1 remite al §11.12, y §11.12.1.1 "
    "describe el comportamiento COMO VIGA ANCHA: «Cada sección crítica que debe "
    "investigarse se extiende en un plano a través del ancho total del elemento». Por eso "
    "el ancho resistente es la LONGITUD COMPLETA de la zapata en ese plano —no el ancho de "
    "la franja transversal, que es un criterio de reparto del acero y no una sección "
    "resistente— y Vu se obtiene integrando la presión sobre toda el área que queda fuera "
    "de la sección crítica. La sección crítica está a d de la cara de la columna "
    "(§15.5.2, que remite a las secciones de §15.4.2)."
)

TRANSVERSE_SHEAR_PRESSURE_NOTE = (
    "La presión es la NETA FACTORIZADA de la resultante de todas las columnas, reducida al "
    "centroide de la zapata con el término P_i·offset_i de cada carga descentrada: la misma "
    "reducción que usa la presión de contacto. No se usa la presión de franja "
    "P_columna/(ancho_franja·dim), que es un criterio de reparto tomado de los apuntes y no "
    "describe el campo real bajo el plano crítico."
)

TRANSVERSE_SHEAR_SECTION_NOTE = (
    "Con varias columnas, el plano crítico que gobierna es el que deja MÁS área fuera de "
    "él, es decir el de la columna con el voladizo transversal mayor. Se evalúan los dos "
    "lados de cada columna y todas las combinaciones factorizadas, y manda el peor Vu."
)

TRANSVERSE_STRIP_EXTENSION_FACTOR = 0.5
TRANSVERSE_STRIP_NOTE = (
    "Ancho de la franja transversal = lado de la columna paralelo al eje longitudinal + d/2 a "
    "cada lado, sin pasar del largo de la zapata (OV-1, 2026-10-29). Es un CRITERIO DE "
    "MODELACIÓN del programa, adoptado por el proyectista (decisión D-1a, 2026-10-22), NO una "
    "exigencia normativa: E.060 §15.10.1 remite a «los requisitos de diseño apropiados» y no fija ancho de "
    "franja para zapatas de varias columnas, y §15.4.4.2 reparte la dirección corta de una "
    "zapata con UNA sola columna. El momento de la franja no depende de este ancho —toda la "
    "carga de la columna se reparte en ella—: el ancho fija el acero mínimo de la franja y "
    "dónde se concentra el refuerzo. La misma cifra aparece en los apuntes de Aragón §3.5, que "
    "son benchmark del programa y no su fuente."
)


TRANSVERSE_STRIP_ECCENTRICITY_NOTE = (
    "Momento de la franja con la carga de SU columna en equilibrio (decisión D-1b, "
    "2026-10-22): envolvente de todas las combinaciones factorizadas y de los dos voladizos, "
    "con la excentricidad transversal e = (M_transversal + P·desplazamiento)/P y el campo de "
    "presión de `moment_at_critical_section` (contacto total o bloque triangular), el mismo de "
    "la zapata aislada. Hasta entonces se tomaba solo la combinación de mayor P con la carga "
    "uniforme, que ignoraba el momento transversal (del lado inseguro) y el desplazamiento "
    "(del lado conservador). Hipótesis que se mantiene: toda la carga de la columna se reparte "
    "en su franja."
)
TRANSVERSE_STRIP_IMPOSSIBLE_NOTE = (
    "En alguna combinación la carga de la columna cae fuera de la franja (|e| ≥ W/2): ningún "
    "campo de compresiones la equilibra y el momento de esa combinación no puede demostrarse. "
    "La franja queda NO VERIFICADA."
)


def _transverse_strip_moment(
    col: ColumnOnFooting, transversal: str, dim_transversal: float, b_col: float,
    ancho_franja: float, off: float, cants: tuple[float, float],
) -> tuple[LoadCombination, float, float, float, str, list[str]]:
    """Momento de diseño de la franja de `col` (decisión D-1b, 2026-10-22).

    Devuelve (combinación, voladizo, Mu, e, lado, combinaciones imposibles). Con e = 0 se
    escribe la forma cerrada de siempre, que es la misma solución del campo uniforme: así
    las geometrías sin excentricidad transversal no se mueven ni un bit."""
    peor: tuple | None = None
    imposibles: list[str] = []
    for combo in col.loads.factored:
        if combo.P_kN <= 0.0:
            continue
        m_t = combo.My_kNm if transversal == "Y" else combo.Mx_kNm
        e = (m_t + combo.P_kN * off) / combo.P_kN
        if abs(e) >= dim_transversal / 2.0:
            imposibles.append(combo.name)
            continue
        # (voladizo, ¿del lado del borde de mayor presión?, rótulo): el primero es el del
        # lado positivo del eje transversal, como en el cortante transversal (H2).
        lados = (
            (cants[1], e >= 0.0, f"lado +{transversal}"),
            (cants[0], e < 0.0, f"lado −{transversal}"),
        )
        for voladizo, alto, rotulo in lados:
            if voladizo <= 0.0:
                continue
            if e == 0.0:
                q_franja = combo.P_kN / (ancho_franja * dim_transversal)
                Mu = q_franja * ancho_franja * voladizo**2 / 2.0
            else:
                Mu = moment_at_critical_section(
                    combo.P_kN, abs(e), dim_transversal, voladizo, near_high_edge=alto
                )
            if peor is None or Mu > peor[2]:
                peor = (combo, voladizo, Mu, e, rotulo)
    if peor is None:
        # Sin combinación de compresión con voladizo positivo: el tratamiento de siempre con
        # la de mayor P, para no cambiar ese caso degenerado.
        combo = max(col.loads.factored, key=lambda c: c.P_kN)
        voladizo = max(cants)
        q_franja = combo.P_kN / (ancho_franja * dim_transversal)
        return combo, voladizo, q_franja * ancho_franja * voladizo**2 / 2.0, 0.0, "sin excentricidad", imposibles
    return (*peor, imposibles)


# Decisión del proyectista (2026-11-10, ensayo real de V3): la franja transversal de una columna lleva
# también lo que una viga de conexión entrega en su misma posición. El nudo de la viga es la diferencia
# entre la carga corregida del eje y la de la columna, no una carga física: solo, su P cambia de signo
# y su momento no tiene campo que lo equilibre. Sumado, la franja ve la carga corregida del eje, como la
# zapata interior de una conectada.
BEAM_NODE_STRIP_NOTE = (
    "La franja lleva la carga de la columna MÁS lo que entregan las vigas de conexión en su misma posición "
    "({nudos}): la carga corregida del eje. Decisión del proyectista (2026-11-10); criterio del programa, no "
    "exigencia de la norma."
)


AXIS_ROW_STRIP_NOTE = (
    "V3-g A (decisión del proyectista, 2026-11-10): la columna está en una fila con una viga de conexión a cada "
    "lado. En la dirección de las vigas la fila se diseña con el diagrama del cuerpo rígido de su eje (entradas "
    "axis_row_*), que ve la otra columna de la fila y el momento negativo entre ellas; una franja en voladizo con "
    "la carga de una sola columna no los ve."
)
AXIS_ROW_SHEAR_NOTE = (
    "Todas las columnas están en filas diseñadas con el diagrama de su eje (V3-g A): el cortante en esa dirección "
    "es el de las entradas axis_row_shear_*, a d de las caras. Esta entrada no verifica nada."
)


def _disenar_fila(fila, trace, descartar, *, h_m, d_bottom, d_top, cover_bottom_m, cover_top_m, concrete, steel,
                  code, hook, dim_transversal) -> None:
    """Flexión (cara inferior y superior) y cortante de una fila con el diagrama de su eje (V3-g A)."""
    from engine.foundation.shear_oneway import check_shear_oneway

    dem = fila.demand(d_bottom)
    ancho = dem["width_m"]
    e0, e1 = dem["edges"]

    def disponible(s, cover):
        return max(min(s - e0, e1 - s) - cover, 0.0)

    for cara, clave, d_m, cover in (("inferior", "Mu_pos", d_bottom, cover_bottom_m),
                                     ("superior", "Mu_neg", d_top, cover_top_m)):
        Mu, combo, s = dem[clave]
        if cara == "superior" and Mu <= 0.0:
            continue
        s = s if s is not None else 0.5 * (e0 + e1)
        res = design_flexure(
            Mu, b_m=ancho, h_m=h_m, d_m=d_m, cantilever_m=min(s - e0, e1 - s),
            fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, bar_type=steel.bar_type, code=code,
            rho_min_fy_MPa=steel.rho_min_fy_MPa,
        )
        rb = select_face_rebar(
            cara, res.As_design_m2, width_m=ancho, h_m=h_m, cover_m=cover, fy_MPa=steel.fy_MPa,
            fc_MPa=concrete.fc_MPa, available_length_m=disponible(s, cover),
            hook_type=hook if cara == "inferior" else "ninguno",
        ) if res.As_design_m2 == res.As_design_m2 else None
        estado = rb.status if rb is not None else res.status
        ident = f"axis_row_flexure_{'bottom' if cara == 'inferior' else 'top'}_{fila.label}"
        trace.add(CalculationTraceEntry(
            id=ident,
            description=f"Flexión de la {fila.label} de la combinada, cara {cara}, con el diagrama del eje",
            equation_symbolic="Mu = extremo de M(s) del eje en las caras de las columnas y entre ellas; b = ancho del tramo",
            equation_substituted=(
                f"Mu = {Mu:.2f} kN·m en s = {s:.3f} m ({combo or '—'}), b = {ancho:.3f} m, d = {d_m:.4f} m "
                f"-> As = {res.As_design_m2 * 1e4:.2f} cm²"
                + (f" -> {rb.bar_designation} @ {rb.spacing_m * 100:.1f} cm" if rb else "")
            ),
            result_value=res.As_design_m2 * 1e4, result_unit="cm²",
            hypotheses=[AXIS_ROW_STRIP_NOTE] + ([rb.note, rb.development_note] if rb else []),
            governing_combo=combo,
            code_name="E.060", code_reference="§15.4.2 (sección crítica en la cara); §10.2; §10.5.4",
            status=estado,
        ))
        if estado is CheckStatus.FAIL:
            motivo = "sección insuficiente"
            aspecto = "seccion"
            if rb is not None and not rb.development_ok:
                aspecto = "longitud_desarrollo"
                motivo = (f"longitud de desarrollo insuficiente ({rb.ld_required_m * 100:.1f} cm exigidos frente a "
                          f"{rb.ld_available_m * 100:.1f} cm disponibles)")
            elif rb is not None and not rb.spacing_ok:
                motivo, aspecto = "separación por encima del límite de §10.5.4", "separacion"
            descartar(ident, aspecto, fila.label, f"Fila {fila.label} de la combinada, cara {cara}: {motivo}.")

    Vu, combo, s = dem["Vu"]
    corte = check_shear_oneway(Vu, concrete.fc_MPa, bw_m=ancho, d_m=d_bottom, code=code)
    ident = f"axis_row_shear_{fila.label}"
    trace.add(CalculationTraceEntry(
        id=ident,
        description=f"Cortante de la {fila.label} de la combinada con el diagrama del eje",
        equation_symbolic="Vu = máx |V(s)| del eje a d de las caras de las columnas; b_w = ancho del tramo",
        equation_substituted=(
            f"Vu = {Vu:.2f} kN en s = {s if s is not None else float('nan'):.3f} m ({combo or '—'}), "
            f"b_w = {ancho:.3f} m | {corte.equation_substituted}"
        ),
        result_value=corte.Vu_kN, result_unit="kN",
        hypotheses=[AXIS_ROW_STRIP_NOTE, "E.060 §11.5.6.1(a) exime a losas y zapatas del refuerzo mínimo de cortante."],
        governing_combo=combo,
        code_name="E.060", code_reference=f"§15.5.2 -> §11.12.1.1; Vc por {corte.code_reference}",
        status=corte.status,
    ))
    if corte.status is CheckStatus.FAIL:
        descartar(ident, "concreto_solo", fila.label,
                  f"Cortante de la fila {fila.label}: Vu = {corte.Vu_kN:.1f} kN > φVc = {corte.phi_Vc_kN:.1f} kN.")


def _nudos_de_viga_por_columna(layout) -> dict[str, list]:
    """{columna: nudos de viga en su misma posición}. Un nudo sin columna debajo conserva su franja."""
    salida: dict[str, list] = {}
    for n in layout.columns:
        if not n.beam_connection:
            continue
        debajo = next(
            (c for c in layout.columns if not c.beam_connection
             and abs(c.offset_x_m - n.offset_x_m) < 1e-9 and abs(c.offset_y_m - n.offset_y_m) < 1e-9),
            None,
        )
        if debajo is not None:
            salida.setdefault(debajo.label, []).append(n)
    return salida


def _con_nudos(col, nudos):
    """La columna con las cargas factorizadas de sus nudos sumadas, combinación por combinación."""
    def suma(k):
        otras = [next(q for q in n.loads.factored if q.name == k.name) for n in nudos]
        return k.model_copy(update={
            campo: getattr(k, campo) + sum(getattr(q, campo) for q in otras)
            for campo in ("P_kN", "Mx_kNm", "My_kNm", "Hx_kN", "Hy_kN")
        } | {"composition": None})
    return col.model_copy(update={"loads": col.loads.model_copy(update={"factored": [suma(k) for k in col.loads.factored]})})


def _longitud_union(intervalos: list[tuple[float, float]]) -> float:
    """Longitud de la unión de intervalos [a, b], sin contar dos veces los solapes."""
    total, fin = 0.0, None
    for a, b in sorted(intervalos):
        if fin is None or a > fin:
            total, fin = total + (b - a), b
        elif b > fin:
            total, fin = total + (b - fin), b
    return total


def _transverse_outside_strips(
    layout, tiras, transversal: str, dim_transversal: float, h_m: float, cover_m: float,
    concrete, steel, code, hook_type: str = "ninguno", extra_intervals: list | None = None,
    declared=None,
) -> "TransverseOutsideStrips | None":
    """D-1c: el mínimo de §15.10.4 → §10.5.4 → §9.7 en la longitud fuera de las franjas."""
    from engine.reinforcement.rebar_geometry import development_length_available

    largo = layout.longitudinal_length_m
    por_etiqueta = {c.label: c for c in layout.columns}
    intervalos = []
    for t in tiras:
        col = por_etiqueta[t.column_label]
        s = col.offset_x_m if layout.longitudinal_direction == "X" else col.offset_y_m
        intervalos.append((max(s - t.strip_width_m / 2.0, -largo / 2.0), min(s + t.strip_width_m / 2.0, largo / 2.0)))
    intervalos += list(extra_intervals or [])
    L_fuera = largo - _longitud_union(intervalos)
    if L_fuera <= 1e-9:
        return None
    rho, _ = code.rho_min_temperature(steel.rho_min_fy_MPa, steel.bar_type)
    As_min = rho * L_fuera * h_m
    # Longitud disponible: la de la columna más restrictiva, sin cara gobernante.
    disponible = min(
        development_length_available(
            (
                dim_transversal / 2.0 + (c.offset_y_m if transversal == "Y" else c.offset_x_m)
                - layout.column_width_along(c, transversal) / 2.0,
                dim_transversal / 2.0 - (c.offset_y_m if transversal == "Y" else c.offset_x_m)
                - layout.column_width_along(c, transversal) / 2.0,
            ),
            layout.column_width_along(c, transversal), cover_m,
        )[1]
        for c in layout.columns
    )
    rb = select_face_rebar(
        "inferior", As_min, width_m=L_fuera, h_m=h_m, cover_m=cover_m,
        fy_MPa=steel.fy_MPa, fc_MPa=concrete.fc_MPa, available_length_m=disponible,
        hook_type=hook_type, declared=declared,
    )
    return TransverseOutsideStrips(
        length_m=L_fuera, rho_min=rho, As_min_m2=As_min, rebar=rb, status=rb.status,
    )


class FaceDesign(BaseModel):
    """Diseño a flexión de una cara en la dirección longitudinal."""

    face: str
    Mu_kNm: float
    x_m: float = Field(..., description="Sección donde actúa el momento de diseño")
    width_m: float
    d_m: float
    cover_m: float
    As_required_m2: float
    As_min_m2: float
    As_design_m2: float
    min_governed_by: str
    rebar: "FaceRebar | None" = None
    status: CheckStatus
    note: str


class CombinedDiscardRecord(BaseModel):
    """Fase 2. Qué verificación produjo un motivo de descarte de la combinada.

    Va alineado 1:1 con `discard_reasons` (mismo orden). El texto no cambia: es la categoría
    global que agrupan la API, los informes y los golden cases. Aquí se añade lo que el texto
    no dice de forma estable: la entrada de traza, el elemento (cara o columna) y el aspecto
    concreto que falló. Todos los campos son texto: no alteran el congelamiento."""

    check_id: str = Field(..., description="id de la entrada de traza que motiva el descarte")
    aspect: str = Field(..., description="aspecto concreto: seccion, longitud_desarrollo, ...")
    element: str | None = Field(default=None, description="cara o columna afectada")
    text: str = Field(..., description="el motivo de descarte, idéntico a discard_reasons")


class TransverseStrip(BaseModel):
    """Franja transversal bajo una columna."""

    column_label: str
    strip_width_m: float
    cantilever_m: float
    Mu_kNm: float
    As_required_m2: float
    As_min_m2: float
    As_design_m2: float
    rebar: "FaceRebar | None" = None
    status: CheckStatus
    criterion_note: str


TRANSVERSE_OUTSIDE_NOTE = (
    "Acero transversal mínimo fuera de las franjas (decisión D-1c, 2026-10-22). E.060 §15.10.4 "
    "exige en las zapatas combinadas el refuerzo mínimo de §10.5.4, y §10.5.4 lo pide «en la "
    "dirección de la luz» con la cuantía de §9.7: la dirección transversal trabaja a flexión "
    "(voladizos), de modo que también la tiene. Se dispone en la cara inferior, sobre la "
    "longitud que no cubre la unión de las franjas, con As = ρ(§9.7.2)·L_fuera·h —la misma "
    "sección bruta que el mínimo de cada franja—. Interpretación declarada: la «dirección de la "
    "luz» incluye la transversal. Separación máxima de §10.5.4. Desarrollo exigido por §9.7.6 "
    "con `development_length_available` sin cara gobernante —esa zona no tiene demanda de "
    "momento propia: toda la carga de cada columna va a su franja—, en la columna más "
    "restrictiva."
)


class TransverseOutsideStrips(BaseModel):
    """Acero transversal mínimo en la longitud no cubierta por las franjas (D-1c)."""

    length_m: float = Field(..., description="Longitud de zapata fuera de la unión de las franjas")
    rho_min: float
    As_min_m2: float
    rebar: "FaceRebar | None" = None
    status: CheckStatus
    note: str = TRANSVERSE_OUTSIDE_NOTE


class CombinedFootingResult(BaseModel):
    B_m: float
    L_m: float
    h_m: float
    d_bottom_m: float
    d_top_m: float
    longitudinal_direction: str

    shape_ratio: float
    shape_ok: bool

    contact_pressure: ContactPressureResult
    contact_combo: str
    diagram: BeamDiagram
    diagram_combo: str

    bottom_face: FaceDesign
    top_face: FaceDesign | None = Field(
        default=None,
        description=(
            "None si ningún diagrama del acero superior produce momento negativo y no hay "
            "levantamiento sísmico (§21.12.2.4: entonces se dispone el mínimo)"
        ),
    )
    top_reinforcement_transverse: TopDirectionResult | None = Field(
        default=None,
        description=(
            "TBD-C16 en la combinada (2026-11-05): acero superior TRANSVERSAL, con el mismo "
            "modelo que la aislada (P12-14 a P12-19). None si no se requiere y no falta dato."
        ),
    )
    transverse_strips: list[TransverseStrip]
    transverse_outside_strips: TransverseOutsideStrips | None = Field(
        default=None,
        description="D-1c: mínimo de §15.10.4 fuera de las franjas; None si las franjas cubren todo",
    )
    shear_longitudinal: ShearOneWayResult
    shear_reinforcement: "BeamShearResult | None" = Field(
        default=None,
        description=(
            "SIEMPRE None (C-V). La combinada verifica el cortante longitudinal con el concreto "
            "solo y no dimensiona refuerzo de cortante. El campo se conserva por compatibilidad "
            "del contrato; ver CONCRETE_ONLY_SHEAR_CRITERION."
        ),
    )
    punching: list[PunchingShearResult]
    stability: "CombinedStabilityResult | None" = Field(
        default=None,
        description=(
            "Pendiente 7: deslizamiento y volcamiento de la zapata combinada. None cuando "
            "ninguna combinación de servicio declara fuerza horizontal; entonces el momento de "
            "las columnas queda acotado por la exigencia de núcleo central de la presión de "
            "contacto y no se añade ninguna entrada."
        ),
    )

    tee_section: "TeeSection | None" = Field(
        default=None, description="M3 (2026-11-23): sección T invertida; None = rectangular.")
    service_pressure_breakdown: ServicePressureBreakdown | None = Field(
        default=None,
        description="M10 (2026-11-23): desglose de la presión de servicio gobernante. Presentación.",
    )

    overall_status: CheckStatus
    discard_reasons: list[str]
    discard_records: list[CombinedDiscardRecord] = Field(
        default_factory=list,
        description="Fase 2: verificación, aspecto y elemento de cada motivo de discard_reasons",
    )
    trace: CalculationTrace


def _combo_by_name(col: ColumnOnFooting, name: str, factored: bool) -> LoadCombination | None:
    fuente = col.loads.factored if factored else col.loads.service
    for c in fuente:
        if c.name == name:
            return c
    return None


def _diagram_for(
    layout: CombinedFootingLayout, combo_name: str, factored: bool
) -> BeamDiagram | None:
    """Diagrama LINEAL de una combinación concreta. Devuelve None si la combinación no
    existe como factorizada/servicio en las columnas."""
    cargas = _cargas_del_diagrama(layout, combo_name, factored)
    if cargas is None:
        return None
    return build_beam_diagram(
        layout.longitudinal_length_m, layout.transverse_width_m, cargas
    )


def _cargas_del_diagrama(
    layout: CombinedFootingLayout, combo_name: str, factored: bool
) -> list[PointLoad] | None:
    direccion = layout.longitudinal_direction
    cargas: list[PointLoad] = []
    for col in layout.columns:
        combo = _combo_by_name(col, combo_name, factored)
        if combo is None:
            return None
        # El momento que flexiona EN la dirección analizada: Mx si es X, My si es Y
        # (convención E.050 art. 28.1).
        M = combo.Mx_kNm if direccion == "X" else combo.My_kNm
        cargas.append(
            PointLoad(
                label=col.label,
                position_m=layout.longitudinal_position_m(col),
                P_kN=combo.P_kN,
                M_kNm=M,
                # Fase 13 (D13-2 A): las «caras» del diagrama son las de la sección del elemento
                # (el punto medio entre eje y cara en un muro de albañilería).
                width_m=_ancho_seccion(col, direccion),
            )
        )
    return cargas


def _ancho_seccion(col: ColumnOnFooting, direccion: str) -> float:
    """Dimensión, en `direccion`, de la sección desde la que se miden flexión y cortante
    (`element_section`). Para COLUMNA y PLACA es la de la columna, sin cambio."""
    sec = element_section(col.placement.column)
    return sec.bx_m if direccion == "X" else sec.by_m


@dataclass(frozen=True)
class _DiagramasDeCombinacion:
    inferior: BeamDiagram       # acero inferior, cortante y diagrama mostrado
    superior: BeamDiagram | None  # acero superior; None = falta el factor de CM (P12-15)
    despega: bool


def _diagramas_factorizados(
    layout: CombinedFootingLayout, combo_name: str, W_total_kN: float,
    dead_load_factor: float | None, winkler: tuple | None = None,
) -> _DiagramasDeCombinacion | None:
    """TBD-C16 en la combinada (decisión del proyectista, 2026-11-05).

    - Contacto total del campo de diseño: el diagrama lineal de siempre, el mismo para las dos
      caras. El peso cancela con su propia reacción y M⁻ no depende del factor.
    - Despegue: la reacción es la marginal del contacto unilateral.
      - Acero inferior y cortante: campo de las cargas factorizadas SIN peso propio, el mismo
        criterio que el campo de diseño de la aislada.
      - Acero superior (P12-14 A): campo con Pu + f_CM·W, el peso en el centroide, y el peso
        factorizado como carga descendente uniforme. Sin f_CM (modo directo sin declararlo,
        P12-15) no se puede calcular: `superior = None`.
    """
    cargas = _cargas_del_diagrama(layout, combo_name, factored=True)
    if cargas is None:
        return None
    Llong, ancho = layout.longitudinal_length_m, layout.transverse_width_m
    eje = layout.longitudinal_direction
    P = sum(c.P_kN for c in cargas)
    if winkler is not None and P > 0.0:
        # M4-4: con Winkler declarado, el diseño longitudinal usa SOLO su diagrama. Sin peso propio para el acero
        # inferior y el cortante, como el campo de diseño; con despegue, el del acero superior lleva el peso
        # factorizado como carga descendente (P12-14 A), y sin f_CM no se puede calcular (P12-15).
        declaracion, EI = winkler
        inferior, sol = build_beam_diagram_winkler(Llong, ancho, cargas, EI, declaracion.k_s_kNm3)
        despega = not all(sol.in_contact)
        if not despega:
            return _DiagramasDeCombinacion(inferior, inferior, False)
        if dead_load_factor is None:
            return _DiagramasDeCombinacion(inferior, None, True)
        superior, _ = build_beam_diagram_winkler(Llong, ancho, cargas, EI, declaracion.k_s_kNm3,
                                                 distributed_down_kNm=dead_load_factor * W_total_kN / Llong)
        return _DiagramasDeCombinacion(inferior, superior, True)
    if P <= 0.0:
        lineal = build_beam_diagram(Llong, ancho, cargas)  # lanza el ValueError de siempre
        return _DiagramasDeCombinacion(lineal, lineal, False)
    e_long = (sum(c.P_kN * c.position_m for c in cargas) + sum(c.M_kNm for c in cargas)) / P - Llong / 2.0
    M_t = 0.0
    for col in layout.columns:
        k = _combo_by_name(col, combo_name, factored=True)
        if eje == "X":
            M_t += k.My_kNm + k.P_kN * col.offset_y_m
        else:
            M_t += k.Mx_kNm + k.P_kN * col.offset_x_m
    e_t = M_t / P
    ex, ey = (e_long, e_t) if eje == "X" else (e_t, e_long)
    try:
        campo = solve_unilateral_contact(P, layout.B_m, layout.L_m, ex, ey)
    except ContactFieldImpossible:
        # Resultante fuera de la huella: el campo de diseño ya descarta la geometría (P12-9).
        lineal = build_beam_diagram(Llong, ancho, cargas)
        return _DiagramasDeCombinacion(lineal, lineal, False)
    if campo.full_contact:
        lineal = build_beam_diagram(Llong, ancho, cargas)
        return _DiagramasDeCombinacion(lineal, lineal, False)

    inferior = build_beam_diagram_from_field(Llong, ancho, cargas, campo, eje)
    if dead_load_factor is None:
        return _DiagramasDeCombinacion(inferior, None, True)
    Wu = dead_load_factor * W_total_kN
    if Wu <= 0.0:
        return _DiagramasDeCombinacion(inferior, inferior, True)
    Pt = P + Wu
    campo_t = solve_unilateral_contact(Pt, layout.B_m, layout.L_m, P * ex / Pt, P * ey / Pt)
    superior = build_beam_diagram_from_field(
        Llong, ancho, cargas, campo_t, eje, distributed_down_kNm=Wu / Llong
    )
    return _DiagramasDeCombinacion(inferior, superior, True)


@dataclass(frozen=True)
class _ResumenAceroSuperior:
    """Lo que `uplift_trace_entry` lee del acero superior: estado y resumen."""

    status: CheckStatus
    summary: str


def _combos_del_campo(layout: CombinedFootingLayout) -> list[tuple[str, float, float, float, bool]]:
    """Resultante factorizada de todas las columnas respecto del centroide (P12-9 B)."""
    combos_campo = []
    for nombre in [c.name for c in layout.columns[0].loads.factored]:
        P_res = Mx_res = My_res = 0.0
        sismo = False
        for col in layout.columns:
            k = _combo_by_name(col, nombre, factored=True)
            if k is None:
                continue
            P_res += k.P_kN
            Mx_res += k.Mx_kNm + k.P_kN * col.offset_x_m
            My_res += k.My_kNm + k.P_kN * col.offset_y_m
            sismo = sismo or k.includes_seismic_loads
        ex_res, ey_res = (Mx_res / P_res, My_res / P_res) if P_res > 0.0 else (0.0, 0.0)
        combos_campo.append((nombre, P_res, ex_res, ey_res, sismo))
    return combos_campo


def _notas_despegue(
    cara: str, con_despegue: list[str], sin_factor: list[str], levantamiento: list[str],
    hay_negativo: bool,
) -> list[str]:
    notas: list[str] = []
    if con_despegue:
        notas.append(
            "El campo de diseño despega en " + ", ".join(con_despegue) + ": el diagrama usa la "
            "marginal del contacto unilateral (TBD-C16 en la combinada, decisión del proyectista "
            "del 2026-11-05)."
            + (
                " Cara superior: campo con Pu + f_CM·W y el peso factorizado como carga "
                "descendente (P12-14 A)." if cara == "superior" else
                " Cara inferior y cortante: campo de las cargas factorizadas sin peso propio, como "
                "en la aislada."
            )
        )
    if cara == "superior" and sin_factor:
        notas.append(
            "P12-15: en modo directo el factor de CM del peso propio lo declara el proyectista "
            "(self_weight_dead_load_factor); sin él, " + ", ".join(sin_factor) + " no se verifican "
            "en la cara superior. Es dato faltante, no TBD."
        )
    if cara == "superior" and levantamiento and not hay_negativo:
        notas.append(
            "Levantamiento sísmico en " + ", ".join(levantamiento) + ": §21.12.2.4 exige refuerzo "
            "superior no menor que el mínimo aunque el momento negativo sea nulo (P12-19)."
        )
    return notas


def solve_combined_footing(
    layout: CombinedFootingLayout,
    h_m: float,
    soil: SoilProfile,
    concrete: MaterialConcrete,
    steel: MaterialSteel,
    code: IConcreteCode,
    contact_model: ContactPressureModel,
    top_cover: TopCoverDeclaration,
    assumed_bar_diameter_mm: float = 16.0,
    self_weight_dead_load_factor: float | None = None,
    strip: StripDeclaration | None = None,
    bottom_hooks: tuple[str, str] = ("ninguno", "ninguno"),
    axis_rows: list | None = None,
    declared: "DeclaredFaces | None" = None,
    tee: "TeeSection | None" = None,
    winkler: "WinklerDeclaration | None" = None,
) -> CombinedFootingResult:
    """Verifica una zapata combinada de geometría dada.

    `winkler` (M4, 2026-11-23): análisis longitudinal de Winkler con el k_s declarado
    (`engine/analysis/winkler_beam.py`). Sin él, cuerpo rígido como siempre.

    `tee` (M3, 2026-11-23): sección T invertida (`engine/foundation/tee_section.py`). Sin ella, rectangular.

    `declared` (M7, 2026-11-23): armado DECLARADO de la cara inferior y superior longitudinal y del transversal
    (franjas, corrida por metro y mínimo fuera de las franjas). Se verifica; lo no declarado lo elige el motor.

    `bottom_hooks` = ganchos DECLARADOS de la parrilla inferior, (longitudinal, transversal). Nunca se
    suponen; sin declarar, barra recta, como siempre. Es la regla de la aislada y la conectada
    (`hook_type_x/_y`), que la combinada no tenía (2026-11-10, al aparecer la combinada contra la calle).

    `strip` (Fase 13, D13-1 A): la verifica como ZAPATA CORRIDA, otra tipología que comparte el
    modelo longitudinal. Exige L > 10B y diseña el sentido transversal por metro
    (`strip_footing.py`). Sin él, todo es como siempre.

    `top_cover` es obligatorio y sin valor por defecto: la tabla de E.060 §7.7.1 no
    da un recubrimiento único para la cara superior.

    `self_weight_dead_load_factor` (P12-15, 2026-11-05): factor de CM del peso propio y del
    relleno en modo DIRECTO, para el acero superior con despegue. En modo por casos manda el
    de la composición de cada combinación."""
    trace = CalculationTrace()
    discard_reasons: list[str] = []
    discard_records: list[CombinedDiscardRecord] = []

    # D-2 (2026-10-22): aviso INFO si fy cae justo por debajo del umbral de §9.7.2.
    aviso_fy = fy_threshold_trace_entry(code, steel.fy_MPa, steel.bar_type, steel.grade,
                                        steel.rho_min_fy_MPa if steel.grade is not None else None)
    if aviso_fy is not None:
        trace.add(aviso_fy)

    def descartar(check_id: str, aspect: str, element: str | None, texto: str) -> None:
        """Añade el motivo (texto sin cambios) y registra de qué verificación viene."""
        discard_reasons.append(texto)
        discard_records.append(
            CombinedDiscardRecord(check_id=check_id, aspect=aspect, element=element, text=texto)
        )

    B, L = layout.B_m, layout.L_m
    cover_bottom_m = code.cover_footing_mm()[0] / 1000.0
    cover_top_mm, cover_top_note = top_cover.resolve_mm()
    cover_top_m = cover_top_mm / 1000.0
    db = assumed_bar_diameter_mm / 1000.0

    d_bottom = h_m - cover_bottom_m - db / 2.0
    d_top = h_m - cover_top_m - db / 2.0
    if d_bottom <= 0 or d_top <= 0:
        raise ValueError(
            f"Peralte insuficiente: h={h_m} m no admite recubrimientos de "
            f"{cover_bottom_m * 1000:.0f}/{cover_top_mm:.0f} mm."
        )

    # M4: rigidez de la viga para Winkler: Ec de E.060 §8.5.2 e Ig de la sección bruta (M4-2).
    EI_w = None
    if winkler is not None:
        EI_w = concrete_modulus_MPa(concrete.fc_MPa) * 1000.0 * gross_inertia_m4(
            layout.transverse_width_m, h_m, tee.web_width_m if tee else None, tee.flange_thickness_m if tee else None)

    # M3: peralte del ALA de la sección T (transversal, §15.7 y punzonamiento fuera del alma).
    d_ala = d_bottom
    if tee is not None:
        hf = tee.flange_thickness_m
        if hf >= h_m - 1e-9 or tee.web_width_m >= layout.transverse_width_m - 1e-9:
            raise ValueError("Sección T: el ala debe ser más delgada que h y el alma más angosta que el ancho B.")
        d_ala = hf - cover_bottom_m - db / 2.0
        if d_ala <= 0:
            raise ValueError(f"Sección T: el ala de {hf:.3f} m no admite el recubrimiento inferior.")
        anchos_t = [_ancho_seccion(c, "Y" if layout.longitudinal_direction == "X" else "X")
                    for c in layout.columns if not c.beam_connection]
        if anchos_t and tee.web_width_m < max(anchos_t) - 1e-9:
            raise ValueError("Sección T: el alma debe ser al menos tan ancha como el elemento más ancho que soporta.")
        desplazamientos_t = {round(c.offset_y_m if layout.longitudinal_direction == "X" else c.offset_x_m, 6)
                             for c in layout.columns if not c.beam_connection}
        if len(desplazamientos_t) != 1:
            raise ValueError("Sección T: los elementos deben estar alineados sobre el eje del alma.")
        trace.add(CalculationTraceEntry(
            id="tee_section", description="Sección T invertida (M3)",
            equation_symbolic="ala B × hf a todo lo largo; alma bw × h sobre el eje de los elementos",
            equation_substituted=(f"B = {layout.transverse_width_m:.3f} m, hf = {hf:.3f} m, bw = {tee.web_width_m:.3f} m, "
                                  f"h = {h_m:.3f} m; d del ala = {d_ala:.4f} m, d total = {d_bottom:.4f} m"),
            result_value=tee.web_width_m, result_unit="m",
            hypotheses=[TEE_NOTE, TEE_STIRRUP_NOTE.format(barra=tee.stirrup_designation, ramas=tee.stirrup_legs)],
            code_name="E.060", code_reference="§10.2; §11.5; §15.4.2; §15.7",
            status=CheckStatus.INFO,
        ))

    trace.add(
        CalculationTraceEntry(
            id="top_cover",
            description="Recubrimiento de la cara superior",
            equation_symbolic="d_superior = h − recubrimiento_superior − db/2",
            equation_substituted=(
                f"h={h_m:.3f} − {cover_top_m:.3f} − {db / 2:.4f} = {d_top:.4f} m "
                f"(cara inferior: d={d_bottom:.4f} m con recubrimiento {cover_bottom_m:.3f} m)"
            ),
            result_value=cover_top_mm,
            result_unit="mm",
            hypotheses=[cover_top_note],
            code_name="E.060",
            code_reference="§7.7.1",
            status=CheckStatus.INFO,
        )
    )

    # --- E.050 art. 23.1: la cimentación sigue siendo SUPERFICIAL (H7) -------
    superficial = check_shallow_foundation(soil.Df_m, B, L)
    trace.add(
        CalculationTraceEntry(
            id="shallow_foundation",
            description="Cimentación superficial: relación profundidad / ancho",
            equation_symbolic="Df / B <= 5",
            equation_substituted=superficial.equation_substituted,
            result_value=superficial.ratio,
            result_unit="—",
            hypotheses=[SHALLOW_FOUNDATION_READING]
            + ([] if superficial.ok else [SHALLOW_FOUNDATION_EXCEEDED_NOTE]),
            code_name="E.050",
            code_reference=superficial.code_reference,
            status=CheckStatus.PASS if superficial.ok else CheckStatus.FAIL,
        )
    )
    if not superficial.ok:
        descartar(
            "shallow_foundation", "cimentacion_profunda", None,
            f"Df/B = {superficial.ratio:.2f} > {superficial.limit:.0f}: E.050 art. 23.1 "
            f"define esa cimentación como PROFUNDA, fuera del alcance del programa.",
        )

    # --- E.050 art. 23.3: proporción en planta -------------------------------
    # Desde H6 (2026-09-20) la regla es la misma en las tres tipologías y vive en
    # `engine.codes.peru.e050_soils`. Aquí solo se traza.
    # M2 (2026-11-23): la combinada bajo muro usa el modelo de la corrida con la regla de forma de la combinada.
    es_corrida = strip is not None and strip.is_strip
    forma = check_continuous_foundation(B, L) if es_corrida else check_shape_ratio(B, L)
    ratio, shape_ok = forma.ratio, forma.ok
    trace.add(
        CalculationTraceEntry(
            id="shape_ratio",
            description=(
                "Proporción de la zapata corrida" if es_corrida
                else "Proporción de la zapata combinada"
            ),
            equation_symbolic=(
                "lado mayor / lado menor > 10" if es_corrida
                else "lado mayor / lado menor <= 10"
            ),
            equation_substituted=forma.equation_substituted,
            result_value=ratio,
            result_unit="—",
            hypotheses=(
                ["D13-1 A: la corrida es la cimentación continua de E.050 5.17 (L > 10B); con L ≤ 10B "
                 "es una zapata, y la resuelven las otras tipologías. Es FAIL por alcance."]
                if es_corrida
                else [SHAPE_RATIO_READING] + ([] if shape_ok else [SHAPE_RATIO_EXCEEDED_NOTE])
            ),
            code_name="E.050",
            code_reference=("E.050 5.17 y art. 23.3" if es_corrida else forma.code_reference),
            status=CheckStatus.PASS if shape_ok else CheckStatus.FAIL,
        )
    )
    if strip is not None and not es_corrida:
        trace.add(strip_as_combined_trace_entry(strip))
        trace.add(_rigidez_entry(strip, winkler, EI_w))
        if not shape_ok:
            descartar(
                "shape_ratio", "proporcion_mayor_que_10", None,
                f"Proporción {ratio:.2f} > 10: E.050 art. 23.3 clasifica esa forma como cimentación "
                f"continua, no como zapata combinada."
            )
    elif strip is not None:
        trace.add(_rigidez_entry(strip, winkler, EI_w))
        if not shape_ok:
            descartar(
                "shape_ratio", "proporcion_no_mayor_que_10", None,
                f"Proporción {ratio:.2f} ≤ 10: E.050 5.17 no la clasifica como cimentación "
                f"continua; es una zapata.",
            )
    elif not shape_ok:
        descartar(
            "shape_ratio", "proporcion_mayor_que_10", None,
            f"Proporción {ratio:.2f} > 10: E.050 art. 23.3 clasifica esa forma como cimentación "
            f"continua, no como zapata combinada."
        )

    # --- Profundidad mínima de cimentación (E.050 art. 26.2) ----------------
    fd = check_foundation_depth(soil.Df_m, soil.founded_on_rock)
    trace.add(
        CalculationTraceEntry(
            id="foundation_depth", description="Profundidad mínima de cimentación",
            equation_symbolic="Df >= 0,80 m (salvo cimentación sobre roca)",
            equation_substituted=fd.equation_substituted,
            result_value=fd.Df_m, result_unit="m",
            hypotheses=fd.hypotheses,
            code_name="E.050", code_reference=fd.code_reference, status=fd.status,
        )
    )
    if fd.status is CheckStatus.FAIL:
        descartar("foundation_depth", "profundidad_insuficiente", None, fd.message)

    # --- Peralte mínimo (E.060 §15.7) ---------------------------------------
    #
    # AUDITORÍA DE PARIDAD (2026-09-19). La combinada no verificaba §15.7 y la aislada sí.
    # No es una diferencia defendible: §15.7 habla de «las zapatas» sin distinguir tipología
    # —«La altura de las zapatas, medida sobre el refuerzo inferior no debe ser menor de
    # 300 mm para zapatas apoyadas sobre el suelo»— y §15.10.1 manda diseñar las que
    # soportan más de una columna «de acuerdo con los requisitos de diseño apropiados de
    # esta Norma». El hueco producía CONFORME en una zapata combinada de h = 0,20 m con
    # cargas bajas, que la aislada habría descartado.
    #
    # No se decide nada nuevo: se aplica el MISMO criterio y la MISMA implementación que la
    # aislada —`code.min_depth_rule`, con la interpretación documentada en
    # docs/normativa/peralte_minimo_zapatas.md y parametrizada en E060ConcreteCode—. La
    # magnitud gobernante es `d_bottom`, el peralte sobre el refuerzo INFERIOR, que es el
    # que nombra el artículo.
    # M3-1: con sección T, el peralte del ALA (la losa que trabaja como zapata).
    min_depth_eq = (code.min_depth_rule(tee.flange_thickness_m, d_ala, on_soil=True) if tee is not None
                    else code.min_depth_rule(h_m, d_bottom, on_soil=True))
    min_depth_threshold = code.min_depth_threshold_m()
    min_depth_status = (
        CheckStatus.PASS if min_depth_eq.value >= min_depth_threshold - 1e-9 else CheckStatus.FAIL
    )
    trace.add(
        CalculationTraceEntry(
            id="min_depth",
            description="Peralte mínimo de zapatas apoyadas sobre el suelo",
            equation_symbolic=min_depth_eq.equation_symbolic,
            equation_substituted=min_depth_eq.equation_substituted,
            result_value=min_depth_eq.value,
            result_unit=min_depth_eq.unit,
            hypotheses=[
                "Interpretación de §15.7 documentada en docs/normativa/peralte_minimo_zapatas.md "
                "(razonada, no una certeza normativa; configurable en E060ConcreteCode).",
                "§15.7 no distingue tipología y §15.10.1 remite a los requisitos de esta Norma: "
                "se aplica a la zapata combinada el mismo criterio que a la aislada.",
            ],
            code_name="E.060",
            code_reference=min_depth_eq.code_reference,
            status=min_depth_status,
        )
    )
    if min_depth_status is CheckStatus.FAIL:
        descartar(
            "min_depth", "peralte_minimo", None,
            f"No cumple peralte mínimo E.060 §15.7 (magnitud gobernante "
            f"{min_depth_eq.value:.3f} m < {min_depth_threshold:.3f} m).",
        )

    # --- Presión de contacto: resultante de TODAS las columnas (servicio) ----
    #
    # REDUCCIÓN SÍSMICA AL 80 %. Se aplica con el MISMO operador que la zapata aislada y las
    # zapatas de la conectada: `depth_solver.soil_actions`, que es la única implementación
    # del criterio (E.030 art. 29, E.060 §15.2.5). Aquí no se reescribe nada de él.
    #
    # Alcance, idéntico al de la conectada (D10C-2): SOLO las presiones de suelo, SOLO con
    # composición —modo por casos— y SOLO sobre la componente CS declarada a nivel de
    # RESISTENCIA. No toca la estabilidad (E.030 art. 64.2 lo prohíbe expresamente), ni el
    # diagrama factorizado, ni el modo directo, donde no se sabe qué parte es sísmica.
    #
    # Por qué el término de excentricidad también usa la carga reducida: el reparto de la
    # resultante es lineal, de modo que reducir la componente CS de cada columna equivale a
    # repartir 0,8·CS. Es el mismo argumento de linealidad de D10C-2.
    self_weight = (
        compute_self_weight_tee(layout.longitudinal_length_m, layout.transverse_width_m, h_m,
                                tee.flange_thickness_m, tee.web_width_m, soil.Df_m,
                                concrete.unit_weight_kNm3, soil.gamma_kNm3)
        if tee is not None else
        compute_self_weight(B, L, h_m, soil.Df_m, concrete.unit_weight_kNm3, soil.gamma_kNm3)
    )
    # H5 (ronda del 2026-10-22): el peso propio y la posición de cada columna, en la traza
    # como en la aislada. Son los MISMOS valores que usa el cálculo: no se recalculan.
    trace.add(
        CalculationTraceEntry(
            id="self_weight",
            description="Peso propio de la zapata y del relleno de suelo sobre ella",
            equation_symbolic=(
                "W = gamma_concreto*B*L*h + gamma_suelo*B*L*max(Df-h,0)" if tee is None else
                "W = gamma_c*Llong*(B*hf + bw*(h-hf)) + gamma_s*Llong*(B*max(Df-hf,0) - bw*max(min(Df,h)-hf,0))"
            ),
            equation_substituted=(
                f"W = {concrete.unit_weight_kNm3}*{B}*{L}*{h_m} + {soil.gamma_kNm3}*{B}*{L}*"
                f"max({soil.Df_m}-{h_m},0) = {self_weight.W_total_kN:.2f} kN" if tee is None else
                "W = {:.2f} (concreto de la T) + {:.2f} (relleno sobre el ala) = {:.2f} kN".format(
                    *weight_components_kN(self_weight), self_weight.W_total_kN)
            ),
            result_value=self_weight.W_total_kN,
            result_unit="kN",
            hypotheses=[
                "Peso propio de la huella completa B×L, concreto más relleno, calculado para este "
                "h (engine/foundation/self_weight.py). Entra en la presión de contacto y en la "
                "estabilidad; no se vuelve a sumar en otro sitio."
            ],
            code_name="N/A",
            code_reference="N/A (geometría + peso unitario, no es una ecuación normativa numerada)",
            status=CheckStatus.PASS,
        )
    )
    # OV-2: sobrecarga sobre el terreno, solo en la presión de contacto de servicio y solo en
    # las combinaciones sin sismo ni viento (2026-10-31); la estabilidad sigue con W sin ella (carga
    # viva, E.020 art. 20.1).
    surcharge_kN = surface_surcharge_kN(B, L, soil.surcharge_kPa)
    entrada_sc = surcharge_trace_entry(B, L, soil.surcharge_kPa)
    if entrada_sc is not None:
        trace.add(entrada_sc)
    for col in layout.columns:
        if col.beam_connection:
            continue  # lo que entrega una viga: ni es un elemento ni tiene sección que situar
        pl = col.placement
        cx0, cxB = pl.cantilevers_x(B)
        cy0, cyL = pl.cantilevers_y(L)
        trace.add(
            CalculationTraceEntry(
                id=f"column_placement_{col.label}",
                description=f"Posición de la columna {col.label} sobre la zapata",
                equation_symbolic="voladizo = dim/2 ± offset − b/2 (desde el centroide de la zapata)",
                equation_substituted=(
                    f"offset = ({pl.offset_x_m:+.4f}, {pl.offset_y_m:+.4f}) m | "
                    f"voladizos X = ({cx0:.4f}, {cxB:.4f}) m, Y = ({cy0:.4f}, {cyL:.4f}) m | "
                    f"holgura mínima = {pl.min_clearance_m(B, L):.4f} m"
                ),
                result_value=pl.min_clearance_m(B, L),
                result_unit="m",
                hypotheses=[
                    "Posición resuelta por el layout de la combinada, que valida que la columna "
                    "quepa en la zapata y que no se superponga con otra (D-3). Es la que usan el "
                    "diagrama, las franjas y el punzonamiento."
                ],
                code_name="N/A",
                code_reference="N/A (geometría)",
                status=CheckStatus.PASS,
            )
        )
    peor_ratio, peor_res, peor_combo, peor_hip, peor_qadm = -1.0, None, "", [], soil.qadm_kPa
    peor_P_col, peor_sc = 0.0, 0.0
    for nombre in {c.name for c in layout.columns[0].loads.service}:
        P_col = 0.0
        Mx_tot = 0.0
        My_tot = 0.0
        hip: list[str] = []
        # E.060 §15.2.4 habla de «estados de cargas en los que intervengan cargas
        # temporales»: basta con que la combinación declare sismo o viento en alguna
        # columna para que el estado de carga sea temporal.
        temporal = None
        for col in layout.columns:
            combo = _combo_by_name(col, nombre, factored=False)
            if combo is None:
                continue
            temporal = combo if temporal is None else temporal.model_copy(update={
                "includes_seismic_loads": temporal.includes_seismic_loads or combo.includes_seismic_loads,
                "includes_wind_loads": temporal.includes_wind_loads or combo.includes_wind_loads,
            })
            # Las hipótesis se etiquetan con la columna de la que salen: la reducción se
            # evalúa combinación por combinación y columna por columna.
            hip_col: list[str] = []
            P_s, Mx_s, My_s = soil_actions(combo, soil, hip_col)
            if seismic_reduction_unavailable(soil, combo):
                hip_col.append(seismic_reduction_unavailable_note(combo.name))
            hip += [f"[{col.label}] {t}" for t in hip_col]
            P_col += P_s
            # Momento respecto del centroide de la zapata: el aplicado más el que
            # produce la carga por estar descentrada.
            Mx_tot += Mx_s + P_s * col.offset_x_m
            My_tot += My_s + P_s * col.offset_y_m
        lleva_sc = temporal is None or surcharge_applies(
            temporal.includes_seismic_loads, temporal.includes_wind_loads)
        W_presion = self_weight.W_total_kN + (surcharge_kN if lleva_sc else 0.0)
        P_total = P_col + W_presion
        ecc = compute_total_eccentricity(P_col, W_presion, Mx_tot, My_tot)
        # Ojo: los offsets ya están dentro de Mx_tot/My_tot, así que aquí van a cero.
        res = contact_model.compute(B, L, P_total, ecc.ex_m, ecc.ey_m)
        q_base = convert_pressure(
            res.qmax_kPa, PressureBasis.BRUTA, soil.pressure_basis, soil.gamma_kNm3, soil.Df_m
        )
        # PARIDAD (auditoría del incremento del 30 %). E.060 §15.2.4 habla de la presión
        # admisible DEL SUELO, no de una tipología: si el proyectista lo habilita, rige aquí
        # igual que en la aislada y en la conectada. Mismo operador, `effective_qadm`; la
        # combinada no lo reimplementa. Está apagado por defecto: sin habilitarlo, `qadm`
        # es el declarado y nada cambia.
        qadm_usada = effective_qadm(soil, temporal, hip) if temporal is not None else soil.qadm_kPa
        # `usable` y no `within_kern`: con el modelo de área efectiva (E.050 art. 28) una
        # resultante fuera del núcleo sí tiene un campo de presiones válido. Con el modelo
        # por defecto las dos preguntas coinciden.
        r = float("inf") if not res.usable else q_base / qadm_usada
        if r > peor_ratio:
            peor_ratio, peor_res, peor_combo, peor_hip = r, res, nombre, hip
            peor_qadm = qadm_usada
            peor_P_col, peor_sc = P_col, W_presion - self_weight.W_total_kN

    assert peor_res is not None
    if peor_ratio > 1.0 or not peor_res.usable:
        contact_status = CheckStatus.FAIL
    elif not peor_res.compliance_can_be_affirmed:
        # E.050 art. 28 evalúa sobre el área efectiva y el qadm declarado corresponde a la
        # zapata real: un incumplimiento es válido, un cumplimiento no puede afirmarse.
        contact_status = CheckStatus.NOT_VERIFIED
        peor_hip = peor_hip + [EFFECTIVE_AREA_CANNOT_AFFIRM_NOTE]
    else:
        contact_status = CheckStatus.PASS
    trace.add(
        CalculationTraceEntry(
            id="contact_pressure",
            description=(
                f"Presión de contacto bajo la zapata {'corrida' if es_corrida else 'combinada'} "
                f"(modelo {peor_res.model_name})"
            ),
            equation_symbolic=(
                contact_pressure_equation_symbolic(peor_res)
                + ", con P y M de TODAS las columnas"
            ),
            equation_substituted=peor_res.equation_substituted,
            result_value=peor_res.qmax_kPa, result_unit="kPa",
            hypotheses=[f"within_kern={peor_res.within_kern}", AXIS_CONVENTION_NOTE] + peor_hip,
            governing_combo=peor_combo,
            code_name="E.060", code_reference=peor_res.code_reference, status=contact_status,
        )
    )
    if contact_status is CheckStatus.FAIL:
        descartar(
            "contact_pressure",
            (
                "presion_admisible_y_nucleo" if peor_ratio > 1.0 and not peor_res.usable
                else "resultante_fuera_del_nucleo" if not peor_res.usable
                else "presion_admisible"
            ),
            None,
            f"Presión de contacto: qmax={peor_res.qmax_kPa:.1f} kPa frente a qadm={peor_qadm:.1f} kPa"
            + ("" if peor_res.usable else " y resultante fuera del núcleo central (§15.2.3)")
        )

    # --- M4-1: presión de contacto con Winkler; rige la mayor de las dos -------------------------------------
    if winkler is not None:
        peor_w = None
        for nombre_w in sorted({c.name for c in layout.columns[0].loads.service}):
            cargas_w, temporal_w = [], None
            for col in layout.columns:
                k = _combo_by_name(col, nombre_w, factored=False)
                if k is None:
                    continue
                temporal_w = k if temporal_w is None else temporal_w.model_copy(update={
                    "includes_seismic_loads": temporal_w.includes_seismic_loads or k.includes_seismic_loads,
                    "includes_wind_loads": temporal_w.includes_wind_loads or k.includes_wind_loads,
                })
                P_s, Mx_s, My_s = soil_actions(k, soil, [])
                cargas_w.append(PointLoad(
                    label=col.label, position_m=layout.longitudinal_position_m(col), P_kN=P_s,
                    M_kNm=Mx_s if layout.longitudinal_direction == "X" else My_s,
                    width_m=_ancho_seccion(col, layout.longitudinal_direction)))
            if not cargas_w or sum(c.P_kN for c in cargas_w) <= 0.0:
                continue
            lleva_w = temporal_w is None or surcharge_applies(
                temporal_w.includes_seismic_loads, temporal_w.includes_wind_loads)
            W_w = self_weight.W_total_kN + (surcharge_kN if lleva_w else 0.0)
            sol_w = solve_winkler(layout.longitudinal_length_m, layout.transverse_width_m, EI_w, winkler.k_s_kNm3,
                                  cargas_w, W_w / layout.longitudinal_length_m)
            q_w = max(sol_w.pressure_kPa)
            qadm_w = effective_qadm(soil, temporal_w, []) if temporal_w is not None else soil.qadm_kPa
            r_w = convert_pressure(q_w, PressureBasis.BRUTA, soil.pressure_basis, soil.gamma_kNm3, soil.Df_m) / qadm_w
            if peor_w is None or r_w > peor_w[0]:
                peor_w = (r_w, q_w, qadm_w, nombre_w, sum(sol_w.in_contact), len(sol_w.in_contact))
        if peor_w is not None:
            r_w, q_w, qadm_w, nombre_w, n_c, n_t = peor_w
            rige = "Winkler" if r_w > peor_ratio else "cuerpo rígido"
            estado_w = CheckStatus.FAIL if r_w > 1.0 else CheckStatus.PASS
            trace.add(CalculationTraceEntry(
                id="contact_pressure_winkler",
                description="Presión de contacto con el análisis de Winkler (rige la mayor de las dos)",
                equation_symbolic="q = k_s·asentamiento, con el peso propio y la s/c repartidos; q ≤ qa",
                equation_substituted=(f"qmax Winkler = {q_w:.1f} kPa frente a qa = {qadm_w:.1f} kPa (razón {r_w:.3f}); "
                                      f"cuerpo rígido: razón {peor_ratio:.3f}; rige {rige}. {n_c}/{n_t} nudos en contacto"),
                result_value=q_w, result_unit="kPa",
                hypotheses=[WINKLER_NOTE, "M4-1: se verifica la MAYOR de la presión de Winkler y la del cuerpo rígido, "
                            "para que elegir Winkler no deje pasar una zapata que el modelo rígido rechaza. Winkler "
                            "es longitudinal: la excentricidad transversal la cubre la verificación rígida."],
                governing_combo=nombre_w, code_name="E.060", code_reference="§15.2.1 y §15.2.6",
                status=estado_w,
            ))
            if estado_w is CheckStatus.FAIL:
                descartar("contact_pressure_winkler", "presion_admisible", None,
                          f"Presión de contacto con Winkler: qmax={q_w:.1f} kPa frente a qadm={qadm_w:.1f} kPa")

    # --- Estabilidad: deslizamiento y volcamiento (pendiente 7) --------------
    #
    # Sustituye la declaración D4, que dejaba NO VERIFICADO todo lo que trajera fuerza
    # horizontal porque la verificación no existía para esta tipología. Ahora existe:
    # `engine/foundation/combined_stability.py` reduce las columnas a una resultante —la
    # misma reducción que usa la presión de contacto— y aplica el criterio de
    # `engine/soil/stability.py`, que sigue siendo la única fuente de los FS, del trato de
    # μ y de la regla de carga muerta (E.020 art. 20.1).
    #
    # Sin fuerza horizontal no se añade nada: el momento de las columnas queda acotado por
    # la exigencia de resultante dentro del núcleo central (e ≤ dim/6 ⇒ FS ≥ 3).
    stability = check_combined_stability(layout, soil, self_weight.W_total_kN, B, L, h_m)
    if stability.applicable:
        for check_id, res, etiqueta in (
            ("sliding", stability.sliding, "Deslizamiento"),
            ("overturning_x", stability.overturning_x, "Volcamiento eje X"),
            ("overturning_y", stability.overturning_y, "Volcamiento eje Y"),
        ):
            trace.add(
                CalculationTraceEntry(
                    id=check_id,
                    description=f"Estabilidad de la zapata {'corrida' if es_corrida else 'combinada'} — {etiqueta}",
                    equation_symbolic=(
                        "FS = (μ·N + c·A) / H" if check_id == "sliding"
                        else "FS = M_estabilizador / M_volcador, con M_volcador envolvente"
                    ),
                    equation_substituted=res.equation_substituted,
                    result_value=res.FS_obtained if res.FS_obtained is not None else 0.0,
                    result_unit="FS",
                    hypotheses=[res.message]
                    + ([f"Parámetros faltantes: {', '.join(res.missing_parameters)}"]
                       if res.missing_parameters else [])
                    + list(STABILITY_HYPOTHESES)
                    + (list(STABILITY_SEISMIC_HYPOTHESES)
                       if "E.030 art. 64.2" in res.code_reference else []),
                    governing_combo=res.governing_combo,
                    code_name="E.030" if "E.030" in res.code_reference else "E.050",
                    code_reference=res.code_reference,
                    status=res.status,
                )
            )
            if res.status is CheckStatus.FAIL:
                descartar(
                    check_id,
                    "no_cumple",
                    None if check_id == "sliding" else res.axis,
                    f"{etiqueta}: FS = {res.FS_obtained:.2f} < {res.FS_required:.2f} requerido "
                    f"(combinación {res.governing_combo}).",
                )
    else:
        stability = None

    # --- Diagrama longitudinal con la combinación FACTORIZADA gobernante -----
    # ENVOLVENTE (2026-09-22). Cada efecto se diseña para SU combinación más
    # desfavorable: M+ para la cara inferior, M- para la superior y |V| para el cortante.
    # Hasta esta fecha se elegía UNA combinación —la de mayor |M| de cualquier signo— y
    # se tomaban de su diagrama los tres efectos; eso no es una envolvente, y con varias
    # combinaciones podía dejar sin cubrir el efecto que gobierna otra. Lo destapó la
    # validación con Aragón CR2 §3.5: el cortante lo gobierna 1,4CM+1,7CV y el momento
    # 1,25(CM+CV-CS). `docs/validacion_aragon_3_5_combinada.md`.
    #
    # Con una sola combinación factorizada los tres coinciden con ella: por eso ningún caso
    # congelado —todos con una— se mueve, y por eso el congelamiento no lo detectaba.
    #
    # TBD-C16 EN LA COMBINADA (decisión del proyectista, 2026-11-05). Con despegue del campo de
    # diseño el diagrama ya no es lineal: la reacción es la marginal del contacto unilateral,
    # y la cara superior se diseña con su propio diagrama, con el peso factorizado (P12-14 A).
    # Con contacto total nada cambia. Ver `_diagramas_factorizados`.
    def _factor_cm(nombre: str) -> tuple[float | None, str]:
        k = _combo_by_name(layout.columns[0], nombre, factored=True)
        if k is not None and k.composition is not None:
            if k.composition.dead_load_factor is None:
                return 0.0, "la combinación no contiene CM"
            return k.composition.dead_load_factor, "factor de CM de la combinación"
        if self_weight_dead_load_factor is not None:
            return self_weight_dead_load_factor, "declarado por el proyectista"
        return None, "modo directo sin factor declarado"

    diagramas: dict[str, "BeamDiagram"] = {}
    diagramas_sup: dict[str, "BeamDiagram"] = {}
    con_despegue: list[str] = []
    sin_factor: list[str] = []
    for nombre in sorted({c.name for c in layout.columns[0].loads.factored}):
        par = _diagramas_factorizados(
            layout, nombre, self_weight.W_total_kN, _factor_cm(nombre)[0],
            winkler=(winkler, EI_w) if winkler is not None else None,
        )
        if par is None:
            continue
        diagramas[nombre] = par.inferior
        if par.despega:
            con_despegue.append(nombre)
        if par.superior is None:
            sin_factor.append(nombre)
        else:
            diagramas_sup[nombre] = par.superior
    if not diagramas:
        raise ValueError("No hay ninguna combinación factorizada común a todas las columnas.")

    def _gobernante(clave) -> tuple[str, "BeamDiagram"]:
        nombre = max(diagramas, key=lambda n: (clave(diagramas[n]), n))
        return nombre, diagramas[nombre]

    # El diagrama que se MUESTRA sigue siendo el de mayor |M|: es el contrato de
    # `diagram` y `diagram_combo`. El diseño ya no sale solo de él.
    mejor_nombre, mejor_dia = _gobernante(
        lambda d: max(d.M_max_positive_kNm, d.M_max_negative_kNm)
    )
    nombre_pos, dia_pos = _gobernante(lambda d: d.M_max_positive_kNm)
    if diagramas_sup:
        nombre_neg = max(diagramas_sup, key=lambda n: (diagramas_sup[n].M_max_negative_kNm, n))
        dia_neg = diagramas_sup[nombre_neg]
    else:
        nombre_neg, dia_neg = None, None
    # Cortante a d de la cara (formalizado por C1, 2026-10-13): E.060 §15.5.2 y
    # §11.1.3.1. Hasta esta fecha se tomaba máx |V| de todo el diagrama, conservador y
    # distinto de la norma (docs/auditoria_cv_cortante_longitudinal_combinada.md). La
    # combinación gobernante es la de mayor cortante EN LAS SECCIONES CRÍTICAS.
    cortes = {n: critical_one_way_shear(dia, d_bottom) for n, dia in diagramas.items()}
    nombre_V = max(cortes, key=lambda n: (cortes[n].Vu_kN, n))
    corte_V = cortes[nombre_V]

    trace.add(
        CalculationTraceEntry(
            id="beam_diagram",
            description="Diagramas de cortante y momento a lo largo de la zapata",
            equation_symbolic="M(x) por estática sobre el área a un lado del plano vertical",
            equation_substituted=(
                f"dirección {layout.longitudinal_direction}, L={layout.longitudinal_length_m:.3f} m | "
                f"w0={mejor_dia.w_start_kNm:.2f}, w1={mejor_dia.w_end_kNm:.2f} kN/m | "
                f"M+ = {mejor_dia.M_max_positive_kNm:.2f} kN·m en x={mejor_dia.x_M_max_positive_m:.3f} | "
                f"M− = {mejor_dia.M_max_negative_kNm:.2f} kN·m en x={mejor_dia.x_M_max_negative_m:.3f}"
            ),
            result_value=mejor_dia.M_max_negative_kNm, result_unit="kN·m",
            hypotheses=mejor_dia.hypotheses,
            governing_combo=mejor_nombre,
            code_name="E.060", code_reference="§15.4.1 (momento en cualquier sección) y §15.10.1",
            status=CheckStatus.INFO,
        )
    )

    # --- Flexión longitudinal: cara inferior y, si procede, cara superior ----
    ancho = layout.transverse_width_m
    rho_min, rho_ref = code.rho_min_temperature(steel.rho_min_fy_MPa, steel.bar_type)
    # M3: con la T, los mínimos de §10.5.4 y §9.7 sobre el área bruta de la sección (ancho equivalente Ag/h).
    area_t = (ancho * tee.flange_thickness_m + tee.web_width_m * (h_m - tee.flange_thickness_m)) if tee else None
    minimos = two_face_minimum(area_t / h_m if tee is not None else ancho, h_m, rho_min, rho_ref)
    hay_negativo = dia_neg is not None and dia_neg.has_negative_moment
    # §21.12.2.4 (P12-19): con levantamiento sísmico, el mínimo arriba aunque no haya momento.
    campo_diseno = assess_design_field(_combos_del_campo(layout), B, L)
    levantamiento = [c.name for c in campo_diseno.seismic_uplift]

    def _cara(face: str, Mu: float, x: float, d: float, cover: float, traccionada: bool) -> FaceDesign:
        As_min, gobierna = minimos.for_face(traccionada)
        if tee is not None and face == "superior":
            # M3: tracción arriba, comprime el ala.
            res = design_flexure_tee(Mu, ancho, tee.web_width_m, tee.flange_thickness_m, h_m, d,
                                     concrete.fc_MPa, steel.fy_MPa, steel.bar_type, code, steel.rho_min_fy_MPa)
        else:
            res = design_flexure(
                Mu, b_m=(tee.web_width_m if tee is not None else ancho), h_m=h_m, d_m=d, cantilever_m=0.0,
                fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, bar_type=steel.bar_type, code=code,
                rho_min_fy_MPa=steel.rho_min_fy_MPa,
            )
        As_req = res.As_required_m2 if res.As_required_m2 == res.As_required_m2 else float("nan")
        As_dis = max(As_req, As_min) if As_req == As_req else float("nan")
        return FaceDesign(
            # M3: las barras superiores van en el alma; las inferiores, a lo ancho del ala.
            face=face, Mu_kNm=Mu, x_m=x, width_m=(tee.web_width_m if tee is not None and face == "superior" else ancho),
            d_m=d, cover_m=cover,
            As_required_m2=As_req, As_min_m2=As_min, As_design_m2=As_dis,
            min_governed_by=gobierna, status=res.status,
            note=(
                f"As por flexión = {As_req * 1e4:.2f} cm², mínimo = {As_min * 1e4:.2f} cm² "
                f"({gobierna}) -> diseño {As_dis * 1e4:.2f} cm²"
            ),
        )

    # Defecto corregido el 2026-11-08 (Fase 13): sin momento positivo, el «máximo» caía en el extremo
    # libre, con M = 0, y se exigía allí la longitud de desarrollo con 0 cm disponibles. Sin demanda
    # no hay sección crítica: solo el mínimo, con la referencia en el centro, como en la cara superior.
    bottom = _cara(
        "inferior", dia_pos.M_max_positive_kNm,
        dia_pos.x_M_max_positive_m if dia_pos.M_max_positive_kNm > 1e-9 else layout.longitudinal_length_m / 2.0,
        d_bottom, cover_bottom_m, traccionada=True,
    )
    top = (
        _cara(
            "superior", dia_neg.M_max_negative_kNm, dia_neg.x_M_max_negative_m,
            d_top, cover_top_m, traccionada=True,
        )
        if hay_negativo
        # Solo el mínimo por levantamiento sísmico: la sección de referencia para el
        # desarrollo es el centro, donde la barra dispone de más longitud a cada lado.
        else _cara(
            "superior", 0.0, layout.longitudinal_length_m / 2.0,
            d_top, cover_top_m, traccionada=True,
        )
        if levantamiento
        else None
    )
    combo_de_cara = {
        "inferior": nombre_pos,
        "superior": nombre_neg if hay_negativo else (levantamiento[0] if levantamiento else None),
    }

    # --- Armado real de cada cara ------------------------------------------
    for cara, cover in ((bottom, cover_bottom_m), (top, cover_top_m)):
        if cara is None or cara.As_design_m2 != cara.As_design_m2:
            continue
        # Longitud disponible para desarrollar la barra: desde la sección crítica
        # hasta el extremo MÁS CERCANO de la zapata, descontando el recubrimiento
        # lateral. Se toma el lado corto porque es el que limita.
        Ltot = layout.longitudinal_length_m
        disponible = max(
            min(cara.x_m, Ltot - cara.x_m) - cover_bottom_m, 0.0
        )
        cara.rebar = select_face_rebar(
            cara.face, cara.As_design_m2, width_m=cara.width_m, h_m=h_m, cover_m=cover,
            fy_MPa=steel.fy_MPa, fc_MPa=concrete.fc_MPa, available_length_m=disponible,
            calculated_tension=cara.face != "superior" or hay_negativo,
            hook_type=bottom_hooks[0] if cara.face == "inferior" else "ninguno",
            declared=(None if declared is None else
                      declared.bottom_longitudinal if cara.face == "inferior" else declared.top_longitudinal),
            Mu_kNm=cara.Mu_kNm, code=code,
            phi_Mn_fn=(None if tee is None else
                       (lambda As, d_r, _f=cara.face: tee_phi_Mn_kNm(As, ancho, tee.web_width_m, tee.flange_thickness_m,
                                                                     d_r, concrete.fc_MPa, steel.fy_MPa, code)
                        if _f == "superior" else
                        nominal_flexural_strength_kNm(As, tee.web_width_m, d_r, concrete.fc_MPa, steel.fy_MPa, code))),
        )

    for etiqueta, cara in (("flexure_bottom", bottom), ("flexure_top", top)):
        if cara is None:
            continue
        trace.add(
            CalculationTraceEntry(
                id=etiqueta,
                description=f"Flexión longitudinal, cara {cara.face}",
                equation_symbolic="As = f(Mu, b, d, f'c, fy) con bloque 0,85f'c",
                equation_substituted=cara.note,
                result_value=cara.As_design_m2 * 1e4, result_unit="cm²",
                hypotheses=[
                    f"Peralte efectivo {cara.d_m:.4f} m medido desde la fibra comprimida de "
                    f"esta cara, con recubrimiento {cara.cover_m:.3f} m.",
                    f"Mínimo de dos caras: {TWO_FACE_MIN_REFERENCE}.",
                ]
                + ([cara.rebar.note] if cara.rebar else [])
                + ([cara.rebar.development_note] if cara.rebar else [])
                + [ENVELOPE_DESIGN_NOTE]
                + (_notas_despegue(cara.face, con_despegue, sin_factor, levantamiento, hay_negativo)),
                governing_combo=combo_de_cara[cara.face],
                code_name="E.060",
                code_reference=(
                    f"§10.2 y §15.4.1; mínimo por {cara.min_governed_by}"
                    + ("; §21.12.2.4" if cara.face == "superior" and levantamiento else "")
                ),
                # El estado incluye ya la longitud de desarrollo y la separación máxima:
                # `select_face_rebar` degrada a FAIL si alguna no cumple. Sin el factor de CM
                # en una combinación que despega, la cara superior queda NO VERIFICADA (P12-15).
                status=CheckStatus.worst(
                    [cara.rebar.status if cara.rebar is not None else cara.status]
                    + ([CheckStatus.NOT_VERIFIED] if cara.face == "superior" and sin_factor else [])
                ),
            )
        )
        falla_declarada = declared_failure(cara.rebar.note) if cara.rebar is not None else None
        if falla_declarada is not None:
            descartar(etiqueta, "armado_declarado", cara.face,
                      f"Flexión longitudinal, cara {cara.face}: {DECLARED_DISCARD}.")
        elif cara.status is CheckStatus.FAIL:
            descartar(etiqueta, "seccion", cara.face,
                      f"Flexión longitudinal, cara {cara.face}: sección insuficiente.")
        if cara.rebar is not None and not cara.rebar.development_ok:
            descartar(
                etiqueta, "longitud_desarrollo", cara.face,
                f"Cara {cara.face}: longitud de desarrollo insuficiente "
                f"({cara.rebar.ld_required_m * 100:.1f} cm exigidos frente a "
                f"{cara.rebar.ld_available_m * 100:.1f} cm disponibles, E.060 §15.6 y Cap. 12)."
            )
        if cara.rebar is not None and not cara.rebar.spacing_ok:
            descartar(
                etiqueta, "separacion", cara.face,
                f"Cara {cara.face}: separación {cara.rebar.spacing_m * 100:.1f} cm supera el "
                f"límite de {cara.rebar.spacing_limit_m * 100:.1f} cm ({cara.rebar.spacing_reference})."
            )

    if top is None:
        trace.add(
            CalculationTraceEntry(
                id="flexure_top",
                description="Flexión longitudinal, cara superior",
                equation_symbolic="—",
                equation_substituted=(
                    "El diagrama no produce momento negativo en ninguna sección: la cara "
                    "superior no trabaja a tracción por flexión."
                    if not sin_factor else
                    "Sin factor de CM del peso propio en " + ", ".join(sin_factor)
                    + ", combinaciones que despegan: no se puede calcular su momento negativo."
                ),
                result_value=0.0, result_unit="kN·m",
                hypotheses=[
                    "No se diseña acero superior POR FLEXIÓN. El refuerzo por cambios "
                    "volumétricos de §9.7 sigue siendo exigible con independencia de esto."
                ] + _notas_despegue("superior", con_despegue, sin_factor, levantamiento, False),
                code_name="E.060", code_reference="§15.4.1",
                status=CheckStatus.NOT_VERIFIED if sin_factor else CheckStatus.INFO,
            )
        )

    # --- Cortante unidireccional longitudinal --------------------------------
    shear = check_shear_oneway(
        corte_V.Vu_kN, concrete.fc_MPa, bw_m=ancho, d_m=d_bottom, code=code
    )
    trace.add(
        CalculationTraceEntry(
            id="shear_longitudinal",
            description="Cortante unidireccional en la dirección longitudinal",
            equation_symbolic="Vc = 0,17·sqrt(f'c)·bw·d",
            equation_substituted=shear.equation_substituted,
            result_value=shear.Vu_kN, result_unit="kN",
            hypotheses=[
                "Vu tomado del diagrama, no de una fórmula de voladizo: en una zapata de "
                "varias columnas el cortante no es monótono.",
                corte_V.note,
                "Sección crítica a d de la cara de cada columna, a cada lado (E.060 §15.5.2 y "
                "§11.1.3.1, decisión C1 del proyectista 2026-10-13). Interpretación: la zapata es "
                "una viga invertida —la columna es el apoyo y la presión del suelo, la carga—, "
                "de modo que se cumplen (a) y (b) de §11.1.3; si otra columna queda entre la "
                "cara y la sección, no se cumple (c) y ese lado se toma en la cara. Con presión "
                "no negativa, V es monótono entre cargas y el máximo fuera de esas zonas está "
                "en las propias secciones críticas.",
                "E.060 §11.5.6.1(a) exime a losas y zapatas del refuerzo mínimo de cortante.",
                CONCRETE_ONLY_SHEAR_CRITERION,
                ENVELOPE_DESIGN_NOTE,
            ],
            governing_combo=nombre_V,
            code_name="E.060", code_reference=shear.code_reference, status=shear.status,
        )
    )
    # C-V. Criterio del programa: concreto solo. Vu > φVc deja la entrada en FAIL y la geometría
    # se descarta. Hasta la auditoría C-V aquí se dimensionaban estribos (check_beam_shear con
    # 2 ramas sobre todo el ancho) que NO intervenían en la aceptación: la entrada del concreto
    # seguía en FAIL. Se retiraron para no sugerir que el motor cuenta con Vs. Implementar
    # Vn = Vc + Vs es una decisión pendiente (ramas y separación transversal, alcance de
    # §11.12.3, sección crítica de §15.5.2); ver docs/auditoria_cv_cortante_longitudinal_combinada.md.
    stirrups = None
    if tee is not None:
        # M3-4: el alma de la T, con estribos y el mínimo de §11.5.6 (no es losa ni zapata: no hay exención). Solo
        # la T usa el motor de cortante con estribos; la combinada rectangular sigue con C-V (concreto solo).
        from engine.beam.beam_shear import MAX_FYT_SHEAR_MPA, check_beam_shear

        stirrups = check_beam_shear(
            corte_V.Vu_kN, tee.web_width_m, h_m, d_bottom, concrete.fc_MPa, min(steel.fy_MPa, MAX_FYT_SHEAR_MPA),
            phi=code.phi_factors().cortante,
            stirrup_diameter_mm=rebar_by_designation(tee.stirrup_designation).diameter_mm,
            n_legs=tee.stirrup_legs, is_slab_or_footing=False,
        )
        entrada_v = trace.entries[-1]
        entrada_v.description = "Cortante longitudinal en el alma de la sección T (Vc + Vs)"
        entrada_v.equation_symbolic = "Vu ≤ φ(Vc + Vs); Vs = Av·fyt·d/s ≤ 0,66·√f'c·bw·d"
        entrada_v.equation_substituted = (f"bw = {tee.web_width_m:.3f} m, d = {d_bottom:.4f} m | "
                                          f"{stirrups.equation_substituted}")
        entrada_v.hypotheses = [TEE_NOTE, TEE_STIRRUP_NOTE.format(barra=tee.stirrup_designation, ramas=tee.stirrup_legs),
                                corte_V.note, stirrups.message]
        entrada_v.code_reference = f"E.060 {stirrups.code_reference}"
        entrada_v.status = CheckStatus.PASS if stirrups.status_ok else CheckStatus.FAIL
        if not stirrups.status_ok:
            descartar("shear_longitudinal", "alma_sin_capacidad", None,
                      f"Cortante longitudinal en el alma: {stirrups.message}")
    elif shear.status is CheckStatus.FAIL:
        descartar(
            "shear_longitudinal", "concreto_solo", None,
            f"Cortante longitudinal: Vu = {shear.Vu_kN:.1f} kN > φVc = {shear.phi_Vc_kN:.1f} kN "
            f"(criterio del programa: resistencia del concreto solo; el refuerzo de cortante no "
            f"está implementado en la zapata combinada)."
        )

    # --- Franjas transversales (CRITERIO de modelación) ----------------------
    transversal = "Y" if layout.longitudinal_direction == "X" else "X"
    dim_transversal = L if transversal == "Y" else B
    tiras: list[TransverseStrip] = []
    # Corrida: el muro da la sección y su eje es el de sus nudos (APOYO_SIN_SECCION).
    muro_elemento = None
    muro_offset = 0.0
    demanda_metro = None
    if strip is None and tee is not None:
        # M3: la combinada con T diseña el ala por metro desde la cara del alma, como la corrida.
        muro_offset = next(iter(desplazamientos_t))
        etiqueta_t = "ALMA"
        t_sec = tee.web_width_m
        combos_metro = [
            (nombre, P, ex, ey) for nombre, P, ex, ey, _ in _combos_del_campo(layout) if P > 0.0
        ]
        demanda_metro = per_meter_transverse_demand(
            combos_metro, B, L, layout.longitudinal_direction, muro_offset, t_sec, d_ala,
        )
        largo_c = layout.longitudinal_length_m
        Mu_total = demanda_metro.Mu_kNm_per_m * largo_c
        res = design_flexure(
            Mu_total, b_m=largo_c, h_m=tee.flange_thickness_m, d_m=d_ala,
            cantilever_m=demanda_metro.cantilever_section_m,
            fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, bar_type=steel.bar_type, code=code,
            rho_min_fy_MPa=steel.rho_min_fy_MPa,
        )
        armado = (
            select_face_rebar(
                "inferior", res.As_design_m2, width_m=largo_c, h_m=tee.flange_thickness_m, cover_m=cover_bottom_m,
                fy_MPa=steel.fy_MPa, fc_MPa=concrete.fc_MPa,
                available_length_m=max(demanda_metro.cantilever_section_m - cover_bottom_m, 0.0),
                hook_type=bottom_hooks[1],
                declared=declared.transverse if declared is not None else None, Mu_kNm=Mu_total, code=code,
            )
            if res.As_design_m2 == res.As_design_m2 else None
        )
        estado_tira = armado.status if armado else res.status
        tiras.append(TransverseStrip(
            column_label=etiqueta_t, strip_width_m=largo_c, cantilever_m=demanda_metro.cantilever_section_m,
            Mu_kNm=Mu_total, As_required_m2=res.As_required_m2, As_min_m2=res.As_min_m2,
            As_design_m2=res.As_design_m2, rebar=armado, status=estado_tira, criterion_note=STRIP_PER_METER_NOTE,
        ))
        trace.add(CalculationTraceEntry(
            id=f"transverse_strip_{etiqueta_t}",
            description="Flexión transversal del ala de la sección T, por metro, desde la cara del alma",
            equation_symbolic="Mu/m = máx ∫ q⁺(s_extremo, t)·|t − t_cara| dt ; As = f(Mu/m · L)",
            equation_substituted=(
                f"voladizo {demanda_metro.cantilever_section_m:.4f} m ({demanda_metro.side}), "
                f"s = {demanda_metro.longitudinal_position_m:+.3f} m, hf = {tee.flange_thickness_m:.3f} m, "
                f"d = {d_ala:.4f} m, Mu = {demanda_metro.Mu_kNm_per_m:.2f} kN·m/m -> "
                f"As = {res.As_design_m2 * 1e4 / largo_c:.2f} cm²/m"
            ),
            result_value=res.As_design_m2 * 1e4 / largo_c, result_unit="cm²/m",
            hypotheses=[TEE_NOTE, STRIP_PER_METER_NOTE] + ([armado.note, armado.development_note] if armado else []),
            governing_combo=demanda_metro.combo,
            code_name="E.060", code_reference="§15.4.1; §15.4.2; §10.2",
            status=estado_tira,
        ))
        if estado_tira is CheckStatus.FAIL:
            motivo, aspecto = "sección insuficiente", "seccion"
            if armado is not None and declared_failure(armado.note) is not None:
                motivo, aspecto = DECLARED_DISCARD, "armado_declarado"
            elif armado is not None and not armado.development_ok:
                aspecto = "longitud_desarrollo"
                motivo = (f"longitud de desarrollo insuficiente ({armado.ld_required_m * 100:.1f} cm "
                          f"exigidos frente a {armado.ld_available_m * 100:.1f} cm disponibles)")
            elif armado is not None and not armado.spacing_ok:
                motivo, aspecto = "separación por encima del límite de §10.5.4", "separacion"
            descartar(f"transverse_strip_{etiqueta_t}", aspecto, etiqueta_t,
                      f"Franja transversal del ala: {motivo}.")
    if strip is not None:
        nudos = [
            c for c in layout.columns
            if c.placement.column.element_type == "APOYO_SIN_SECCION" and not c.beam_connection
        ]
        if not nudos:
            raise ValueError("Una zapata corrida necesita los nudos del muro (APOYO_SIN_SECCION).")
        desplazamientos = {
            round(c.offset_y_m if transversal == "Y" else c.offset_x_m, 9) for c in nudos
        }
        if len(desplazamientos) != 1:
            raise ValueError(
                f"Los nudos de un muro recto están en un mismo eje; se recibieron {sorted(desplazamientos)}."
            )
        muro_offset = desplazamientos.pop()
        muro_elemento = strip.wall_element(layout.longitudinal_length_m, layout.longitudinal_direction)
        sec_muro = element_section(muro_elemento)
        t_sec = sec_muro.by_m if transversal == "Y" else sec_muro.bx_m
        d_tr, h_tr, c_extra = d_bottom, h_m, (strip.wall_thickness_m - t_sec) / 2.0
        if tee is not None:
            # M3: el ala en voladizo desde la cara del ALMA, con su espesor y su peralte.
            t_sec, d_tr, h_tr, c_extra = tee.web_width_m, d_ala, tee.flange_thickness_m, 0.0
        combos_metro = [
            (nombre, P, ex, ey) for nombre, P, ex, ey, _ in _combos_del_campo(layout) if P > 0.0
        ]
        demanda_metro = per_meter_transverse_demand(
            combos_metro, B, L, layout.longitudinal_direction, muro_offset, t_sec, d_tr,
        )
        largo_c = layout.longitudinal_length_m
        Mu_total = demanda_metro.Mu_kNm_per_m * largo_c
        res = design_flexure(
            Mu_total, b_m=largo_c, h_m=h_tr, d_m=d_tr,
            cantilever_m=demanda_metro.cantilever_section_m,
            fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, bar_type=steel.bar_type, code=code,
            rho_min_fy_MPa=steel.rho_min_fy_MPa,
        )
        # El desarrollo se mide desde la CARA del muro (M3 B); el momento, desde su sección.
        c_cara = max(demanda_metro.cantilever_section_m - c_extra, 0.0)
        armado = (
            select_face_rebar(
                "inferior", res.As_design_m2, width_m=largo_c, h_m=h_tr, cover_m=cover_bottom_m,
                fy_MPa=steel.fy_MPa, fc_MPa=concrete.fc_MPa,
                available_length_m=max(c_cara - cover_bottom_m, 0.0),
                declared=declared.transverse if declared is not None else None, Mu_kNm=Mu_total, code=code,
            )
            if res.As_design_m2 == res.As_design_m2 else None
        )
        estado_tira = armado.status if armado else res.status
        tiras.append(
            TransverseStrip(
                column_label=strip.wall_label, strip_width_m=largo_c,
                cantilever_m=demanda_metro.cantilever_section_m, Mu_kNm=Mu_total,
                As_required_m2=res.As_required_m2, As_min_m2=res.As_min_m2,
                As_design_m2=res.As_design_m2, rebar=armado, status=estado_tira,
                criterion_note=STRIP_PER_METER_NOTE,
            )
        )
        trace.add(
            CalculationTraceEntry(
                id=f"transverse_strip_{strip.wall_label}",
                description=f"Flexión transversal de la {'corrida' if es_corrida else 'combinada bajo muro'}, por metro, "
                            f"bajo el muro {strip.wall_label}",
                equation_symbolic="Mu/m = máx ∫ q⁺(s_extremo, t)·|t − t_sección| dt ; As = f(Mu/m · L)",
                equation_substituted=(
                    f"voladizo {demanda_metro.cantilever_section_m:.4f} m ({demanda_metro.side}), "
                    f"s = {demanda_metro.longitudinal_position_m:+.3f} m, "
                    f"Mu = {demanda_metro.Mu_kNm_per_m:.2f} kN·m/m -> "
                    f"As = {res.As_design_m2 * 1e4 / largo_c:.2f} cm²/m"
                ),
                result_value=res.As_design_m2 * 1e4 / largo_c, result_unit="cm²/m",
                hypotheses=[STRIP_PER_METER_NOTE]
                + ([armado.note, armado.development_note] if armado else []),
                governing_combo=demanda_metro.combo,
                code_name="E.060", code_reference="§15.4.1; §15.4.2; §10.2",
                status=estado_tira,
            )
        )
        if armado is not None and demanda_metro.combo is not None:
            trace.add(wall_side_development_entry(
                strip, armado.ld_required_m, muro_offset, layout.transverse_width_m / 2.0, cover_bottom_m,
                demanda_metro.side,
            ))
        if estado_tira is CheckStatus.FAIL:
            motivo, aspecto = "sección insuficiente", "seccion"
            if armado is not None and declared_failure(armado.note) is not None:
                motivo, aspecto = DECLARED_DISCARD, "armado_declarado"
            elif armado is not None and not armado.development_ok:
                aspecto = "longitud_desarrollo"
                motivo = (
                    f"longitud de desarrollo insuficiente ({armado.ld_required_m * 100:.1f} cm "
                    f"exigidos frente a {armado.ld_available_m * 100:.1f} cm disponibles)"
                )
            elif armado is not None and not armado.spacing_ok:
                motivo, aspecto = "separación por encima del límite de §10.5.4", "separacion"
            descartar(f"transverse_strip_{strip.wall_label}", aspecto, strip.wall_label,
                      f"Franja transversal de {strip.wall_label}: {motivo}.")
    nudos_de = {} if strip is not None else _nudos_de_viga_por_columna(layout)
    absorbidos = {n.label: c for c, ns in nudos_de.items() for n in ns}
    # V3-g A (2026-11-10): las columnas de una fila con viga a cada lado se diseñan en la dirección de las
    # vigas con el diagrama de su eje; no tienen franja en voladizo.
    en_fila = {c: f for f in (axis_rows or []) for c in f.columns}
    en_fila.update({n: en_fila[c] for n, c in absorbidos.items() if c in en_fila})
    for col in ([] if strip is not None or tee is not None else layout.columns):
        if not col.loads.factored:
            continue
        if col.label in en_fila:
            trace.add(CalculationTraceEntry(
                id=f"transverse_strip_{col.label}",
                description=f"Franja transversal en {col.label}",
                equation_symbolic="sin franja en voladizo: la fila se diseña con el diagrama de su eje",
                equation_substituted=f"{col.label} -> {en_fila[col.label].label}",
                result_value=0.0, result_unit="cm²",
                hypotheses=[AXIS_ROW_STRIP_NOTE],
                code_name="E.060", code_reference="§15.4.2 y §15.5.2 (en la entrada de la fila)",
                status=CheckStatus.INFO,
            ))
            continue
        if col.label in absorbidos:
            trace.add(CalculationTraceEntry(
                id=f"transverse_strip_{col.label}",
                description=f"Franja transversal en {col.label}",
                equation_symbolic="sin franja propia: su carga entra en la franja de la columna de su posición",
                equation_substituted=f"{col.label} -> franja de {absorbidos[col.label]}",
                result_value=0.0, result_unit="cm²",
                hypotheses=[BEAM_NODE_STRIP_NOTE.format(nudos=col.label)],
                code_name="E.060", code_reference="§10.2 (diseño de la sección); ancho de franja: CRITERIO",
                status=CheckStatus.INFO,
            ))
            continue
        nudos = nudos_de.get(col.label, [])
        carga_franja = _con_nudos(col, nudos) if nudos else col
        # El voladizo se mide con el lado de la columna EN la dirección transversal; el ancho
        # de la franja, con el lado PARALELO al eje longitudinal, que es la dirección en que
        # la franja tiene ancho (OV-1, aprobada el 2026-10-29: antes se usaba el lado
        # transversal para las dos cosas, y con columnas rectangulares la franja salía de otro
        # ancho). Es la misma dirección en que D-1c mide la longitud cubierta por las franjas.
        b_col = layout.column_width_along(col, transversal)
        # Fase 13 (D13-2 A): el voladizo que flexiona se mide desde la sección del elemento; el
        # desarrollo de la barra, desde la cara (M3 B). Para COLUMNA y PLACA coinciden.
        b_sec = _ancho_seccion(col, transversal)
        longitudinal = layout.longitudinal_direction
        c_long = layout.column_width_along(col, longitudinal)
        dim_longitudinal = layout.longitudinal_length_m
        ancho_franja = min(c_long + 2.0 * TRANSVERSE_STRIP_EXTENSION_FACTOR * d_bottom, dim_longitudinal)
        off = col.offset_y_m if transversal == "Y" else col.offset_x_m
        cants = (dim_transversal / 2.0 + off - b_sec / 2.0, dim_transversal / 2.0 - off - b_sec / 2.0)
        combo, voladizo, Mu, e_franja, lado, imposibles = _transverse_strip_moment(
            carga_franja, transversal, dim_transversal, b_col, ancho_franja, off, cants,
        )
        res = design_flexure(
            Mu, b_m=ancho_franja, h_m=h_m, d_m=d_bottom, cantilever_m=voladizo,
            fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, bar_type=steel.bar_type, code=code,
            rho_min_fy_MPa=steel.rho_min_fy_MPa,
        )
        # Armado de la franja. La barra transversal arranca en la cara de la columna
        # y llega hasta el borde: la longitud disponible es el voladizo menos el
        # recubrimiento lateral.
        armado_franja = (
            select_face_rebar(
                "inferior", res.As_design_m2, width_m=ancho_franja, h_m=h_m,
                cover_m=cover_bottom_m, fy_MPa=steel.fy_MPa, fc_MPa=concrete.fc_MPa,
                available_length_m=max(voladizo - (b_col - b_sec) / 2.0 - cover_bottom_m, 0.0),
                hook_type=bottom_hooks[1],
                declared=declared.transverse if declared is not None else None, Mu_kNm=Mu, code=code,
            )
            if res.As_design_m2 == res.As_design_m2
            else None
        )
        estado_franja = armado_franja.status if armado_franja else res.status
        if imposibles and not estado_franja.discards:
            # La carga de la columna cae fuera de la franja en alguna combinación: no hay
            # campo que la equilibre y su momento no puede demostrarse (CLAUDE.md §18).
            estado_franja = CheckStatus.NOT_VERIFIED
        tiras.append(
            TransverseStrip(
                column_label=col.label, strip_width_m=ancho_franja, cantilever_m=voladizo,
                Mu_kNm=Mu, As_required_m2=res.As_required_m2, As_min_m2=res.As_min_m2,
                As_design_m2=res.As_design_m2, rebar=armado_franja, status=estado_franja,
                criterion_note=TRANSVERSE_STRIP_NOTE,
            )
        )
        trace.add(
            CalculationTraceEntry(
                id=f"transverse_strip_{col.label}",
                description=f"Franja transversal bajo la columna {col.label}",
                equation_symbolic=(
                    "Mu = máx sobre las factorizadas y los dos voladizos de ∫ q(s)·|s − s_cara| ds, "
                    "con q la carga de la columna sobre la franja y su excentricidad transversal "
                    "e = (M_transversal + P·desplazamiento)/P; con e = 0, Mu = P·c²/(2·W)"
                ),
                equation_substituted=(
                    f"ancho de franja {ancho_franja:.4f} m, voladizo {voladizo:.4f} m ({lado}), "
                    f"e = {e_franja:+.4f} m, Mu={Mu:.2f} kN·m -> As={res.As_design_m2 * 1e4:.2f} cm²"
                ),
                result_value=res.As_design_m2 * 1e4, result_unit="cm²",
                hypotheses=[TRANSVERSE_STRIP_NOTE, TRANSVERSE_STRIP_ECCENTRICITY_NOTE]
                + ([BEAM_NODE_STRIP_NOTE.format(nudos=", ".join(n.label for n in nudos))] if nudos else [])
                + ([TRANSVERSE_STRIP_IMPOSSIBLE_NOTE + " Combinaciones: " + ", ".join(imposibles) + "."]
                   if imposibles else [])
                + ([armado_franja.note, armado_franja.development_note] if armado_franja else []),
                governing_combo=combo.name,
                code_name="E.060", code_reference="§10.2 (diseño de la sección); ancho de franja: CRITERIO",
                status=estado_franja,
            )
        )
        if estado_franja is CheckStatus.FAIL:
            motivo, aspecto = "sección insuficiente", "seccion"
            if armado_franja is not None and declared_failure(armado_franja.note) is not None:
                motivo, aspecto = DECLARED_DISCARD, "armado_declarado"
            elif armado_franja is not None and not armado_franja.development_ok:
                aspecto = "longitud_desarrollo"
                motivo = (
                    f"longitud de desarrollo insuficiente "
                    f"({armado_franja.ld_required_m * 100:.1f} cm exigidos frente a "
                    f"{armado_franja.ld_available_m * 100:.1f} cm disponibles)"
                )
            elif armado_franja is not None and not armado_franja.spacing_ok:
                motivo, aspecto = "separación por encima del límite de §10.5.4", "separacion"
            descartar(f"transverse_strip_{col.label}", aspecto, col.label,
                      f"Franja transversal de {col.label}: {motivo}.")

    # --- Filas diseñadas con el diagrama de su eje (V3-g A, 2026-11-10) ---
    for fila in axis_rows or []:
        _disenar_fila(
            fila, trace, descartar, h_m=h_m, d_bottom=d_bottom, d_top=d_top, cover_bottom_m=cover_bottom_m,
            cover_top_m=cover_top_m, concrete=concrete, steel=steel, code=code, hook=bottom_hooks[1],
            dim_transversal=dim_transversal,
        )

    # --- Acero transversal mínimo fuera de las franjas (D-1c, E.060 §15.10.4) ---
    # En la corrida el armado transversal corre en toda la longitud: no hay nada fuera.
    fuera = None if strip is not None or tee is not None else _transverse_outside_strips(
        layout, tiras, transversal, dim_transversal, h_m, cover_bottom_m, concrete, steel, code,
        hook_type=bottom_hooks[1], declared=declared.transverse if declared is not None else None,
        extra_intervals=[(f.tramo[0] - layout.longitudinal_length_m / 2.0,
                          f.tramo[1] - layout.longitudinal_length_m / 2.0) for f in axis_rows or []],
    )
    if fuera is not None:
        rb = fuera.rebar
        trace.add(
            CalculationTraceEntry(
                id="transverse_outside_strips",
                description="Acero transversal mínimo fuera de las franjas",
                equation_symbolic="As_min = ρ·L_fuera·h  (L_fuera = longitud no cubierta por las franjas)",
                equation_substituted=(
                    f"ρ = {fuera.rho_min:g}, L_fuera = {fuera.length_m:.4f} m, h = {h_m:.3f} m -> "
                    f"As_min = {fuera.As_min_m2 * 1e4:.2f} cm²"
                    + (f" -> {rb.bar_designation} @ {rb.spacing_m * 100:.1f} cm" if rb else "")
                ),
                result_value=fuera.As_min_m2 * 1e4, result_unit="cm²",
                hypotheses=[TRANSVERSE_OUTSIDE_NOTE]
                + ([rb.note, rb.development_note] if rb else []),
                code_name="E.060",
                code_reference="§15.10.4 -> §10.5.4 -> §9.7.2; separación §10.5.4; desarrollo §9.7.6",
                status=fuera.status,
            )
        )
        if fuera.status is CheckStatus.FAIL:
            motivo, aspecto = "sección insuficiente", "seccion"
            if rb is not None and declared_failure(rb.note) is not None:
                motivo, aspecto = DECLARED_DISCARD, "armado_declarado"
            elif rb is not None and not rb.development_ok:
                aspecto = "longitud_desarrollo"
                motivo = (
                    f"longitud de desarrollo insuficiente ({rb.ld_required_m * 100:.1f} cm "
                    f"exigidos frente a {rb.ld_available_m * 100:.1f} cm disponibles)"
                )
            elif rb is not None and not rb.spacing_ok:
                motivo, aspecto = "separación por encima del límite de §10.5.4", "separacion"
            descartar("transverse_outside_strips", aspecto, None,
                      f"Acero transversal mínimo fuera de las franjas: {motivo}.")

    # --- Cortante unidireccional TRANSVERSAL (E.060 §15.5.1 -> §11.12.1.1) ---
    #
    # AUDITORÍA DE PARIDAD (hallazgo H2, 2026-09-19). La combinada verificaba el cortante
    # LONGITUDINAL y no el transversal; la aislada verifica los dos. §11.12.1.1 exige
    # investigar el plano que atraviesa el ancho TOTAL, sin distinguir dirección.
    #
    # Criterio aprobado por el usuario: sección crítica a d de la cara de la columna,
    # b_w = longitud completa de la zapata en ese plano, y Vu integrando la presión de
    # contacto sobre el área que queda fuera. Ver las tres notas de arriba.
    peor_vu, peor_vu_combo, peor_vu_col, peor_vu_c = 0.0, "", "", 0.0
    por_metro = strip is not None or tee is not None
    if por_metro:
        # Corrida y sección T: por metro, con la presión pico y desde la sección del muro o la cara del alma (b_w = 1 m).
        peor_vu = demanda_metro.Vu_kN_per_m
        peor_vu_combo = demanda_metro.Vu_combo or ""
        peor_vu_col = strip.wall_label if strip is not None else "ALMA"
        peor_vu_c = demanda_metro.cantilever_section_m
    # Solo las FACTORIZADAS: el cortante es diseño por resistencia (E.060 §15.2.1).
    sin_fila = [c for c in layout.columns if c.label not in en_fila]
    for nombre in ([] if por_metro or not sin_fila else [c.name for c in layout.columns[0].loads.factored]):
        P_u = 0.0
        M_transv = 0.0
        for col in layout.columns:
            combo = _combo_by_name(col, nombre, factored=True)
            if combo is None:
                continue
            m_col = combo.My_kNm if transversal == "Y" else combo.Mx_kNm
            off_col = col.offset_y_m if transversal == "Y" else col.offset_x_m
            P_u += combo.P_kN
            M_transv += m_col + combo.P_kN * off_col
        if P_u <= 0.0:
            continue
        e_transv = M_transv / P_u
        for col in sin_fila:
            # Fase 13 (D13-2 A): desde la sección del elemento (§15.5.2).
            b_col = _ancho_seccion(col, transversal)
            off = col.offset_y_m if transversal == "Y" else col.offset_x_m
            # (voladizo, ¿está del lado de mayor presión?)
            lados = (
                (dim_transversal / 2.0 - off - b_col / 2.0, e_transv >= 0.0),
                (dim_transversal / 2.0 + off - b_col / 2.0, e_transv < 0.0),
            )
            for voladizo, en_borde_alto in lados:
                if voladizo <= 0.0:
                    continue
                vu = shear_force_at_d_from_face(
                    P_u, abs(e_transv), dim_transversal, voladizo, d_bottom,
                    near_high_edge=en_borde_alto,
                )
                if vu > peor_vu:
                    peor_vu, peor_vu_combo = vu, nombre
                    peor_vu_col, peor_vu_c = col.label, voladizo

    shear_t = check_shear_oneway(
        peor_vu, concrete.fc_MPa, bw_m=(1.0 if por_metro else layout.longitudinal_length_m),
        d_m=(d_ala if tee is not None else d_bottom), code=code,
    )
    trace.add(
        CalculationTraceEntry(
            id="shear_transversal",
            description="Cortante unidireccional transversal (viga ancha)",
            equation_symbolic="Vu <= φVc, con la sección crítica a d de la cara y b_w = longitud total",
            equation_substituted=(
                f"Voladizo transversal gobernante {peor_vu_c:.4f} m en {peor_vu_col or '—'} "
                f"(combinación {peor_vu_combo or '—'}), sección crítica a d = {(d_ala if tee is not None else d_bottom):.4f} m "
                f"de la cara | b_w = {(1.0 if por_metro else layout.longitudinal_length_m):.3f} m | "
                f"{shear_t.equation_substituted}"
            ),
            result_value=shear_t.Vu_kN, result_unit="kN",
            hypotheses=[
                *([STRIP_PER_METER_NOTE] if por_metro else [
                    TRANSVERSE_SHEAR_NOTE,
                    TRANSVERSE_SHEAR_PRESSURE_NOTE,
                    TRANSVERSE_SHEAR_SECTION_NOTE,
                ]),
                "E.060 §11.5.6.1(a) exime a losas y zapatas del refuerzo mínimo de cortante.",
            ],
            governing_combo=peor_vu_combo or None,
            code_name="E.060",
            code_reference=f"§15.5.1 y §15.5.2 -> §11.12.1.1; Vc por {shear_t.code_reference}",
            status=shear_t.status if (por_metro or sin_fila) else CheckStatus.INFO,
        )
    )
    if not por_metro and not sin_fila:
        trace.entries[-1].hypotheses.append(AXIS_ROW_SHEAR_NOTE)
    if shear_t.status is CheckStatus.FAIL:
        descartar(
            "shear_transversal", "concreto_solo", peor_vu_col or None,
            f"Cortante transversal: Vu = {shear_t.Vu_kN:.1f} kN > φVc = {shear_t.phi_Vc_kN:.1f} kN "
            f"(criterio del programa: resistencia del concreto solo; el refuerzo de cortante "
            f"no está implementado en la combinada)."
        )

    # --- Punzonamiento por columna (motor de la Fase 1C) --------------------
    # EL CAMPO LO PRODUCE LA RESULTANTE DE TODAS LAS COLUMNAS (2026-09-20).
    #
    # Hasta aquí se pasaba, por cada columna, su propia carga y su excentricidad respecto
    # del centroide de la zapata. Eso describe una zapata que no existe: en K1 —dos
    # columnas iguales y simétricas, sin momento— el campo real es UNIFORME y el alivio
    # bajo el área crítica vale 129,60 kN, mientras que con la carga de una sola columna
    # salían 174,14 kN. Vu quedaba SUBESTIMADO.
    #
    # La carga que punzona sigue siendo la de la columna; lo que cambia es el campo.
    resultantes_factorizadas: dict[str, tuple[float, float, float]] = {}
    for nombre in [c.name for c in layout.columns[0].loads.factored]:
        P_res = Mx_res = My_res = 0.0
        for col in layout.columns:
            k = _combo_by_name(col, nombre, factored=True)
            if k is None:
                continue
            P_res += k.P_kN
            Mx_res += k.Mx_kNm + k.P_kN * col.offset_x_m
            My_res += k.My_kNm + k.P_kN * col.offset_y_m
        if P_res > 0.0:
            resultantes_factorizadas[nombre] = (P_res, Mx_res / P_res, My_res / P_res)

    # --- Fase 12: campo de diseño de la RESULTANTE (P12-9 B, P12-6 B) ------------
    # La misma verificación que la aislada, con la carga que produce el campo: la
    # resultante de todas las columnas respecto del centroide, como en el punzonamiento.
    combos_campo = _combos_del_campo(layout)
    trace.add(design_field_trace_entry(campo_diseno))
    if campo_diseno.status is CheckStatus.FAIL:
        descartar("design_field", "resultante_fuera_de_la_huella", None, DESIGN_FIELD_DISCARD_REASON)

    # --- Acero superior TRANSVERSAL (TBD-C16 en la combinada, 2026-11-05) -----------------
    # El mismo modelo que la aislada (`design_top_reinforcement`, P12-14 a P12-19) con el campo
    # de la RESULTANTE de todas las columnas. Se evalúa la cara transversal de cada columna con
    # el plano a lo largo de toda la zapata y gobierna la peor, como en el cortante transversal
    # (H2: gobierna el voladizo transversal mayor). La dirección longitudinal es `flexure_top`.
    dir_transversal = "Y" if layout.longitudinal_direction == "X" else "X"
    combos_sup = []
    for nombre, P_res, ex_res, ey_res, sismo in combos_campo:
        f_cm, origen = _factor_cm(nombre)
        combos_sup.append(TopCombo(nombre, P_res, ex_res, ey_res, sismo, f_cm, origen))
    transversal_sup: TopDirectionResult | None = None
    entrada_transversal = None
    # En la corrida gobierna la cara del muro (M3 B): se evalúa una sola vez, con su rectángulo.
    elementos_sup = [(c.label, c.placement.column, c.offset_x_m, c.offset_y_m) for c in layout.columns]
    if strip is not None:
        elementos_sup = [(
            strip.wall_label, muro_elemento,
            muro_offset if transversal == "X" else 0.0, muro_offset if transversal == "Y" else 0.0,
        )]
    for rotulo_sup, cc, off_x_sup, off_y_sup in elementos_sup:
        r_col = design_top_reinforcement(
            B_m=B, L_m=L, h_m=h_m,
            element_rect=(
                off_x_sup - cc.bx_m / 2, off_x_sup + cc.bx_m / 2,
                off_y_sup - cc.by_m / 2, off_y_sup + cc.by_m / 2,
            ),
            combos=combos_sup, W_total_kN=self_weight.W_total_kN,
            fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, bar_type=steel.bar_type, code=code,
            rho_min_fy_MPa=steel.rho_min_fy_MPa,
            assumed_db_mm=assumed_bar_diameter_mm, side_cover_m=cover_bottom_m,
            top_cover=top_cover, seismic_uplift_combos=levantamiento,
            top_hooks=(
                ("ninguno", "ninguno") if strip is None else
                (strip.top_hook_type_transverse, "ninguno") if dir_transversal == "X" else
                ("ninguno", strip.top_hook_type_transverse)
            ),
        )
        res = r_col.y if dir_transversal == "Y" else r_col.x
        clave = (res.status.severity, res.Mu_kNm)
        if transversal_sup is None or clave > (transversal_sup.status.severity, transversal_sup.Mu_kNm):
            transversal_sup = res
            entrada_transversal = next(
                e for e in top_reinforcement_trace_entries(r_col)
                if e.id == f"top_reinforcement_{dir_transversal.lower()}"
            )
            entrada_transversal.hypotheses.append(
                f"{'Corrida' if es_corrida else 'Combinada'}: dirección TRANSVERSAL, cara de {rotulo_sup}, la que gobierna entre las "
                "columnas; campo de la resultante de todas ellas. La dirección longitudinal se "
                "diseña con el diagrama (flexure_top)."
            )
    if entrada_transversal is not None:
        trace.add(entrada_transversal)
        if transversal_sup.status is CheckStatus.FAIL:
            descartar(
                entrada_transversal.id, "no_cumple", None,
                TOP_REINFORCEMENT_DISCARD_REASON[dir_transversal],
            )

    estado_longitudinal = trace.by_id("flexure_top").status
    resumen_superior = _ResumenAceroSuperior(
        status=CheckStatus.worst(
            [estado_longitudinal] + ([transversal_sup.status] if transversal_sup else [])
        ),
        summary=(
            "longitudinal: " + (top.note if top is not None else "sin acero")
            + " Transversal: " + (transversal_sup.note if transversal_sup else "—")
        ),
    )
    entrada_levantamiento = uplift_trace_entry(campo_diseno, top=resumen_superior)
    if entrada_levantamiento is not None:
        trace.add(entrada_levantamiento)

    punzonamientos: list[PunchingShearResult] = []
    if strip is not None:
        trace.add(wall_punching_trace_entry(strip.wall_label))
    for col in layout.columns:
        if col.placement.column.element_type == "APOYO_SIN_SECCION":
            if strip is not None:
                continue  # los nudos del muro: la entrada es una sola, la del muro
            # D13-6 A: es una carga, no una columna; no punzona. Se deja constancia en la traza.
            trace.add(
                CalculationTraceEntry(
                    id=f"punching_{col.label}",
                    description=f"Punzonamiento alrededor del apoyo sin sección {col.label}",
                    equation_symbolic="apoyo sin sección → no hay perímetro crítico",
                    equation_substituted=(
                        f"{col.label} es una carga sin sección (D13-6): entra al diagrama, a la "
                        f"resultante y a su franja transversal, y no se verifica a punzonamiento."
                    ),
                    result_value=0.0, result_unit="—",
                    hypotheses=[
                        "D13-6 A (decisión del proyectista, 2026-11-05): la escalera es una carga "
                        "y no una columna que punzone.",
                    ],
                    code_name="E.060", code_reference="§11.12.1.2 (no aplica)",
                    status=CheckStatus.INFO,
                )
            )
            continue
        evaluadas_punzonamiento = []
        d_punz = d_bottom
        if tee is not None:
            # M3-2: el perímetro a d/2 de la cara cae entero en el alma solo si bw ≥ c + d; si no, el d del ala.
            c_t = _ancho_seccion(col, "Y" if layout.longitudinal_direction == "X" else "X")
            d_punz = d_bottom if tee.web_width_m >= c_t + d_bottom - 1e-9 else d_ala
        for combo in col.loads.factored:
            P_campo, ex_campo, ey_campo = resultantes_factorizadas.get(
                combo.name, (combo.P_kN, 0.0, 0.0)
            )
            r = check_punching_shear(
                P_u_column_kN=combo.P_kN, field_P_u_kN=P_campo, B_m=B, L_m=L,
                # Fase 13 (M1 A): desde la sección del elemento.
                bx_m=_ancho_seccion(col, "X"), by_m=_ancho_seccion(col, "Y"), d_m=d_punz,
                fc_MPa=concrete.fc_MPa, code=code,
                Mux_kNm=combo.Mx_kNm, Muy_kNm=combo.My_kNm,
                offset_x_m=col.offset_x_m, offset_y_m=col.offset_y_m,
                ex_m=ex_campo, ey_m=ey_campo,
                tension_declared=col.placement.column.tension_punching_declared,
            )
            evaluadas_punzonamiento.append((combo, r))
        if not evaluadas_punzonamiento:
            continue
        combo, r = max(
            evaluadas_punzonamiento,
            key=lambda item: (item[1].status.severity,
                              item[1].governing_ratio,
                              item[0].P_kN),
        )
        punzonamientos.append(r)
        trace.add(
            CalculationTraceEntry(
                id=f"punching_{col.label}",
                description=f"Punzonamiento alrededor de la {col.placement.column.element_label} {col.label}",
                equation_symbolic=("v_max <= φvn, incluyendo el momento local M_S"
                                   if r.moment_transfer else "Vu <= φVc, con Vc = mín(11-41, 11-42, 11-43)"),
                equation_substituted=r.equation_substituted,
                result_value=r.governing_ratio, result_unit="—",
                hypotheses=[r.completeness_note, AXIS_CONVENTION_NOTE]
                + (
                    [
                        f"Causa del fallo: {r.failure_cause.value} — "
                        f"{PUNCHING_FAILURE_DESCRIPTIONS[r.failure_cause]}."
                    ]
                    if r.failure_cause is not None
                    else []
                ),
                governing_combo=combo.name,
                code_name="E.060", code_reference=r.code_reference, status=r.status,
            )
        )
        if r.status is CheckStatus.FAIL:
            # Fase 5B, D2. El texto NO cambia: es la categoría de descarte de la combinada
            # y el informe agrupa por él. La causa del fallo viaja en `r.failure_cause`
            # y en la hipótesis de la traza, igual que en la aislada y la conectada.
            descartar(
                f"punching_{col.label}",
                r.failure_cause.value if r.failure_cause is not None else "no_cumple",
                col.label,
                f"Punzonamiento en {col.label} no cumple.",
            )

    # --- Fase 12: anclaje de cada elemento (P12-5 A) y estribos de borde (P12-7 A) ----
    if strip is not None:
        trace.add(element_section_trace_entry(muro_elemento, entry_id=f"element_section_{strip.wall_label}"))
        anclaje_muro = anchorage_trace_entry(
            muro_elemento, [k for c in layout.columns for k in c.loads.factored], h_m, cover_bottom_m, db,
            concrete.fc_MPa, steel.fy_MPa,
            entry_id=f"anchorage_{strip.wall_label}",
            element_name=f"{muro_elemento.element_label} {strip.wall_label}",
        )
        trace.add(anclaje_muro)
        if anclaje_muro.status is CheckStatus.FAIL:
            descartar(f"anchorage_{strip.wall_label}", "anclaje", strip.wall_label, ANCHORAGE_DISCARD_REASON)
    for col in layout.columns:
        elemento = col.placement.column
        if strip is not None and elemento.element_type == "APOYO_SIN_SECCION":
            continue  # los nudos del muro no tienen elemento propio
        entrada_seccion = element_section_trace_entry(
            elemento, entry_id=f"element_section_{col.label}"
        )
        if entrada_seccion is not None:
            trace.add(entrada_seccion)
        anclaje = anchorage_trace_entry(
            elemento, col.loads.factored, h_m, cover_bottom_m, db,
            concrete.fc_MPa, steel.fy_MPa,
            entry_id=f"anchorage_{col.label}",
            element_name=f"{elemento.element_label} {col.label}",
        )
        trace.add(anclaje)
        if anclaje.status is CheckStatus.FAIL:
            descartar(f"anchorage_{col.label}", "anclaje", col.label, ANCHORAGE_DISCARD_REASON)
        margenes = (
            B / 2.0 + col.offset_x_m - elemento.bx_m / 2.0,
            B / 2.0 - col.offset_x_m - elemento.bx_m / 2.0,
            L / 2.0 + col.offset_y_m - elemento.by_m / 2.0,
            L / 2.0 - col.offset_y_m - elemento.by_m / 2.0,
        )
        if elemento.element_type == "APOYO_SIN_SECCION":
            continue  # §21.12.2.3 es para columnas y bordes de muros: no aplica a una carga
        estribos = edge_stirrups_trace_entry(
            elemento, margenes, h_m,
            any(c.includes_seismic_loads for c in col.loads.factored),
            entry_id=f"edge_stirrups_{col.label}",
            element_name=f"{elemento.element_label} {col.label}",
        )
        if estribos is not None:
            trace.add(estribos)

    # --- Limitaciones del motor relevantes para ESTE cálculo (H5) -----------------
    # El mismo recorrido del registro que la aislada (depth_solver), una vez por limitación
    # aunque varias columnas la activen. Las que ya refleja una verificación no se duplican.
    vistas: set[str] = set()
    for col in layout.columns:
        for applicable in collect_applicable_limitations(col.loads, soil):
            lim = applicable.limitation
            if lim.enforced_by is not None or lim.id in vistas:
                continue
            vistas.add(lim.id)
            trace.add(
                CalculationTraceEntry(
                    id=f"limitation_{lim.id}",
                    description=f"LIMITACIÓN DEL MOTOR — {lim.title} [{lim.kind.value}]",
                    equation_symbolic="(sin ecuación: verificación no implementada)",
                    equation_substituted=applicable.reason_relevant,
                    result_value=0.0,
                    result_unit="N/A",
                    hypotheses=[lim.description, f"IMPACTO: {lim.impact}"],
                    code_name="E.060/E.050",
                    code_reference=lim.code_reference,
                    status=applicable.status,
                )
            )

    if es_corrida:
        # Comparte el solver, y las hipótesis se escribieron para la combinada: la memoria de una
        # corrida no la llama así. Es prosa: ni los motivos de descarte ni los números cambian.
        for entrada in trace.entries:
            entrada.hypotheses = [
                h.replace("zapata combinada", "zapata corrida").replace("de la combinada", "de la corrida")
                for h in entrada.hypotheses
            ]
    return CombinedFootingResult(
        B_m=B, L_m=L, h_m=h_m, d_bottom_m=d_bottom, d_top_m=d_top,
        longitudinal_direction=layout.longitudinal_direction,
        shape_ratio=ratio, shape_ok=shape_ok,
        contact_pressure=peor_res, contact_combo=peor_combo,
        tee_section=tee,
        service_pressure_breakdown=service_pressure_breakdown(
            peor_combo, B, L, peor_P_col, self_weight, peor_sc, peor_res.qmax_kPa, soil),
        diagram=mejor_dia, diagram_combo=mejor_nombre,
        bottom_face=bottom, top_face=top,
        top_reinforcement_transverse=(
            transversal_sup
            if transversal_sup is not None and (transversal_sup.required or sin_factor
                                                or transversal_sup.status is CheckStatus.NOT_VERIFIED)
            else None
        ),
        transverse_strips=tiras, transverse_outside_strips=fuera, shear_longitudinal=shear,
        shear_reinforcement=stirrups, punching=punzonamientos,
        stability=stability,
        overall_status=trace.overall_status(),
        discard_reasons=discard_reasons, discard_records=discard_records, trace=trace,
    )


FaceDesign.model_rebuild()
TransverseStrip.model_rebuild()
CombinedFootingResult.model_rebuild()


def _rigidez_entry(strip, winkler, EI_w):
    """E.060 §15.2.6: la declaración de cuerpo rígido de la corrida, o Winkler con su k_s (M4-3)."""
    if winkler is not None:
        return winkler_stiffness_trace_entry(strip, winkler.k_s_kNm3, EI_w)
    return rigid_body_trace_entry(strip)
