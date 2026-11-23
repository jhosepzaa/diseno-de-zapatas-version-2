"""Construcción del reporte a partir de resultados YA calculados.

No hay una sola ecuación en este módulo: solo lee el `FootingCandidate`, sus
entradas y el conjunto de alternativas, y los organiza en las 16 secciones.
"""

from __future__ import annotations

from datetime import datetime

from engine.domain.column import Column
from engine.domain.loads import LoadCaseSet
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.search_parameters import DepthSearchParameters, GeometrySearchParameters
from engine.domain.soil import (
    PERUVIAN_NET_PRESSURE_WARNING, PRESSURE_BASIS_DEFINITION, PressureBasis, SoilProfile,
)
from engine.optimization.alternative_generator import Alternative, AlternativeSet
from engine.reports.report_units import ReportUnits
from engine.reports.report_model import (
    TRACE_GROUPS,
    DiscardSummary,
    FootingReport,
    GoverningRow,
    HypothesisItem,
    LimitationItem,
    LoadCombinationRow,
    ReportRow,
    ReportTable,
    status_label,
)
from engine.results.limitations import LIMITATION_REGISTRY
from engine.results.status import CheckStatus
from engine.soil.pressure_breakdown import SERVICE_PRESSURE_BREAKDOWN_NOTE

ENGINE_VERSION = "0.7.0"

CHECK_LABELS = {
    "contact_pressure": "Presión de contacto",
    "flexure_x": "Flexión dirección X",
    "flexure_y": "Flexión dirección Y",
    "shear_x": "Cortante unidireccional X",
    "shear_y": "Cortante unidireccional Y",
    "punching": "Punzonamiento",
    "development_x": "Longitud de desarrollo X",
    "development_y": "Longitud de desarrollo Y",
    "sliding": "Deslizamiento",
    "overturning_x": "Volcamiento eje X",
    "overturning_y": "Volcamiento eje Y",
    "min_depth": "Peralte mínimo",
}


def _f(value: float, digits: int = 2) -> str:
    return f"{value:.{digits}f}"


def _combination_rows(load_case_set: LoadCaseSet, factored: bool) -> list[LoadCombinationRow]:
    source = load_case_set.factored if factored else load_case_set.service
    return [
        LoadCombinationRow(
            name=c.name, type=c.type.value, description=c.description,
            P_kN=c.P_kN, Mx_kNm=c.Mx_kNm, My_kNm=c.My_kNm,
            Hx_kN=c.Hx_kN, Hy_kN=c.Hy_kN, seismic=c.includes_seismic_loads,
        )
        for c in source
    ]


def _collect_hypotheses(alternative: Alternative) -> list[HypothesisItem]:
    """Reúne las hipótesis que el motor registró en cada verificación."""
    items: list[HypothesisItem] = []
    seen: set[str] = set()
    for entry in alternative.candidate.trace.entries:
        for text in entry.hypotheses:
            key = text.strip()
            if not key or key in seen:
                continue
            seen.add(key)
            items.append(
                HypothesisItem(
                    text=key,
                    source=CHECK_LABELS.get(entry.id, entry.description),
                    is_normative_interpretation=(
                        "interpretación" in key.lower() or "no una certeza" in key.lower()
                    ),
                )
            )
    return items


def _per_meter_table(alternative: Alternative) -> ReportTable:
    """M8 (2026-11-23): la flexión por metro de ancho, como la presentan las memorias. Solo presentación: X se reparte
    en el ancho L y Y en el ancho B, que es como el motor diseña cada dirección."""
    c = alternative.candidate
    filas = []
    for eje, f, ancho, barra in (("X", c.flexure_x, c.L_m, c.rebar_x), ("Y", c.flexure_y, c.B_m, c.rebar_y)):
        filas.append([
            eje, _f(ancho), _f(f.cantilever_m), _f(f.Mu_kNm), _f(f.Mu_kNm / ancho),
            _f(f.As_required_m2 * 1e4 / ancho), _f(f.As_min_m2 * 1e4 / ancho),
            f"{barra.bar_designation} @ {barra.spacing_m * 100:.1f} cm" if barra is not None else "—",
            _f(barra.As_provided_m2 * 1e4 / ancho) if barra is not None else "—",
        ])
    return ReportTable(
        title="Flexión por metro de ancho",
        headers=["Dirección", "Ancho (m)", "Voladizo (m)", "Mu total (kN·m)", "Mu (kN·m/m)", "As req. (cm²/m)",
                 "As mín. (cm²/m)", "Armado", "As prov. (cm²/m)"],
        rows=filas,
        note="La flexión en X se reparte en el ancho L y la de Y en el ancho B. Mismos valores que la traza "
             "(flexure_x y flexure_y), divididos por el ancho.",
    )


def pressure_breakdown_table(desglose, u) -> ReportTable | None:
    """M10: desglose de la presión de servicio gobernante, en las unidades del proyectista."""
    if desglose is None:
        return None

    def p(v):
        return u.fmt(v, "pressure")

    filas = [
        ["Columna(s), P/A", u.fmt(desglose.P_column_kN, "force"), p(desglose.q_column_kPa)],
        ["Concreto de la zapata, W_zap/A", u.fmt(desglose.footing_weight_kN, "force"), p(desglose.q_footing_kPa)],
        ["Relleno sobre la zapata, W_rell/A", u.fmt(desglose.backfill_weight_kN, "force"), p(desglose.q_backfill_kPa)],
        ["Sobrecarga sobre el terreno, s/c", u.fmt(desglose.surcharge_kN, "force"), p(desglose.q_surcharge_kPa)],
        ["Presión media (suma)", "—", p(desglose.q_avg_kPa)],
        ["Presión máxima del modelo de contacto (bruta)", "—", p(desglose.qmax_kPa)],
    ]
    if desglose.pressure_basis == "NETA":
        filas.append(["− γ·Df (base NETA declarada)", "—", p(desglose.overburden_kPa)])
    signo = "≤" if desglose.qmax_in_basis_kPa <= desglose.qadm_kPa else ">"
    filas.append([f"Comparada con la admisible declarada ({desglose.pressure_basis})", "—",
                  f"{p(desglose.qmax_in_basis_kPa)} {signo} {p(desglose.qadm_kPa)}"])
    return ReportTable(
        title=f"Desglose de la presión de servicio ({desglose.combo_name}, A = {_f(desglose.area_m2, 3)} m²)",
        headers=["Término", f"Fuerza ({u.label('force')})", f"Presión ({u.label('pressure')})"],
        rows=filas,
        note=SERVICE_PRESSURE_BREAKDOWN_NOTE,
    )


def _rebar_tables(alternative: Alternative) -> list[ReportTable]:
    c = alternative.candidate
    tables: list[ReportTable] = [_per_meter_table(alternative)]
    for direction, options, chosen in (
        ("X", c.rebar_options_x, c.rebar_x),
        ("Y", c.rebar_options_y, c.rebar_y),
    ):
        rows = [
            [
                o.label, str(o.n_bars),
                _f(o.As_required_m2 * 1e4), _f(o.As_min_m2 * 1e4), _f(o.As_provided_m2 * 1e4),
                f"{o.utilization * 100:.0f} %", o.governed_by,
                _f(o.ld_required_m * 1000, 0) if o.ld_required_m else "—",
                _f(o.ld_available_m * 1000, 0) if o.ld_available_m else "—",
            ]
            for o in options
        ]
        tables.append(
            ReportTable(
                title=(
                    f"Dirección {direction} — armado adoptado: "
                    f"{chosen.bar_designation} @ {chosen.spacing_m * 100:.1f} cm"
                ),
                headers=[
                    "Opción", "N.º barras", "As req. (cm²)", "As mín. (cm²)", "As prov. (cm²)",
                    "Utilización", "Gobierna", "ld req. (mm)", "ld disp. (mm)",
                ],
                rows=rows,
                note=(
                    "Solo se listan opciones cuya longitud de desarrollo cabe en el voladizo "
                    "disponible (E.060 §15.6 → Cap. 12)."
                ),
            )
        )
    # Fase 12, P12-6 A: acero de la cara superior, tal como lo resolvió el motor. Solo existe
    # cuando alguna dirección lo requiere o falta el factor de CM (P12-15).
    sup = getattr(c, "top_reinforcement", None)
    if sup is not None:
        filas = []
        for res in (sup.x, sup.y):
            rb = res.rebar
            filas.append([
                res.direction,
                "sí" if res.required else "no",
                _f(res.Mu_kNm) if res.Mu_kNm > 0 else "—",
                _f(res.flexure.As_design_m2 * 1e4) if res.flexure is not None else "—",
                f"{rb.bar_designation} @ {rb.spacing_m * 100:.1f} cm" if rb is not None else "—",
                _f(rb.ld_required_m * 1000, 0) if rb is not None else "—",
                _f(rb.ld_available_m * 1000, 0) if rb is not None else "—",
                res.status.value,
            ])
        tables.append(
            ReportTable(
                title="Acero de la cara superior (E.060 §15.4.1 y §21.12.2.4)",
                headers=["Dirección", "Se requiere", "Mu⁻ (kN·m)", "As diseño (cm²)", "Armado",
                         "ld req. (mm)", "ld disp. (mm)", "Estado"],
                rows=filas,
                note=(
                    "Momento negativo en la cara del elemento con el contacto unilateral de la "
                    "carga total Pu + f_CM·W (P12-14 A); con levantamiento sísmico, el mínimo en las "
                    "dos direcciones (P12-19). El gancho de la barra superior solo cuenta si se "
                    "declara (P12-21 B). Detalle en la traza: top_reinforcement_x y _y."
                ),
            )
        )
    return tables


def _short_direction_table(alternative: Alternative) -> ReportTable | None:
    sd = alternative.candidate.short_direction
    if sd is None:
        return None
    return ReportTable(
        title=f"Distribución en dirección corta — β = {sd.beta:.4f}, γs = {sd.gamma_s:.4f}",
        headers=["Franja", "Ancho (m)", "As asignado (cm²)", "As mínimo (cm²)", "Observación"],
        rows=[
            [
                b.name, _f(b.width_m), _f(b.As_required_m2 * 1e4), _f(b.As_min_m2 * 1e4),
                "Elevado al mínimo §9.7" if b.topped_up else "—",
            ]
            for b in sd.bands
        ],
        note=f"{sd.note} Referencia: {sd.code_reference}.",
    )


def _comparison_table(alternative_set: AlternativeSet, limit: int = 20) -> ReportTable:
    rows = [
        [
            a.id, _f(a.candidate.B_m), _f(a.candidate.L_m), _f(a.candidate.h_m),
            f"{a.candidate.rebar_x.bar_designation} @ {a.candidate.rebar_x.spacing_m * 100:.1f}",
            f"{a.candidate.rebar_y.bar_designation} @ {a.candidate.rebar_y.spacing_m * 100:.1f}",
            _f(a.candidate.contact_pressure.qmax_kPa, 1),
            _f(a.metrics.concrete_volume_m3, 3),
            _f(a.metrics.steel_mass_kg, 1),
            # MA B: acero superior aparte; «—» si no hay.
            _f(a.metrics.top_steel_mass_kg, 1) if a.metrics.top_steel_mass_kg is not None else "—",
            a.candidate.overall_status.value,
        ]
        for a in alternative_set.valid[:limit]
    ]
    note = (
        f"Se muestran {min(limit, len(alternative_set.valid))} de "
        f"{len(alternative_set.valid)} alternativas válidas."
    )
    return ReportTable(
        title="Alternativas válidas",
        headers=["ID", "B (m)", "L (m)", "h (m)", "Acero X", "Acero Y",
                 "q máx (kPa)", "V. concreto (m³)", "Acero inferior (kg)", "Acero superior (kg)", "Estado"],
        rows=rows,
        note=note,
    )


def _discards(alternative_set: AlternativeSet) -> list[DiscardSummary]:
    grouped: dict[str, list] = {}
    for item in alternative_set.discarded:
        if item.representative is None:
            continue
        for reason in item.representative.discard_reasons:
            grouped.setdefault(reason, []).append(item)
    return [
        DiscardSummary(
            reason=reason, count=len(items), example_id=items[0].id,
            example_geometry=f"B = {items[0].B_m:.2f} m, L = {items[0].L_m:.2f} m",
        )
        for reason, items in sorted(grouped.items(), key=lambda kv: -len(kv[1]))
    ]


def _conclusion(alternative: Alternative) -> str:
    c = alternative.candidate
    label = status_label(c.overall_status)
    base = (
        f"La alternativa {alternative.id} (B = {c.B_m:.2f} m, L = {c.L_m:.2f} m, "
        f"h = {c.h_m:.2f} m, d = {c.d_m:.3f} m) resulta {label}."
    )
    if c.overall_status is CheckStatus.FAIL:
        return base + " Motivos: " + " ".join(c.discard_reasons)
    if c.overall_status is CheckStatus.NOT_VERIFIED:
        pending = [e.description for e in c.trace.entries if e.status is CheckStatus.NOT_VERIFIED]
        return (
            base
            + " Existen verificaciones aplicables que NO pudieron ejecutarse por falta de datos: "
            + "; ".join(pending)
            + ". El resultado no puede considerarse conforme mientras esas verificaciones "
            "permanezcan sin realizar."
        )
    if c.overall_status is CheckStatus.WARNING:
        warnings = [e.description for e in c.trace.warning_entries()]
        return base + " Requiere revisión del ingeniero por: " + "; ".join(warnings) + "."
    return (
        base
        + " Todas las verificaciones aplicables se ejecutaron completas y cumplen los "
        "requisitos de las normas E.060 y E.050 implementados por el motor, dentro de las "
        "limitaciones declaradas en la sección 13."
    )


def build_report(
    alternative: Alternative,
    alternative_set: AlternativeSet,
    project_name: str,
    column: Column,
    concrete: MaterialConcrete,
    steel: MaterialSteel,
    soil: SoilProfile,
    load_case_set: LoadCaseSet,
    geometry_params: GeometrySearchParameters,
    depth_params: DepthSearchParameters,
    code_name: str,
    min_depth_interpretation: str,
    pass_conditions: list[str],
    cover_mm: float,
    elapsed_seconds: float,
    generated_at: datetime | None = None,
    units: ReportUnits | None = None,
    combinations_origin_note: str | None = None,
) -> FootingReport:
    # `units` solo decide en qué unidad se ESCRIBE cada número (2026-09-23). Por
    # omisión son las SI del motor, que es como se emitía la memoria hasta esa fecha.
    u = units or ReportUnits()
    c = alternative.candidate
    trace_by_id = {e.id: e for e in c.trace.entries}

    groups = []
    for title, ids in TRACE_GROUPS:
        entries = [trace_by_id[i] for i in ids if i in trace_by_id]
        if entries:
            groups.append((title, entries))
    # Entradas que no encajan en ningún grupo (p. ej. limitaciones emitidas)
    placed = {i for _, ids in TRACE_GROUPS for i in ids}
    extra = [e for e in c.trace.entries if e.id not in placed]
    if extra:
        groups.append(("13b. Limitaciones y notas del motor", extra))

    return FootingReport(
        generated_at=generated_at or datetime.now(),
        engine_version=ENGINE_VERSION,
        units=u,
        code_name=code_name,
        project_name=project_name,
        alternative_id=alternative.id,
        alternative_rank=0,
        final_status=c.overall_status,
        column_rows=[
            ReportRow(label="Sección", value=column.shape),
            ReportRow(label="Dimensión bx", value=u.fmt(column.bx_m, "length"), unit=u.label("length")),
            ReportRow(label="Dimensión by", value=u.fmt(column.by_m, "length"), unit=u.label("length")),
        ],
        soil_rows=[
            ReportRow(label="Presión admisible", value=u.fmt(soil.qadm_kPa, "pressure"),
                      unit=u.label("pressure"), reference=PRESSURE_BASIS_DEFINITION[soil.pressure_basis]),
            *([ReportRow(label="Aviso sobre la base NETA", value=PERUVIAN_NET_PRESSURE_WARNING)]
              if soil.pressure_basis is PressureBasis.NETA else []),
            ReportRow(label="Peso unitario del suelo", value=u.fmt(soil.gamma_kNm3, "unit_weight"),
                      unit=u.label("unit_weight")),
            ReportRow(label="Profundidad de cimentación Df", value=u.fmt(soil.Df_m, "length"),
                      unit=u.label("length")),
            ReportRow(
                label="Coef. fricción suelo-concreto μ",
                value=_f(soil.mu_friction_soil_concrete, 3) if soil.mu_friction_soil_concrete is not None else "no declarado",
            ),
            ReportRow(
                label="FS deslizamiento adoptado",
                value=_f(soil.FS_sliding_required) if soil.FS_sliding_required is not None else "no declarado",
                reference="E.050 no lo prescribe para zapatas aisladas",
            ),
            ReportRow(
                label="FS volcamiento adoptado",
                value=_f(soil.FS_overturning_required) if soil.FS_overturning_required is not None else "no declarado",
                reference="E.050 no lo prescribe para zapatas aisladas",
            ),
            *([ReportRow(
                label="FS volcamiento con sismo adoptado",
                value=_f(soil.FS_overturning_seismic_required),
                reference="Declarado por el proyectista (P12-4); E.030 art. 64.2 exige 1,20",
            )] if soil.FS_overturning_seismic_required is not None else []),
            ReportRow(
                label="Cohesión",
                value=u.fmt(soil.cohesion_kPa, "pressure") if soil.cohesion_kPa is not None else "no declarada",
                unit=u.label("pressure"),
            ),
            ReportRow(label="Origen de los datos", value=soil.source_notes or "no indicado"),
        ],
        material_rows=[
            ReportRow(label="f'c", value=u.fmt(concrete.fc_MPa, "strength", 1), unit=u.label("strength"),
                      reference="E.060 §9.4: mínimo 17 MPa"),
            ReportRow(label="fy", value=u.fmt(steel.fy_MPa, "strength", 1), unit=u.label("strength"),
                      reference="E.060 §9.5: máximo 550 MPa"),
            ReportRow(label="Tipo de barra", value=steel.bar_type),
            ReportRow(label="Peso unitario del concreto", value=u.fmt(concrete.unit_weight_kNm3, "unit_weight"),
                      unit=u.label("unit_weight")),
            ReportRow(label="Recubrimiento", value=_f(cover_mm, 0), unit="mm", reference="E.060 §7.7.1 a)"),
        ],
        service_combinations=_combination_rows(load_case_set, factored=False),
        factored_combinations=_combination_rows(load_case_set, factored=True),
        combinations_note=(
            "Las combinaciones de SERVICIO dimensionan la zapata frente al suelo (E.060 §15.2 y "
            "E.050 art. 17.1); las FACTORIZADAS diseñan el elemento de concreto. El motor las "
            "mantiene separadas y nunca las mezcla."
            + (f" {combinations_origin_note}" if combinations_origin_note else "")
        ),
        hypotheses=_collect_hypotheses(alternative),
        geometry_rows=[
            ReportRow(label="Ancho B (eje X)", value=u.fmt(c.B_m, "length"), unit=u.label("length")),
            ReportRow(label="Largo L (eje Y)", value=u.fmt(c.L_m, "length"), unit=u.label("length")),
            ReportRow(label="Peralte total h", value=u.fmt(c.h_m, "length"), unit=u.label("length")),
            ReportRow(label="Peralte efectivo d", value=u.fmt(c.d_m, "length", 4), unit=u.label("length"),
                      reference="Capa superior de la parrilla (criterio conservador)"),
            ReportRow(label="Área en planta", value=_f(alternative.metrics.footing_area_m2, 3), unit="m²"),
            ReportRow(label="Volumen de concreto", value=_f(alternative.metrics.concrete_volume_m3, 3), unit="m³"),
            ReportRow(label="Masa de acero", value=_f(alternative.metrics.steel_mass_kg, 1), unit="kg",
                      reference="Longitud recta; sin ganchos ni traslapes"),
            ReportRow(label="Volumen de excavación", value=_f(alternative.metrics.excavation_volume_m3, 3), unit="m³"),
        ],
        trace_groups=groups,
        pressure_breakdown_table=pressure_breakdown_table(c.service_pressure_breakdown, u),
        eccentricity_rows=[
            ReportRow(label="Excentricidad ex", value=u.fmt(c.eccentricity_governing.ex_m, "length", 4),
                      unit=u.label("length")),
            ReportRow(label="Excentricidad ey", value=u.fmt(c.eccentricity_governing.ey_m, "length", 4),
                      unit=u.label("length")),
            ReportRow(label="q máximo", value=u.fmt(c.contact_pressure.qmax_kPa, "pressure"),
                      unit=u.label("pressure")),
            ReportRow(label="q mínimo", value=u.fmt(c.contact_pressure.qmin_kPa, "pressure"),
                      unit=u.label("pressure")),
            ReportRow(label="q promedio", value=u.fmt(c.contact_pressure.qavg_kPa, "pressure"),
                      unit=u.label("pressure")),
            ReportRow(
                label="Resultante dentro del núcleo central",
                value="Sí" if c.contact_pressure.within_kern else "No",
                reference="E.060 §15.2: no se consideran tracciones",
            ),
            ReportRow(label="Modelo de contacto", value=c.contact_pressure.model_name),
        ],
        rebar_tables=_rebar_tables(alternative),
        short_direction_table=_short_direction_table(alternative),
        governing_combinations=[
            GoverningRow(
                check=CHECK_LABELS.get(e.id, e.description),
                combination=e.governing_combo,
                status=e.status,
            )
            for e in c.trace.entries
            if e.governing_combo
        ],
        limitations=[
            LimitationItem(
                title=l.title, kind=l.kind.value, code_reference=l.code_reference,
                impact=l.impact, can_cause_false_pass=l.can_cause_false_pass,
            )
            for l in LIMITATION_REGISTRY
        ],
        conclusion=_conclusion(alternative),
        pass_conditions=pass_conditions,
        discarded=_discards(alternative_set),
        discard_note=(
            f"De {alternative_set.n_geometries_evaluated} geometrías evaluadas, "
            f"{len(alternative_set.valid)} resultaron válidas y "
            f"{len(alternative_set.discarded)} fueron descartadas por los motivos siguientes."
        ),
        comparison=_comparison_table(alternative_set),
        search_rows=[
            ReportRow(label="Rango de B", value=f"{_f(geometry_params.B_min_m)} – {_f(geometry_params.B_max_m)}",
                      unit="m", reference=f"incremento {_f(geometry_params.B_step_m)} m"),
            ReportRow(label="Rango de L", value=f"{_f(geometry_params.L_min_m)} – {_f(geometry_params.L_max_m)}",
                      unit="m", reference=f"incremento {_f(geometry_params.L_step_m)} m"),
            ReportRow(label="Rango de h", value=f"{_f(depth_params.h_min_m)} – {_f(depth_params.h_max_m)}",
                      unit="m", reference=f"incremento {_f(depth_params.h_step_m)} m"),
            ReportRow(label="Relación L/B máxima", value=_f(geometry_params.max_LB_ratio)),
            ReportRow(label="Gancho declarado en X", value=depth_params.hook_type_x),
            ReportRow(label="Gancho declarado en Y", value=depth_params.hook_type_y),
            ReportRow(label="Gancho de la barra superior en X", value=depth_params.top_hook_type_x),
            ReportRow(label="Gancho de la barra superior en Y", value=depth_params.top_hook_type_y),
            ReportRow(label="Interpretación de E.060 §15.7", value=min_depth_interpretation,
                      reference="Siempre el peralte efectivo d ≥ 300 mm (interpretación adoptada)"),
        ],
        summary_rows=[
            ReportRow(label="Geometrías evaluadas", value=str(alternative_set.n_geometries_evaluated)),
            ReportRow(label="Alternativas válidas", value=str(len(alternative_set.valid))),
            ReportRow(label="Alternativas descartadas", value=str(len(alternative_set.discarded))),
            ReportRow(label="Tiempo de cálculo", value=_f(elapsed_seconds, 2), unit="s"),
        ],
    )
