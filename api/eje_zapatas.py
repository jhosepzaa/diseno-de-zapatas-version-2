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


def _acero_de_las_zapatas(request, r) -> float:
    """Masa de las parrillas inferiores, con la misma métrica de la aislada (`compute_metrics`)."""
    from engine.optimization.metrics import compute_metrics

    cover_mm = (request.search.cover_override_mm if request.search.cover_override_mm is not None
                else E060ConcreteCode().cover_footing_mm()[0])
    df = mapping.build_soil(request.soil, request.units).Df_m
    return sum(compute_metrics(c, df, cover_mm / 1000.0).steel_mass_kg for c in r.footings.values())


def _superior(c, eje: str) -> str | None:
    """El acero superior que el motor ya diseñó en esa dirección (P12-6 A), o None si no lleva."""
    t = getattr(c, "top_reinforcement", None)
    r = getattr(t, eje, None) if t is not None else None
    if r is None or r.rebar is None:
        return None
    return f"{r.rebar.bar_designation} @ {r.rebar.spacing_m:.2f} m"


def _detalle_viga(d) -> dict:
    if d is None:
        return {}
    return dict(top_bars_label=d.top.label if d.top else None, bottom_bars_label=d.bottom.label if d.bottom else None,
                stirrups_label=d.stirrups_label if d.zones else None, Vu_design_kN=d.Vu_design_kN,
                phi_Mn_negative_kNm=d.phi_Mn_negative_kNm or None, phi_Mn_positive_kNm=d.phi_Mn_positive_kNm or None,
                anchorage=dict(d.anchorage), detail_status=d.status.value)


def _salida_grupo(request, r, *, buscado: bool, iteraciones: int, nota: str | None, motivo: str | None):
    from engine.foundation.footing_group import FREE_DIRECTION_NOTE, GRID_NOTE

    hip = [GRID_NOTE, FREE_DIRECTION_NOTE]
    if r is None:
        return schemas.FootingGroupDesignResponse(
            label=request.label, status=None, status_label="SIN SOLUCIÓN", footings=[], beams=[],
            concrete_volume_m3=None, checks=[], discard_reasons=[motivo or ""], searched=buscado,
            search_iterations=iteraciones, search_note=nota, stopped_because=motivo, hypotheses=hip,
        )
    abiertos = tuple(sorted({e.open_tbd for e in r.trace.entries if e.open_tbd}))
    zapatas = []
    for f in r.layout.footings:
        g, c, p, h = r.geometry[f.label], r.footings[f.label], r.placements[f.label], r.footprints[f.label]
        abiertos_z = tuple(sorted({e.open_tbd for e in c.trace.entries if e.open_tbd}))
        zapatas.append(schemas.FootingAxisFootingOut(
            label=f.label, B_m=g.B_m, L_m=g.L_m, h_m=g.h_m, center_x_m=h.xc_m, center_y_m=h.yc_m,
            column_offset_x_m=p.offset_x_m, column_offset_y_m=p.offset_y_m,
            rebar_x_label=f"{c.rebar_x.bar_designation} @ {c.rebar_x.spacing_m:.2f} m" if c.rebar_x else None,
            rebar_y_label=f"{c.rebar_y.bar_designation} @ {c.rebar_y.spacing_m:.2f} m" if c.rebar_y else None,
            top_rebar_x_label=_superior(c, "x"), top_rebar_y_label=_superior(c, "y"),
            status=c.overall_status.value, status_label=status_label(c.overall_status, abiertos_z),
            discard_reasons=list(c.discard_reasons),
        ))
    import math

    from engine.foundation.footing_group import _puntos

    por = {v.label: v for v in r.layout.beams}
    vigas = []
    for v in r.beams:
        xa, ya, xb, yb = _puntos(r.layout, por[v.label])
        ux, uy = ((1.0 if xb > xa else -1.0), 0.0) if v.axis == "X" else (0.0, (1.0 if yb > ya else -1.0))
        vigas.append(schemas.FootingGroupBeamOut(
            label=v.label, axis=v.axis, a=por[v.label].a, b=por[v.label].b, clear_span_m=v.clear_span_m,
            free_span_m=v.end_m - v.start_m, Mu_negative_kNm=v.Mu_negative_kNm, Mu_positive_kNm=v.Mu_positive_kNm,
            Vu_kN=v.Vu_kN,
            As_negative_m2=0.0 if math.isnan(v.design.As_negative_m2) else v.design.As_negative_m2,
            As_positive_m2=0.0 if math.isnan(v.design.As_positive_m2) else v.design.As_positive_m2,
            status=v.status.value, status_label=status_label(v.status),
            b_m=por[v.label].spec.b_m, h_m=por[v.label].spec.h_m, rigid=por[v.label].rigid,
            start_x_m=xa + ux * v.start_m, start_y_m=ya + uy * v.start_m,
            end_x_m=xa + ux * v.end_m, end_y_m=ya + uy * v.end_m,
            **_detalle_viga(v.detail),
        ))
    from engine.reinforcement.steel_schedule import group_schedule

    recubrimiento = (request.search.cover_override_mm if request.search.cover_override_mm is not None
                     else E060ConcreteCode().cover_footing_mm()[0]) / 1000.0
    planilla = group_schedule(r, recubrimiento)
    from engine.visualization.group_steel_paths import group_steel_paths

    trayectorias = [dict(t.model_dump(mode="json"), points=[[round(c, 4) for c in q] for q in t.points],
                         length_m=round(t.length_m, 3)) for t in group_steel_paths(r, recubrimiento)]
    return schemas.FootingGroupDesignResponse(
        label=request.label, status=r.overall_status.value, status_label=status_label(r.overall_status, abiertos),
        open_tbds=list(abiertos), trace=[mapping.trace_entry_to_dto(e) for e in r.trace.entries],
        steel_mass_kg=_acero_de_las_zapatas(request, r),
        steel_schedule=[schemas.SteelScheduleRowOut(
            element=f.element, piece=f.piece, designation=f.designation, count=f.count, length_m=f.length_m,
            total_length_m=f.total_length_m, kg_per_m=f.kg_per_m, mass_kg=f.mass_kg, note=f.note) for f in planilla.rows],
        steel_schedule_total_kg=planilla.total_kg, steel_schedule_notes=list(planilla.notes), steel_paths=trayectorias,
        footings=zapatas, beams=vigas, concrete_volume_m3=r.concrete_volume_m3,
        checks=[schemas.DoubleEdgeCheckOut(scope=e.scope, id=e.id, description=e.description, status=e.status.value,
                                           open_tbd=e.open_tbd) for e in r.trace.entries],
        discard_reasons=list(r.discard_reasons), searched=buscado, search_iterations=iteraciones, search_note=nota,
        stopped_because=motivo or None, hypotheses=hip,
    )


@router.post("/api/design-footing-group", response_model=schemas.FootingGroupDesignResponse)
def design_footing_group(request: schemas.FootingGroupDesignRequest) -> schemas.FootingGroupDesignResponse:
    """Grupo de zapatas con vigas en X y en Y (E7): con dimensiones declaradas, las verifica; sin ellas, las busca."""
    from engine.foundation.footing_group import (
        FootingGroupLayout, FootingGroupSearch, GroupBeam, GroupExtraLoad, GroupFooting, GroupFootingGeometry,
        GroupInnerElement,
        size_footing_group, solve_footing_group,
    )

    u = request.units
    m = lambda v: length_to_m(v, u.length)  # noqa: E731
    try:
        comun = mapping.build_beam_spec(request.beam, u)
        layout = FootingGroupLayout(
            label=request.label,
            footings=[
                GroupFooting(
                    label=f.label,
                    column=Column(shape=f.shape, bx_m=m(f.bx_m), by_m=m(f.by_m), **mapping.supported_element_fields(f)),
                    loads=mapping.build_loads(f.combinations, u, f.load_cases, request.combination_definitions),
                    x_m=m(f.x_m), y_m=m(f.y_m), edge_x=f.edge_x, edge_y=f.edge_y,
                    clearance_x_m=m(f.clearance_x_m), clearance_y_m=m(f.clearance_y_m),
                    hook_type_x=f.hook_type_x, hook_type_y=f.hook_type_y,
                    top_hook_type_x=f.top_hook_type_x, top_hook_type_y=f.top_hook_type_y,
                    beam_takes_flexure=f.beam_takes_flexure,
                    inner_elements=[GroupInnerElement(label=e.label, x_m=m(e.x_m), y_m=m(e.y_m), bx_m=m(e.bx_m),
                                                      by_m=m(e.by_m), element_type=e.element_type)
                                    for e in f.inner_elements],
                )
                for f in request.footings
            ],
            beams=[GroupBeam(label=v.label, a=v.a, b=v.b,
                             spec=comun if v.beam is None else mapping.build_beam_spec(v.beam, u),
                             rigid=v.rigid,
                             joint_a=None if v.a_x_m is None else (m(v.a_x_m), m(v.a_y_m)),
                             joint_b=None if v.b_x_m is None else (m(v.b_x_m), m(v.b_y_m)))
                   for v in request.beams],
            site_limits=(None if None in (request.lot_x_min_m, request.lot_x_max_m, request.lot_y_min_m, request.lot_y_max_m)
                         else (m(request.lot_x_min_m), m(request.lot_x_max_m), m(request.lot_y_min_m), m(request.lot_y_max_m))),
            uplift_rejection=request.uplift_rejection,
            lateral_systems={eje: s for eje, s in (("X", request.lateral_system_x), ("Y", request.lateral_system_y)) if s},
            extra_loads=[GroupExtraLoad(
                label=e.label, x_m=m(e.x_m), y_m=m(e.y_m), footing=e.footing, beam=e.beam, kind=e.kind,
                loads=mapping.build_loads(e.combinations, u, e.load_cases, request.combination_definitions))
                for e in request.extra_loads],
        )
        kwargs = _solver_kwargs(request)
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    if request.footings[0].B_m is not None:
        geo = {f.label: GroupFootingGeometry(B_m=m(f.B_m), L_m=m(f.L_m), h_m=m(f.h_m)) for f in request.footings}
        try:
            r = solve_footing_group(layout, geo, **kwargs)
        except ValueError as exc:
            return _salida_grupo(request, None, buscado=False, iteraciones=1, nota=None, motivo=str(exc))
        return _salida_grupo(request, r, buscado=False, iteraciones=1, nota=None, motivo=None)
    s = request.search
    res = size_footing_group(layout, FootingGroupSearch(
        side_min_m=m(s.side_min_m), side_max_m=m(s.side_max_m), side_step_m=m(s.side_step_m), h_min_m=m(s.h_min_m),
        h_max_m=m(s.h_max_m), h_step_m=m(s.h_step_m), max_iterations=s.max_iterations,
        grow_beams=s.grow_beams, beam_h_step_m=m(s.beam_h_step_m), beam_h_max_m=m(s.beam_h_max_m),
        beam_b_step_m=m(s.beam_b_step_m), beam_b_max_m=m(s.beam_b_max_m), beam_h_min_m=m(s.beam_h_min_m),
        prune=s.prune, prune_max_solves=s.prune_max_solves), **kwargs)
    return _salida_grupo(request, res.result, buscado=True, iteraciones=res.iterations, nota=res.note,
                         motivo=res.stopped_because or None)


@router.post("/api/design-plain-strip", response_model=schemas.PlainStripDesignResponse)
def design_plain_strip(request: schemas.PlainStripDesignRequest) -> schemas.PlainStripDesignResponse:
    """Cimiento corrido de concreto simple o ciclópeo: con B y h declarados, lo verifica; sin ellos, los busca."""
    from engine.foundation.plain_strip import (
        E5_NOTE, SEARCH_NOTE, PlainConcrete, PlainStripLayout, PlainStripSearch, WallNode, size_plain_strip,
        solve_plain_strip,
    )
    from engine.units.unit_registry import to_si

    u = request.units
    m = lambda v: length_to_m(v, u.length)  # noqa: E731
    try:
        layout = PlainStripLayout(
            label=request.label, axis=request.axis, start_m=m(request.start_m), end_m=m(request.end_m),
            across_m=m(request.across_m), wall_thickness_m=m(request.wall_thickness_m), wall_type=request.wall_type,
            rigid_body_declared=request.rigid_body_declaration == "CUERPO_RIGIDO",
            nodes=[WallNode(label=n.label, along_m=m(n.along_m),
                            loads=mapping.build_loads(n.combinations, u, n.load_cases, request.combination_definitions))
                   for n in request.nodes],
        )
        pc = request.plain_concrete
        concreto = PlainConcrete(
            kind=pc.kind, fc_design_MPa=to_si(pc.fc_design_MPa, "strength", u.strength),
            fc_matrix_MPa=None if pc.fc_matrix_MPa is None else to_si(pc.fc_matrix_MPa, "strength", u.strength),
            unit_weight_kNm3=to_si(pc.unit_weight_kNm3, "unit_weight", u.unit_weight),
        )
        kwargs = dict(soil=mapping.build_soil(request.soil, u), concrete=concreto,
                      contact_model=mapping.contact_model_for(request.soil))
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    buscado, evaluadas, nota, motivo = request.B_m is None, 1, None, None
    if not buscado:
        try:
            r = solve_plain_strip(layout, m(request.B_m), m(request.h_m), **kwargs)
        except ValueError as exc:
            r, motivo = None, str(exc)
    else:
        s = request.search
        r, evaluadas, ultimo = size_plain_strip(layout, PlainStripSearch(
            B_min_m=m(s.B_min_m), B_max_m=m(s.B_max_m), B_step_m=m(s.B_step_m),
            h_min_m=m(s.h_min_m), h_max_m=m(s.h_max_m), h_step_m=m(s.h_step_m)), **kwargs)
        nota = SEARCH_NOTE
        if r is None:
            motivo = f"Ningún ancho y espesor de los rangos cumple. Último rechazo: {ultimo}"
    if r is None:
        return schemas.PlainStripDesignResponse(
            label=request.label, status=None, status_label="SIN SOLUCIÓN", B_m=None, h_m=None,
            length_m=layout.length_m, concrete_volume_m3=None, Mu_kNm_per_m=None, phiMn_kNm_per_m=None,
            Vu_kN_per_m=None, phiVn_kN_per_m=None, checks=[], discard_reasons=[motivo or ""], searched=buscado,
            evaluated_count=evaluadas, search_note=nota, stopped_because=motivo, hypotheses=[E5_NOTE],
        )
    abiertos = tuple(sorted({e.open_tbd for e in r.trace.entries if e.open_tbd}))
    return schemas.PlainStripDesignResponse(
        label=request.label, status=r.overall_status.value, status_label=status_label(r.overall_status, abiertos),
        B_m=r.B_m, h_m=r.h_m, length_m=layout.length_m, concrete_volume_m3=r.concrete_volume_m3,
        Mu_kNm_per_m=r.Mu_kNm_per_m, phiMn_kNm_per_m=r.phiMn_kNm_per_m, Vu_kN_per_m=r.Vu_kN_per_m,
        phiVn_kN_per_m=r.phiVn_kN_per_m,
        checks=[schemas.DoubleEdgeCheckOut(scope=e.scope, id=e.id, description=e.description, status=e.status.value,
                                           open_tbd=e.open_tbd) for e in r.trace.entries],
        discard_reasons=list(r.discard_reasons), searched=buscado, evaluated_count=evaluadas, search_note=nota,
        stopped_because=None, hypotheses=[E5_NOTE],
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
