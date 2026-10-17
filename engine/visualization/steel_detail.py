"""Detalle aditivo de acero. Distribución geométrica A autorizada el 17-10-2026.
No modifica verificaciones, métricas ni armado del cálculo de origen.
"""
from __future__ import annotations
from math import cos, sin, pi
from typing import Literal
from pydantic import BaseModel, Field
from engine.visualization.scene_dto import BoxDTO, Vec3
from engine.foundation.column_transfer_adapter import content_key
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation

Point = tuple[float, float, float]

class SteelChoice(BaseModel):
    key: str
    designation: str
    diameter_m: float
    count: int
    nominal_spacing_m: float | None = None
    source_status: str
    development_ok: bool | None = None

class SteelPath(BaseModel):
    id: str
    group: str
    designation: str
    diameter_m: float
    points: list[Point]
    length_m: float
    termination: str = 'RECTA; extremos sin detalle de anclaje'

class SteelGroup(BaseModel):
    id: str
    label: str
    source_status: str
    choices: list[SteelChoice] = Field(default_factory=list)
    selected_key: str | None = None
    count: int | None = None
    nominal_spacing_m: float | None = None
    physical_spacing_m: float | None = None
    diameter_m: float | None = None
    bar_length_m: float | None = None
    total_length_m: float | None = None
    source_d_m: float | None = None
    proposed_d_m: float | None = None
    distribution_center_m: float | None = None
    suggested_center_m: float | None = None
    center_min_m: float | None = None
    center_max_m: float | None = None
    drawable: bool = False
    notes: list[str] = Field(default_factory=list)

class SteelSolid(BaseModel):
    id: str
    label: str
    box: BoxDTO

class SteelScene(BaseModel):
    version: str = '1'
    units: str = 'SI'
    source_key: str
    alternative_id: str
    source_status: str
    scope: str = 'PROPUESTA_GEOMETRICA; NO ES PLANO DE CONSTRUCCION'
    complete_detail: Literal[False] = False
    groups: list[SteelGroup] = Field(default_factory=list)
    paths: list[SteelPath] = Field(default_factory=list)
    solids: list[SteelSolid] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=lambda: [
        'La propuesta no recalcula capacidades ni cambia el estado de la alternativa de origen.',
        'Longitudes por eje; no son metrados de fabricación. Sin anclajes, empalmes o desperdicio no representados.',
    ])


def choice(bar, status=None):
    data=dict(designation=bar.bar_designation, diameter_m=bar.diameter_mm/1000,
              count=bar.n_bars, nominal_spacing_m=bar.spacing_m,
              source_status=str((status or bar.status).value if hasattr(status or bar.status,'value') else status or bar.status),
              development_ok=getattr(bar,'development_ok',None))
    return SteelChoice(key=content_key('rebar',data),**data)


def spread_group(scene, *, id, label, choices, selection, axis, span, width, cover, z,
                 transverse_center=0.0, longitudinal_center=0.0, source_d=None, h=None, face='inferior'):
    group=SteelGroup(id=id,label=label,source_status=choices[0].source_status if choices else 'NO VERIFICADO',choices=choices,source_d_m=source_d)
    scene.groups.append(group)
    if not choices:
        group.notes.append('El cálculo no entrega una selección de barras para este grupo.');return
    selected=next((c for c in choices if c.key==selection),None) if selection else choices[0]
    if selected is None:raise ValueError('Opción de acero inexistente para '+id)
    group.selected_key=selected.key;group.source_status=selected.source_status
    group.count=selected.count;group.nominal_spacing_m=selected.nominal_spacing_m;group.diameter_m=selected.diameter_m
    if z is None:
        group.notes.append('Falta declarar orden de capas. No se asigna una cota ni se dibuja este grupo.');return
    n=selected.count;db=selected.diameter_m
    usable=width-2*cover-db
    length=span-2*cover
    if n<2 or usable<=0 or length<=0 or z-db/2<cover-1e-10 or h is None or z+db/2>h-cover+1e-10:
        group.notes.append('La disposición no cabe con los recubrimientos y cantidades declarados. No se dibuja.');return
    spacing=usable/(n-1)
    if spacing<=db:
        group.notes.append('Barras superpuestas o en contacto. No se dibuja.');return
    group.physical_spacing_m=spacing;group.bar_length_m=length;group.total_length_m=n*length
    group.proposed_d_m=h-z if face=='inferior' else z
    group.drawable=True
    group.notes.append('Distribución uniforme entre recubrimientos libres; decisión geométrica A del 17-10-2026.')
    if selected.nominal_spacing_m is not None and abs(spacing-selected.nominal_spacing_m)>1e-9:
        group.notes.append('La separación física difiere de la nominal; no sustituye el espaciamiento del cálculo histórico.')
    if source_d is not None and abs(group.proposed_d_m-source_d)>1e-9:
        group.notes.append('El d de la propuesta difiere del cálculo de origen: requiere verificar nuevamente esa disposición antes de usarla.')
    group.notes.append('Separación constructiva completa, agregado, reparto y anclajes pendientes de comprobación conjunta.')
    for i in range(n):
        transverse=transverse_center-usable/2+i*spacing
        a=(longitudinal_center-length/2,transverse,z);b=(longitudinal_center+length/2,transverse,z)
        if axis=='Y':a=(a[1],a[0],a[2]);b=(b[1],b[0],b[2])
        scene.paths.append(SteelPath(id=f'{id}:{i+1}',group=id,designation=selected.designation,diameter_m=db,points=[a,b],length_m=length))


def translate_paths(scene,start,dx,dy=0,dz=0,rotate=False):
    for p in scene.paths[start:]:
        p.points=[(y+dx,x+dy,z+dz) if rotate else (x+dx,y+dy,z+dz) for x,y,z in p.points]


def footing_groups(scene,candidate,prefix,selected):
    g=candidate.rebar_geometry
    if g is None:
        scene.notes.append(prefix+': sin geometría de parrilla de origen.');return
    for axis in ('X','Y'):
        layer=getattr(g,'layer_'+axis.lower());bar=getattr(candidate,'rebar_'+axis.lower())
        options=[bar]+list(getattr(candidate,'rebar_options_'+axis.lower()))
        choices=list({c.key:c for c in [choice(o) for o in options]}.values())
        chosen=next((c for c in choices if c.key==selected.get(prefix+':'+axis)),choices[0])
        # La elección de otro diámetro requiere recomponer las dos cotas de capa.
        if selected.get(prefix+':'+axis) and chosen.diameter_m!=layer.bar_diameter_m:
            scene.notes.append(prefix+': diámetro alternativo; la cota se propone con el orden de capas del modelo, no cambia su d histórico.')
        bottom_axis=g.bottom_layer_direction
        other_axis='Y' if axis=='X' else 'X'
        other_choices=[choice(getattr(candidate,'rebar_'+other_axis.lower()))]+[choice(o) for o in getattr(candidate,'rebar_options_'+other_axis.lower())]
        other=next((c for c in other_choices if c.key==selected.get(prefix+':'+other_axis)),other_choices[0])
        z=layer.bottom_cover_m+chosen.diameter_m/2+(other.diameter_m if axis!=bottom_axis else 0)
        spread_group(scene,id=prefix+':'+axis,label=prefix+' · parrilla '+axis,choices=choices,selection=selected.get(prefix+':'+axis),axis=axis,
            span=candidate.B_m if axis=='X' else candidate.L_m,width=candidate.L_m if axis=='X' else candidate.B_m,
            cover=layer.side_cover_m,z=z,source_d=layer.d_m,h=candidate.h_m)
        if layer.has_hook:
            scene.groups[-1].notes.append('Gancho '+layer.hook_type+' declarado en origen: sin geometría de extremo, solo se representa el tramo recto; no se incluye el doblez en su longitud.')
            for path in scene.paths:
                if path.group==prefix+':'+axis:path.termination='TRAMO RECTO; GANCHO DECLARADO SIN GEOMETRIA'


def beam_scene(result):
    req=result.request
    scene=SteelScene(source_key=content_key('beam-detail',req),alternative_id=req.section_id,source_status=result.overall_status.value)
    scene.solids=[SteelSolid(id='beam',label='Viga: tramo libre declarado',box=BoxDTO(center=Vec3(x=req.clear_span_m/2,y=0,z=req.h_m/2),size=Vec3(x=req.clear_span_m,y=req.b_m,z=req.h_m)))]
    scene.notes.append('C4: X a lo largo del vano libre, Y transversal, Z desde la base. Sección/tramo local declarado; no se asocia automáticamente a una viga del proyecto.')
    if not result.geometry_valid:
        scene.notes.append('Geometría C4 inválida: no se publican barras dibujables.');return scene
    for face in ('top','bottom'):
        bars=[b for b in result.bars if b.face==face]
        group=SteelGroup(id=face,label='Cara '+('superior' if face=='top' else 'inferior'),source_status=result.overall_status.value,
            count=len(bars),diameter_m=bars[0].diameter_mm/1000 if bars else None,drawable=bool(bars),
            bar_length_m=req.clear_span_m,total_length_m=len(bars)*req.clear_span_m,
            notes=['Barras truncadas a las caras del vano libre; no implica anclaje en los apoyos.'])
        scene.groups.append(group)
        if len(bars)>1:group.physical_spacing_m=abs(bars[1].x_m-bars[0].x_m)
        for b in bars:
            z=req.h_m-b.z_from_top_m
            scene.paths.append(SteelPath(id=b.id,group=face,designation=b.designation,diameter_m=b.diameter_mm/1000,
                points=[(0,b.x_m,z),(req.clear_span_m,b.x_m,z)],length_m=req.clear_span_m))
    scene.groups.append(SteelGroup(id='stirrups',label='Estribos declarados; forma pendiente',source_status=result.overall_status.value,diameter_m=rebar_by_designation(req.stirrup_designation).diameter_mm/1000,nominal_spacing_m=req.stirrup_spacing_m,notes=['Faltan primera/última posición, geometría de codos y cierre. No se inventa cantidad ni trayectoria de fabricación.']))
    scene.notes+=['Estribos: '+req.stirrup_designation+f' @ {req.stirrup_spacing_m:g} m declarados. No se dibujan dobleces/colas sin su geometría.',
                  'Confinamiento, continuidad y apoyos no quedan demostrados por esta imagen.']
    return scene


def transfer_scene(result):
    req=result.request;g=req.geometry
    scene=SteelScene(source_key=content_key('transfer-detail',req),alternative_id=req.interface_id,source_status=result.overall_status.value)
    scene.solids=[SteelSolid(id='support',label='Apoyo',box=BoxDTO(center=Vec3(x=-g.offset_x_m,y=-g.offset_y_m,z=-g.support_depth_m/2),size=Vec3(x=g.support_x_m,y=g.support_y_m,z=g.support_depth_m))),
        SteelSolid(id='column',label='Elemento soportado',box=BoxDTO(center=Vec3(x=0,y=0,z=g.supported_height_m/2),size=Vec3(x=g.column_x_m,y=g.column_y_m,z=g.supported_height_m)))]
    scene.notes.append('C3: origen en el centro de la interfaz de la columna; Z positivo hacia columna y negativo hacia cimentación. El apoyo conserva el desplazamiento declarado.')
    for bar in req.bars or []:
        db=rebar_by_designation(bar.designation).diameter_mm/1000
        for side,sign in [('support',-1),('supported',1)]:
            anchor=getattr(bar,side+'_anchor');key=bar.id+':'+side
            group=SteelGroup(id=key,label=bar.id+' · '+('cimentación' if side=='support' else 'columna'),source_status=result.overall_status.value,diameter_m=db,count=1)
            scene.groups.append(group)
            if anchor is None:
                group.notes.append('Falta longitud y terminación del anclaje.');continue
            points=[(bar.x_m,bar.y_m,0.)];length=0.
            def point(u,q,axis='X'):
                return (bar.x_m+(u if axis=='X' else 0),bar.y_m+(u if axis=='Y' else 0),sign*q)
            if anchor.termination=='RECTA_CONTINUA':
                points.append(point(0,anchor.available_m));length=anchor.available_m
                group.notes.append('Se representa el tramo recto disponible declarado; confirmar longitud realmente colocada. No es longitud de corte.')
            elif anchor.termination in ('GANCHO_90','GANCHO_180') and anchor.hook:
                hook=anchor.hook
                invalid=any(c.status.value=='FAIL' and c.id.startswith('anchor:'+bar.id+':'+side+':') and c.id.rsplit(':',1)[-1] in ('fit','projection','tail_side','bend','tail','cover_declared') for c in result.checks)
                if invalid:
                    group.notes.append('El detalle de gancho falla una comprobación geométrica de origen; no se dibuja como válido.');continue
                radius=(hook.inside_bend_diameter_mm/1000+db)/2
                turn=1 if hook.bend_sign=='+' else -1
                angle=pi/2 if anchor.termination=='GANCHO_90' else pi
                straight=hook.straight_before_bend_m
                points.append(point(0,straight,hook.bend_axis))
                steps=12 if angle<pi else 24
                for i in range(1,steps+1):
                    t=angle*i/steps;points.append(point(turn*radius*(1-cos(t)),straight+radius*sin(t),hook.bend_axis))
                if angle<pi:points.append(point(turn*(radius+hook.tail_length_m),straight+radius,hook.bend_axis))
                else:points.append(point(turn*2*radius,straight-hook.tail_length_m,hook.bend_axis))
                length=straight+radius*angle+hook.tail_length_m
                group.notes.append('Curva por eje: arco circular según diámetro interior y cola declarados; desarrollo se lee en las verificaciones originales.')
            else:
                group.notes.append('Terminación sin trayectoria modelada: '+anchor.termination);continue
            if length<=0:
                group.notes.append('Longitud nula: no se dibuja.');continue
            group.drawable=True;group.bar_length_m=length;group.total_length_m=length
            scene.paths.append(SteelPath(id=key,group=key,designation=bar.designation,diameter_m=db,points=points,length_m=length,termination=anchor.termination))
    if req.bars is None:scene.notes.append('Barras no declaradas; no se genera jaula ficticia.')
    scene.notes.append('Cada lado se representa por separado. No se presume continuidad ni se contabilizan dos lados como dos barras independientes de fabricación.')
    return scene
