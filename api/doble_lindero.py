"""Rutas del doble lindero (Fase 13, paso 5). Transforma contratos: la ingeniería está en el motor."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse

from api import mapping, schemas
from api.mapping import length_to_m
from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.beam.beam_depth_search import BeamDepthSearch
from engine.foundation.double_edge import BeamCrossing, BeamTie, FarFooting, FarFootingSearch
from engine.optimization.combined_generator import ColumnSpec
from engine.optimization.double_edge_generator import (
    DoubleEdgeSearch,
    DoubleEdgeSet,
    FarLineSpec,
    StripLine,
    generate_double_edge,
)
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.reports.double_edge_report import alternative_status_label, render_double_edge_report_html
from engine.reports.report_units import ReportUnits
from engine.results.status import CheckStatus
from engine.results.vocabulary import status_label

router = APIRouter()


def _specs(request, linea) -> list[ColumnSpec]:
    units = request.units
    return [
        ColumnSpec(
            label=c.label,
            column=Column(
                shape=c.shape,
                bx_m=length_to_m(c.bx_m, units.length),
                by_m=length_to_m(c.by_m, units.length),
                **mapping.supported_element_fields(c),
            ),
            distance_from_first_m=length_to_m(c.distance_from_first_m, units.length),
            transverse_offset_m=length_to_m(c.transverse_offset_m, units.length),
            loads=mapping.build_loads(c.combinations, units, c.load_cases, request.combination_definitions),
        )
        for c in linea.columns
    ]


def _zapata_lejana(request, z) -> FarFooting:
    units = request.units
    return FarFooting(
        label=z.label,
        column=Column(
            shape=z.shape, bx_m=length_to_m(z.bx_m, units.length), by_m=length_to_m(z.by_m, units.length),
            **mapping.supported_element_fields(z),
        ),
        loads=mapping.build_loads(z.combinations, units, z.load_cases, request.combination_definitions),
        B_m=None if z.B_m is None else length_to_m(z.B_m, units.length),
        L_m=None if z.L_m is None else length_to_m(z.L_m, units.length),
        h_m=None if z.h_m is None else length_to_m(z.h_m, units.length),
        hook_type_x=z.hook_type_x, hook_type_y=z.hook_type_y,
        top_hook_type_x=z.top_hook_type_x, top_hook_type_y=z.top_hook_type_y,
    )


def _linea(request, linea) -> StripLine:
    return StripLine(
        label=linea.label, strip=mapping.build_strip(linea.strip, request.units), specs=_specs(request, linea),
        edge=linea.edge, edge_clearance_m=length_to_m(linea.edge_clearance_m, request.units.length),
    )


def _barrer(request: schemas.DoubleEdgeDesignRequest) -> DoubleEdgeSet:
    units = request.units
    soil = mapping.build_soil(request.soil, units)
    concrete, steel = mapping.build_materials(request.materials, units)
    top_cover = TopCoverDeclaration(case=request.top_cover.case, explicit_mm=request.top_cover.explicit_mm)
    top_cover.resolve_mm()
    s = request.search
    return generate_double_edge(
        _linea(request, request.line_a), _linea(request, request.line_b),
        [
            BeamTie(
                label=v.label, column_a=v.column_a, column_b=v.column_b,
                far_footing=None if v.far_footing is None else _zapata_lejana(request, v.far_footing),
                far_line=v.far_line, far_column=v.far_column,
                via_line=v.via_line, via_columns=v.via_columns,
                via_distance_m=None if v.via_distance_m is None else length_to_m(v.via_distance_m, units.length),
                axis_distance_m=length_to_m(v.axis_distance_m, units.length),
                beam=mapping.build_beam_spec(v.beam, units),
                depth_search=None if v.depth_search is None else BeamDepthSearch(
                    cover_mm=TopCoverDeclaration(
                        case=v.depth_search.cover.case, explicit_mm=v.depth_search.cover.explicit_mm,
                    ).resolve_mm()[0],
                    stirrup_designation=v.depth_search.stirrup_designation,
                    step_m=length_to_m(v.depth_search.step_m, units.length),
                    max_factor=v.depth_search.max_factor,
                ),
                crossings=[
                    BeamCrossing(
                        label=c.label, s_m=length_to_m(c.s_m, units.length), t_m=length_to_m(c.t_m, units.length),
                        size_along_m=length_to_m(c.size_along_m, units.length),
                        size_across_m=length_to_m(c.size_across_m, units.length),
                    )
                    for c in v.crossings
                ],
            )
            for v in request.beams
        ],
        DoubleEdgeSearch(
            width_step_m=length_to_m(s.width_step_m, units.length),
            h_min_m=length_to_m(s.h_min_m, units.length),
            h_max_m=length_to_m(s.h_max_m, units.length),
            h_step_m=length_to_m(s.h_step_m, units.length),
            max_systems=s.max_systems,
            self_weight_dead_load_factor=s.self_weight_dead_load_factor,
            far_footing=FarFootingSearch(
                side_min_m=length_to_m(s.far_side_min_m, units.length),
                side_max_m=length_to_m(s.far_side_max_m, units.length),
                side_step_m=length_to_m(s.far_side_step_m, units.length),
                h_min_m=length_to_m(s.far_h_min_m, units.length),
                h_max_m=length_to_m(s.far_h_max_m, units.length),
                h_step_m=length_to_m(s.far_h_step_m, units.length),
            ),
        ),
        soil=soil, concrete=concrete, steel=steel, code=E060ConcreteCode(),
        contact_model=mapping.contact_model_for(request.soil), top_cover=top_cover,
        far_lines=[
            FarLineSpec(
                label=f.label, specs=_specs(request, f), longitudinal_direction=f.longitudinal_direction,
                start_clearance_m=length_to_m(f.start_clearance_m, units.length),
                hook_type_longitudinal=f.hook_type_longitudinal, hook_type_transverse=f.hook_type_transverse,
                **{k: length_to_m(getattr(f, k), units.length) for k in (
                    "width_min_m", "width_max_m", "width_step_m", "h_min_m", "h_max_m", "h_step_m")},
            )
            for f in request.far_lines
        ],
    )


def _no_conformes(trace) -> list[schemas.DoubleEdgeCheckOut]:
    return [
        schemas.DoubleEdgeCheckOut(
            scope=e.scope, id=e.id, description=e.description, status=e.status.value, open_tbd=e.open_tbd,
        )
        for e in trace.entries
        if e.status not in (CheckStatus.PASS, CheckStatus.INFO)
    ]


def _inicio_a_primera(layout) -> float:
    """El lindero de la combinada interior está en el extremo de menor coordenada (`build_layout`)."""
    return min(layout.longitudinal_position_m(c) for c in layout.columns)


def _alternativa(a) -> schemas.DoubleEdgeAlternativeOut:
    r = a.result
    return schemas.DoubleEdgeAlternativeOut(
        id=a.id, width_a_m=a.width_a_m, width_b_m=a.width_b_m, h_a_m=a.h_a_m, h_b_m=a.h_b_m,
        concrete_volume_m3=a.concrete_volume_m3, steel_mass_kg=a.steel_mass_kg,
        status=r.overall_status.value, status_label=alternative_status_label(r),
        beams=[
            schemas.DoubleEdgeBeamOut(
                label=et, clear_span_m=luz, Mu_negative_kNm=v.Mu_negative_kNm, Vu_kN=v.shear.Vu_kN,
                As_negative_m2=v.As_negative_m2, As_positive_m2=v.As_positive_m2,
                status=v.status.value, status_label=status_label(v.status, ()),
            )
            for et, v, luz in zip(r.beam_labels, r.beams, r.beam_clear_spans_m)
        ],
        far_footings=[
            schemas.DoubleEdgeFarFootingOut(
                label=nombre, B_m=z.B_m, L_m=z.L_m, h_m=z.h_m, status=z.overall_status.value,
                status_label=status_label(z.overall_status, ()),
                searched=nombre in r.far_footings_searched,
            )
            for nombre, z in r.far_footings.items()
        ],
        far_lines=[
            schemas.DoubleEdgeFarLineOut(
                label=nombre,
                length_m=res.B_m if res.longitudinal_direction == "X" else res.L_m,
                width_m=res.L_m if res.longitudinal_direction == "X" else res.B_m,
                h_m=res.h_m,
                start_to_first_column_m=_inicio_a_primera(r.far_line_sides[nombre].layout),
                status=res.overall_status.value, status_label=status_label(res.overall_status, ()),
            )
            for nombre, res in r.far_lines.items()
        ],
        not_conforming=_no_conformes(r.trace) + [
            c.model_copy(update={"scope": "corrida_a"}) for c in _no_conformes(r.line_a.trace)
        ] + [
            c.model_copy(update={"scope": "corrida_b"}) for c in _no_conformes(r.line_b.trace)
        ],
        discard_reasons=r.discard_reasons,
    )


@router.post("/api/design-double-edge", response_model=schemas.DoubleEdgeDesignResponse)
def design_double_edge(request: schemas.DoubleEdgeDesignRequest) -> schemas.DoubleEdgeDesignResponse:
    """Dos corridas en linderos opuestos unidas por vigas (D13-4 A, L1 a L5)."""
    try:
        s = _barrer(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"detail": str(exc)}) from exc
    return schemas.DoubleEdgeDesignResponse(
        evaluated_count=s.evaluated_count, discarded_count=s.discarded_count,
        unresolved_count=s.unresolved_count, truncated=s.truncated, search_note=s.search_note,
        discard_summary=s.discard_summary,
        alternatives=[_alternativa(a) for a in s.alternatives[: request.top_n]],
        accepted_count=len(s.alternatives),
    )


@router.post("/api/report-double-edge", response_class=HTMLResponse)
def report_double_edge(request: schemas.DoubleEdgeReportRequest) -> HTMLResponse:
    """Memoria de una alternativa. Un id inexistente es un 422 (CLAUDE.md §14)."""
    try:
        s = _barrer(request)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail={"detail": str(exc)}) from exc
    if not s.alternatives:
        raise HTTPException(status_code=422, detail={"detail": "No hay ninguna alternativa viable que reportar."})
    elegida = s.alternatives[0]
    if request.alternative_id:
        elegida = next((a for a in s.alternatives if a.id == request.alternative_id), None)
        if elegida is None:
            raise HTTPException(status_code=422, detail={"detail": (
                f"La alternativa {request.alternative_id!r} no está entre las {len(s.alternatives)} aceptadas "
                f"de esta búsqueda. Repita el diseño y elija una de las alternativas devueltas."
            )})
    specs_a, specs_b = _specs(request, request.line_a), _specs(request, request.line_b)
    return HTMLResponse(render_double_edge_report_html(
        elegida, f"{request.project_name} — alternativa {elegida.id}",
        units=ReportUnits.from_input(request.units),
        label_a=request.line_a.label, label_b=request.line_b.label,
        loads_a=[(f"Elemento {sp.label}", sp.loads) for sp in specs_a],
        loads_b=[(f"Elemento {sp.label}", sp.loads) for sp in specs_b],
    ))
