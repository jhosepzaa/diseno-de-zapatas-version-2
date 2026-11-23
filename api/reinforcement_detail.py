"""Propuestas aditivas: reconstrucción en servidor, selección exacta y geometría SI."""
from typing import Literal
from types import SimpleNamespace
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import Field
from api.column_transfer_association import DesignSource, AssociatedTransferRequest, evaluate_association
from engine.results.mechanism import EngineeringModel
from engine.foundation.column_transfer_adapter import content_key
from engine.visualization.steel_detail import (SteelScene, choice, beam_scene, transfer_scene, isolated_proposal, connected_proposal, combined_proposal)
from engine.domain.column_transfer import ColumnTransferRequest
from engine.foundation.column_transfer import check_column_transfer
from engine.reinforcement.beam_layout import BeamLayoutRequest, check_beam_layout

router=APIRouter(prefix='/api',tags=['Detalle de acero'])
class ProposalRequest(EngineeringModel):
    source: DesignSource
    alternative_id: str = Field(min_length=1,max_length=120)
    calculation_key: str | None = None
    choices: dict[str,str] = Field(default_factory=dict)
    strip_centers_m: dict[str,float] = Field(default_factory=dict)
    combined_bottom_order: Literal['LONGITUDINAL_ABAJO','TRANSVERSAL_ABAJO'] | None = None


def _combined(req,row):
    from api import mapping
    from engine.codes.peru.e060_concrete import E060ConcreteCode
    from engine.optimization.combined_generator import ColumnSpec,build_layout
    from engine.foundation.combined_solver import solve_combined_footing
    from engine.reinforcement.face_reinforcement import TopCoverDeclaration
    from engine.units.unit_registry import length_to_m
    specs=[ColumnSpec(label=c.label,column=mapping.build_column(c,req.units),
        loads=mapping.build_loads(c.combinations,req.units,c.load_cases,req.combination_definitions),
        distance_from_first_m=length_to_m(c.distance_from_first_m,req.units.length),
        transverse_offset_m=length_to_m(c.transverse_offset_m,req.units.length)) for c in req.columns]
    if row.first_column_edge_distance_m is None:raise ValueError('Alternativa sin posición resuelta.')
    if len({s.label for s in specs})!=len(specs):raise ValueError('Etiquetas duplicadas: franjas ambiguas.')
    layout=build_layout(specs,row.length_m,row.width_m,row.first_column_edge_distance_m,req.search.longitudinal_direction,row.transverse_shift_m)
    concrete,steel=mapping.build_materials(req.materials,req.units)
    result=solve_combined_footing(layout,row.h_m,soil=mapping.build_soil(req.soil,req.units),concrete=concrete,steel=steel,
        code=E060ConcreteCode(),contact_model=mapping.contact_model_for(req.soil),
        top_cover=TopCoverDeclaration(case=req.top_cover.case,explicit_mm=req.top_cover.explicit_mm),
        self_weight_dead_load_factor=req.search.self_weight_dead_load_factor,
        bottom_hooks=(req.search.hook_type_longitudinal,req.search.hook_type_transverse),
        declared=mapping.declared_faces(req.search,req.units),tee=mapping.tee_of(row,req.search),
        winkler=mapping.winkler_of(req.search,req.units))
    return layout,result


def proposal(request):
    from api import server
    source=request.source;req=source.design;key=content_key('calculation',source)
    if request.calculation_key is not None and request.calculation_key!=key:raise ValueError('El contexto calculado cambió; vuelva a generar la propuesta.')
    scene=SteelScene(source_key=key,alternative_id=request.alternative_id,source_status='NO VERIFICADO')
    if source.foundation_type=='aislada':
        response=server.design(req)
        row=next((a for a in response.top if a.id==request.alternative_id),None)
        if row is None:raise ValueError('Alternativa inexistente o fuera del Top-N detallado; no se sustituye por otra.')
        if row.scene is None:raise ValueError('Alternativa sin geometría de acero de origen.')
        from engine.visualization.scene_dto import FootingSceneDTO
        extra={}
        for axis in ('X','Y'):
            extra[axis]=[choice(SimpleNamespace(bar_designation=o.bar_designation,diameter_mm=o.diameter_mm,
                n_bars=o.n_bars,spacing_m=o.spacing_cm/100,status='NO VERIFICADO',development_ok=o.development_ok))
                for o in getattr(row,'rebar_options_'+axis.lower())]
        scene=isolated_proposal(FootingSceneDTO.model_validate(row.scene.model_dump()),key,row.id,row.status,extra,request.choices)
    elif source.foundation_type=='conectada':
        layout=server._build_connected_layout(req);conjunto=server._run_connected_search(req)
        alt=next((a for a in conjunto.accepted if a.id==request.alternative_id),None)
        if alt is None:raise ValueError('Alternativa inexistente o rechazada; no se sustituye por otra.')
        scene=connected_proposal(layout,alt,key,request.choices)
    else:
        response=server.design_combined(req)
        row=next((a for a in response.comparison if a.id==request.alternative_id),None)
        if row is None:raise ValueError('Alternativa inexistente o rechazada; no se sustituye por otra.')
        layout,r=_combined(req,row)
        scene=combined_proposal(layout,r,key,row.id,request.choices,request.combined_bottom_order,request.strip_centers_m)
    unknown=(set(request.choices)-{g.id for g in scene.groups}) | (set(request.strip_centers_m)-{g.id for g in scene.groups if g.id.startswith('strip:')})
    if unknown:raise ValueError('Grupo de acero inexistente: '+', '.join(sorted(unknown)))
    return scene

@router.post('/reinforcement/proposal',response_model=SteelScene)
def steel_proposal(request: ProposalRequest):
    try:return proposal(request)
    except ValueError as exc:raise HTTPException(422,detail=str(exc)) from exc

@router.post('/column-transfer/scene',response_model=SteelScene)
def local_scene(request: ColumnTransferRequest):return transfer_scene(check_column_transfer(request))

@router.post('/beam-layout/scene',response_model=SteelScene)
def commercial_scene(request: BeamLayoutRequest):return beam_scene(check_beam_layout(request))

@router.post('/column-transfer/associated/scene',response_model=SteelScene)
def associated_scene(request: AssociatedTransferRequest):
    result=evaluate_association(request)
    if result.verification is None:
        return SteelScene(source_key=content_key('associated-detail',request),alternative_id=request.transfer.interface_id,
                          source_status=result.overall_status.value,notes=['Asociación no demostrada: no se dibuja un detalle local como perteneciente a esta alternativa.'])
    s=transfer_scene(result.verification);s.source_key=content_key('associated-detail',request)
    s.notes.append('Asociación y verificación: '+result.overall_status.value+'. El detalle local no certifica la cimentación.')
    return s


from engine.reports.steel_detail_report import render_scene

@router.post('/reinforcement/report',response_class=HTMLResponse)
def proposal_report(request: ProposalRequest):return HTMLResponse(render_scene(steel_proposal(request)))

@router.post('/column-transfer/detail-report',response_class=HTMLResponse)
def transfer_detail_report(request: ColumnTransferRequest):return HTMLResponse(render_scene(local_scene(request)))

@router.post('/beam-layout/detail-report',response_class=HTMLResponse)
def beam_detail_report(request: BeamLayoutRequest):return HTMLResponse(render_scene(commercial_scene(request)))

@router.post('/column-transfer/associated/detail-report',response_class=HTMLResponse)
def associated_detail_report(request: AssociatedTransferRequest):return HTMLResponse(render_scene(associated_scene(request)))
