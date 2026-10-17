"""Propuestas aditivas: reconstrucción en servidor, selección exacta y geometría SI."""
from typing import Literal
from types import SimpleNamespace
from html import escape
from fastapi import APIRouter, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import Field
from api.column_transfer_association import DesignSource, AssociatedTransferRequest, evaluate_association
from engine.results.mechanism import EngineeringModel
from engine.foundation.column_transfer_adapter import content_key
from engine.visualization.steel_detail import (SteelScene, SteelSolid, SteelGroup, choice, spread_group,
    footing_groups, translate_paths, beam_scene, transfer_scene)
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
        top_cover=TopCoverDeclaration(case=req.top_cover.case,explicit_mm=req.top_cover.explicit_mm))
    return layout,result


def proposal(request):
    from api import server
    from engine.visualization.connected_scene import build_connected_scene
    from engine.visualization.scene_dto import BoxDTO,Vec3
    source=request.source;req=source.design;key=content_key('calculation',source)
    if request.calculation_key is not None and request.calculation_key!=key:raise ValueError('El contexto calculado cambió; vuelva a generar la propuesta.')
    scene=SteelScene(source_key=key,alternative_id=request.alternative_id,source_status='NO VERIFICADO')
    if source.foundation_type=='aislada':
        response=server.design(req)
        row=next((a for a in response.top if a.id==request.alternative_id),None)
        if row is None:raise ValueError('Alternativa inexistente o fuera del Top-N detallado; no se sustituye por otra.')
        s=row.scene
        if s is None:raise ValueError('Alternativa sin geometría de acero de origen.')
        scene.source_status=row.status
        scene.notes.append(s.scope_note)
        scene.solids=[SteelSolid(id='footing',label='Zapata aislada',box=s.footing.model_dump()),SteelSolid(id='column',label='Columna',box=s.column.model_dump())]
        chosen={}
        for layer in s.layers:
            axis=layer.direction;id='Z1:'+axis
            primary=SimpleNamespace(bar_designation=layer.bar_designation,diameter_mm=layer.diameter_mm,n_bars=layer.n_bars,spacing_m=layer.spacing_cm/100,status=row.status)
            options=[primary]+[SimpleNamespace(bar_designation=o.bar_designation,diameter_mm=o.diameter_mm,n_bars=o.n_bars,spacing_m=o.spacing_cm/100,status='NO VERIFICADO',development_ok=o.development_ok) for o in getattr(row,'rebar_options_'+axis.lower())]
            choices=list({c.key:c for c in [choice(o) for o in options]}.values())
            selected=next((c for c in choices if c.key==request.choices.get(id)),choices[0]);chosen[axis]=(layer,choices,selected)
        for axis,(layer,choices,selected) in chosen.items():
            other=chosen['Y' if axis=='X' else 'X'][2]
            z=s.cover_m+selected.diameter_m/2+(other.diameter_m if layer.layer=='superior' else 0)
            spread_group(scene,id='Z1:'+axis,label='Zapata aislada · '+axis,choices=choices,selection=request.choices.get('Z1:'+axis),axis=axis,
                span=s.B_m if axis=='X' else s.L_m,width=s.L_m if axis=='X' else s.B_m,cover=s.cover_m,z=z,h=s.h_m,source_d=layer.d_m)
            if any(b.direction==axis and b.has_hook for b in s.bars):
                scene.groups[-1].notes.append('Hay gancho declarado en origen, sin geometría del extremo: esta propuesta representa solo el tramo recto.')
                for path in scene.paths:
                    if path.group=='Z1:'+axis:path.termination='TRAMO RECTO; GANCHO DECLARADO SIN GEOMETRIA'
    elif source.foundation_type=='conectada':
        layout=server._build_connected_layout(req);conjunto=server._run_connected_search(req)
        alt=next((a for a in conjunto.accepted if a.id==request.alternative_id),None)
        if alt is None:raise ValueError('Alternativa inexistente o rechazada; no se sustituye por otra.')
        s=build_connected_scene(layout,alt);scene.source_status=alt.overall_status.value
        scene.notes.append('Cajas de referencia de la conectada: la posición vertical de viga conserva la convención del esquema de origen; no es un detalle de su armado.')
        scene.notes.append('Sistema local de la conectada: X recorre la viga desde el lindero. Los nombres X/Y de los grupos conservan la dirección del proyecto; las coordenadas se transforman según el eje declarado.')
        scene.solids=[SteelSolid(id=id,label=id,box=getattr(s,id)) for id in ['exterior_footing','interior_footing','beam','exterior_column','interior_column']]
        for role in ('exterior','interior'):
            start=len(scene.paths);candidate=getattr(alt.result,role);box=getattr(s,role+'_footing')
            footing_groups(scene,candidate,role,request.choices)
            translate_paths(scene,start,box.center.x,rotate=layout.longitudinal_axis=='Y')
        scene.groups.append(SteelGroup(id='beam',label='Viga de conexión: detalle pendiente',source_status=alt.result.beam.status.value,
            notes=[f'Áreas históricas de la viga: superior {alt.result.beam.As_negative_m2*1e4:.5g} cm²; inferior {alt.result.beam.As_positive_m2*1e4:.5g} cm².', 'El cálculo histórico entrega áreas, no número/disposición completos. Declare y verifique las barras en C4; no se infiere una jaula.']))
    else:
        response=server.design_combined(req)
        row=next((a for a in response.comparison if a.id==request.alternative_id),None)
        if row is None:raise ValueError('Alternativa inexistente o rechazada; no se sustituye por otra.')
        layout,r=_combined(req,row)
        # Solo geometría nativa; no se vuelve a ordenar ni a modificar aceptación.
        scene.source_status=r.overall_status.value
        scene.solids=[SteelSolid(id='footing',label='Zapata combinada',box=BoxDTO(center=Vec3(x=0,y=0,z=r.h_m/2),size=Vec3(x=r.B_m,y=r.L_m,z=r.h_m)))]
        for col in layout.columns:
            scene.solids.append(SteelSolid(id='column:'+col.label,label=col.label,box=BoxDTO(center=Vec3(x=col.offset_x_m,y=col.offset_y_m,z=r.h_m+.3),size=Vec3(x=col.placement.column.bx_m,y=col.placement.column.by_m,z=.6))))
        axis=r.longitudinal_direction;span=layout.longitudinal_length_m;width=layout.transverse_width_m
        maxdt=max((f.rebar.diameter_mm/1000 for f in r.transverse_strips if f.rebar),default=0)
        for face in (r.bottom_face,r.top_face):
            if face is None:continue
            rb=face.rebar;db=rb.diameter_mm/1000 if rb else 0
            z=None
            if face.face=='superior':z=r.h_m-face.cover_m-db/2
            elif request.combined_bottom_order:z=face.cover_m+db/2+(maxdt if request.combined_bottom_order=='TRANSVERSAL_ABAJO' else 0)
            spread_group(scene,id='long:'+face.face,label='Longitudinal · cara '+face.face,choices=[choice(rb)] if rb else [],selection=request.choices.get('long:'+face.face),axis=axis,
                span=span,width=width,cover=face.cover_m,z=z,h=r.h_m,source_d=rb.d_real_m if rb else face.d_m,face=face.face)
        by_label={c.label:c for c in layout.columns}
        dbl=r.bottom_face.rebar.diameter_mm/1000 if r.bottom_face.rebar else 0
        for f in r.transverse_strips:
            col=by_label[f.column_label];rb=f.rebar;db=rb.diameter_mm/1000 if rb else 0;cover=r.bottom_face.cover_m
            z=cover+db/2+(dbl if request.combined_bottom_order=='LONGITUDINAL_ABAJO' else 0) if request.combined_bottom_order else None
            center=col.offset_x_m if axis=='X' else col.offset_y_m
            id='strip:'+f.column_label
            original_center=center
            center=request.strip_centers_m.get(id,center)
            spread_group(scene,id=id,label='Franja transversal · '+f.column_label,choices=[choice(rb)] if rb else [],selection=request.choices.get(id),axis='Y' if axis=='X' else 'X',
                span=width,width=f.strip_width_m,cover=cover,z=z,h=r.h_m,source_d=rb.d_real_m if rb else None,transverse_center=center)
            # Una franja que rebasa un borde no se recorta ni se traslada silenciosamente.
            group=scene.groups[-1]
            group.distribution_center_m=center
            group.center_min_m=-(span-f.strip_width_m)/2
            group.center_max_m=(span-f.strip_width_m)/2
            group.suggested_center_m=min(max(original_center,group.center_min_m),group.center_max_m)
            if abs(center-original_center)>1e-10:
                group.notes.append('Centro de franja de barras declarado distinto al de columna: propuesta de disposición, su resistencia y desarrollo requieren revisión; no sustituye la franja analítica original.')
            paths=[p for p in scene.paths if p.group==id]
            if any(abs(pnt[0])+(p.diameter_m/2 if axis=='X' else 0)>r.B_m/2-cover+1e-9 or abs(pnt[1])+(p.diameter_m/2 if axis=='Y' else 0)>r.L_m/2-cover+1e-9 for p in paths for pnt in p.points):
                group.drawable=False;group.notes.append('La franja rebasa un borde con este reparto; requiere disposición explícita. No se dibuja.');scene.paths=[p for p in scene.paths if p.group!=id]
        scene.notes.append('Sin refuerzo fuera de las franjas ni anclajes inferidos. El orden de capas es declarado; su d no sustituye el del solver histórico.')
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


def render_scene(scene):
    def f(x):return '—' if x is None else f'{x:.5g}'
    rows=''.join('<tr>'+''.join('<td>'+escape(str(v))+'</td>' for v in [g.label,g.source_status,f(g.count),f(g.diameter_m),f(g.nominal_spacing_m),f(g.physical_spacing_m),f(g.bar_length_m),'; '.join(g.notes)])+'</tr>' for g in scene.groups)
    drawings=[]
    colors=['#b54827','#167a68','#2a5f9c','#865799','#866227','#8d3c63']
    for name,axes in [('Planta XY',(0,1)),('Alzado XZ',(0,2)),('Corte YZ',(1,2))]:
        points=[q for p in scene.paths for q in p.points]+[(s.box.center.x+sign*s.box.size.x/2,s.box.center.y+sign*s.box.size.y/2,s.box.center.z+sign*s.box.size.z/2) for s in scene.solids for sign in (-1,1)]
        if not points:continue
        lo=[min(p[a] for p in points) for a in axes];hi=[max(p[a] for p in points) for a in axes]
        margin=max(hi[0]-lo[0],hi[1]-lo[1],.1)*.08
        shapes=[]
        for solid in scene.solids:
            b=solid.box;c=[b.center.x,b.center.y,b.center.z];d=[b.size.x,b.size.y,b.size.z];i,j=axes
            shapes.append(f'<rect x="{c[i]-d[i]/2}" y="{-c[j]-d[j]/2}" width="{d[i]}" height="{d[j]}" fill="#e8e6e0" fill-opacity=".3" stroke="#8896a2" stroke-width="1" vector-effect="non-scaling-stroke"/>')
        for path in scene.paths:
            color=colors[next(i for i,g in enumerate(scene.groups) if g.id==path.group)%len(colors)]
            pts=' '.join(f'{q[axes[0]]},{-q[axes[1]]}' for q in path.points)
            shapes.append(f'<polyline points="{pts}" fill="none" stroke="{color}" stroke-width="1.5" vector-effect="non-scaling-stroke"><title>'+escape(path.id)+'</title></polyline>')
            if all(abs(q[axes[0]]-path.points[0][axes[0]])<1e-12 and abs(q[axes[1]]-path.points[0][axes[1]])<1e-12 for q in path.points):
                shapes.append(f'<circle cx="{path.points[0][axes[0]]}" cy="{-path.points[0][axes[1]]}" r="{path.diameter_m/2}" fill="{color}"><title>'+escape(path.id)+'</title></circle>')
        drawings.append(f'<section><h2>{name}</h2><svg xmlns="http://www.w3.org/2000/svg" viewBox="{lo[0]-margin} {-hi[1]-margin} {hi[0]-lo[0]+2*margin} {hi[1]-lo[1]+2*margin}">'+''.join(shapes)+'</svg></section>')
    return '<!doctype html><html lang="es"><meta charset="utf-8"><title>Propuesta de acero</title><style>body{font:13px system-ui;margin:20px}table{width:100%;table-layout:fixed;border-collapse:collapse;font-size:10px}td,th{padding:5px;border:1px solid #ccc;box-sizing:border-box;overflow-wrap:normal;word-break:normal}th:nth-child(1){width:18%}th:nth-child(2){width:12%}th:nth-child(3){width:5%}th:nth-child(4){width:7%}th:nth-child(5),th:nth-child(6){width:9%}th:nth-child(7){width:10%}th:nth-child(8){width:30%}td:not(:first-child):not(:last-child){white-space:nowrap}td:first-child,h1,p{overflow-wrap:anywhere}svg{width:100%;height:145mm}section{break-inside:avoid}@page{size:A4 landscape;margin:12mm}thead{display:table-header-group}tr{break-inside:avoid}</style><h1>Propuesta de acero · '+escape(scene.alternative_id)+'</h1><p>'+escape(scene.scope)+' · Estado de origen: '+escape(scene.source_status)+'</p>'+''.join('<p>'+escape(n)+'</p>' for n in scene.notes)+'<table><thead><tr>'+''.join('<th>'+t+'</th>' for t in ['Grupo','Estado origen','n','Ø m','s nominal m','s física m','Longitud recta/eje m','Límites'])+'</tr></thead><tbody>'+rows+'</tbody></table>'+''.join(drawings)+'<h2>Identidad de cálculo</h2><p>'+escape(scene.source_key)+'</p></html>'

@router.post('/reinforcement/report',response_class=HTMLResponse)
def proposal_report(request: ProposalRequest):return HTMLResponse(render_scene(steel_proposal(request)))

@router.post('/column-transfer/detail-report',response_class=HTMLResponse)
def transfer_detail_report(request: ColumnTransferRequest):return HTMLResponse(render_scene(local_scene(request)))

@router.post('/beam-layout/detail-report',response_class=HTMLResponse)
def beam_detail_report(request: BeamLayoutRequest):return HTMLResponse(render_scene(commercial_scene(request)))

@router.post('/column-transfer/associated/detail-report',response_class=HTMLResponse)
def associated_detail_report(request: AssociatedTransferRequest):return HTMLResponse(render_scene(associated_scene(request)))
