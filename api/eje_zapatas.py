"""Ruta del eje de zapatas conectadas (Fase 14, E1, E2 y E4). Transforma contratos: la ingeniería está en el motor."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from api import mapping, schemas
from api.mapping import length_to_m
from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.foundation.depth_solver import DepthSearchParameters
from engine.foundation.footing_axis import (
    FOOTING_AXIS_NOTE,
    TRANSVERSE_EDGE_NOTE,
    AxisFooting,
    AxisFootingGeometry,
    FootingAxisLayout,
    FootingAxisSearch,
    size_footing_axis,
    solve_footing_axis,
)
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.results.status import CheckStatus
from engine.results.vocabulary import status_label

router = APIRouter()


def _layout(request: schemas.FootingAxisDesignRequest) -> FootingAxisLayout:
    u = request.units
    return FootingAxisLayout(
        label=request.label, axis=request.axis, beam=mapping.build_beam_spec(request.beam, u),
        footings=[
            AxisFooting(
                label=f.label,
                column=Column(shape=f.shape, bx_m=length_to_m(f.bx_m, u.length), by_m=length_to_m(f.by_m, u.length),
                              **mapping.supported_element_fields(f)),
                loads=mapping.build_loads(f.combinations, u, f.load_cases, request.combination_definitions),
                along_m=length_to_m(f.along_m, u.length), across_m=length_to_m(f.across_m, u.length),
                edge=f.edge, transverse_edge=f.transverse_edge,
                edge_clearance_m=length_to_m(f.edge_clearance_m, u.length),
                transverse_clearance_m=length_to_m(f.transverse_clearance_m, u.length),
                hook_type_x=f.hook_type_x, hook_type_y=f.hook_type_y,
                top_hook_type_x=f.top_hook_type_x, top_hook_type_y=f.top_hook_type_y,
            )
            for f in request.footings
        ],
    )


def _solver_kwargs(request: schemas.FootingAxisDesignRequest) -> dict:
    u = request.units
    soil = mapping.build_soil(request.soil, u)
    concrete, steel = mapping.build_materials(request.materials, u)
    s = request.search
    top_cover = None
    if request.top_cover is not None:
        top_cover = TopCoverDeclaration(case=request.top_cover.case, explicit_mm=request.top_cover.explicit_mm)
        top_cover.resolve_mm()
    return dict(
        soil=soil, concrete=concrete, steel=steel, code=E060ConcreteCode(),
        contact_model=mapping.contact_model_for(request.soil),
        depth_params=DepthSearchParameters(
            h_min_m=length_to_m(s.h_min_m, u.length), h_max_m=length_to_m(s.h_max_m, u.length),
            h_step_m=length_to_m(s.h_step_m, u.length), cover_override_mm=s.cover_override_mm,
            self_weight_dead_load_factor=s.self_weight_dead_load_factor, top_cover=top_cover,
        ),
    )


def _salida(request, r, *, buscado: bool, iteraciones: int, nota: str | None, motivo: str | None):
    # La respuesta va en SI (m, kN, kN·m), como la del doble lindero: la interfaz la presenta con `to_si`.
    m = float
    if r is None:
        return schemas.FootingAxisDesignResponse(
            label=request.label, axis=request.axis, status=None, status_label="SIN SOLUCIÓN", footings=[], beams=[],
            concrete_volume_m3=None, checks=[], discard_reasons=[motivo or ""], searched=buscado,
            search_iterations=iteraciones, search_note=nota, stopped_because=motivo,
            hypotheses=[FOOTING_AXIS_NOTE, TRANSVERSE_EDGE_NOTE],
        )
    abiertos = tuple(sorted({e.open_tbd for e in r.trace.entries if e.open_tbd}))
    zapatas = []
    for f in r.layout.footings:
        g, c, p = r.geometry[f.label], r.footings[f.label], r.placements[f.label]
        cx, cy = r.centers[f.label]
        abiertos_z = tuple(sorted({e.open_tbd for e in c.trace.entries if e.open_tbd}))
        zapatas.append(schemas.FootingAxisFootingOut(
            label=f.label, B_m=m(g.B_m), L_m=m(g.L_m), h_m=m(g.h_m), center_x_m=m(cx), center_y_m=m(cy),
            column_offset_x_m=m(p.offset_x_m), column_offset_y_m=m(p.offset_y_m),
            rebar_x_label=f"{c.rebar_x.bar_designation} @ {c.rebar_x.spacing_m:.2f} m" if c.rebar_x else None,
            rebar_y_label=f"{c.rebar_y.bar_designation} @ {c.rebar_y.spacing_m:.2f} m" if c.rebar_y else None,
            status=c.overall_status.value, status_label=status_label(c.overall_status, abiertos_z),
            discard_reasons=list(c.discard_reasons),
        ))
    vigas = [
        schemas.FootingAxisBeamOut(
            label=v.label, clear_span_m=m(v.clear_span_m), free_span_m=m(v.end_m - v.start_m),
            Mu_negative_kNm=v.Mu_negative_kNm, Mu_positive_kNm=v.Mu_positive_kNm, Vu_kN=v.Vu_kN,
            As_negative_m2=v.design.As_negative_m2, As_positive_m2=v.design.As_positive_m2,
            status=v.design.status.value, status_label=status_label(v.design.status),
        )
        for v in r.spans
    ]
    return schemas.FootingAxisDesignResponse(
        label=request.label, axis=request.axis, status=r.overall_status.value,
        status_label=status_label(r.overall_status, abiertos), footings=zapatas, beams=vigas,
        concrete_volume_m3=r.concrete_volume_m3,
        checks=[schemas.DoubleEdgeCheckOut(scope=e.scope, id=e.id, description=e.description, status=e.status.value,
                                           open_tbd=e.open_tbd) for e in r.trace.entries],
        discard_reasons=list(r.discard_reasons), searched=buscado, search_iterations=iteraciones,
        search_note=nota, stopped_because=motivo or None,
        hypotheses=[FOOTING_AXIS_NOTE, TRANSVERSE_EDGE_NOTE],
    )


@router.post("/api/design-footing-axis", response_model=schemas.FootingAxisDesignResponse)
def design_footing_axis(request: schemas.FootingAxisDesignRequest) -> schemas.FootingAxisDesignResponse:
    """Eje de zapatas conectadas: con dimensiones declaradas, las verifica; sin ellas, las busca."""
    try:
        layout = _layout(request)
        kwargs = _solver_kwargs(request)
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    u = request.units.length
    if request.footings[0].B_m is not None:
        geo = {f.label: AxisFootingGeometry(B_m=length_to_m(f.B_m, u), L_m=length_to_m(f.L_m, u),
                                            h_m=length_to_m(f.h_m, u)) for f in request.footings}
        try:
            r = solve_footing_axis(layout, geo, **kwargs)
        except ValueError as exc:
            return _salida(request, None, buscado=False, iteraciones=1, nota=None, motivo=str(exc))
        return _salida(request, r, buscado=False, iteraciones=1, nota=None, motivo=None)
    s = request.search
    busqueda = FootingAxisSearch(
        side_min_m=length_to_m(s.side_min_m, u), side_max_m=length_to_m(s.side_max_m, u),
        side_step_m=length_to_m(s.side_step_m, u), h_min_m=length_to_m(s.h_min_m, u),
        h_max_m=length_to_m(s.h_max_m, u), h_step_m=length_to_m(s.h_step_m, u), max_iterations=s.max_iterations,
    )
    res = size_footing_axis(layout, busqueda, **kwargs)
    if res.result is not None and res.result.overall_status is CheckStatus.FAIL and not res.stopped_because:
        res = res  # no ocurre: la búsqueda solo termina sin motivo cuando nada falla
    return _salida(request, res.result, buscado=True, iteraciones=res.iterations, nota=res.note,
                   motivo=res.stopped_because or None)
