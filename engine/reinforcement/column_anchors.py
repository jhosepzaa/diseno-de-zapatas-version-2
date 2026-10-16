"""Gancho estándar vertical C3: longitud de desarrollo y envolvente física bilateral.

Planos X-z/Y-z, dirección z hacia el interior del lado verificado. No aplica
reducciones por confinamiento/recubrimiento ni modela traslapes o dispositivos.
"""
from math import sqrt
from engine.codes.peru.e060_development import hook_development_length, SQRT_FC_MAX_MPA
from engine.results.status import CheckStatus as S
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation


def check_standard_hook(req, bar, side, fc, db, out, compression_required, tension_required):
    anchor=getattr(bar,side+'_anchor'); detail=anchor.hook
    key=f'anchor:{bar.id}:{side}'
    if detail is None:
        out.add(key,'Anclaje con gancho estándar','§§7.1/7.2; §12.5',status=S.NOT_VERIFIED,
            missing=[f'bars.{bar.id}.{side}_anchor.hook'],
            message='Falta geometría de doblado, cola, orientación y recubrimiento; no basta declarar GANCHO.')
        return None
    g=req.geometry; sign=1 if detail.bend_sign=='+' else -1
    radius=(detail.inside_bend_diameter_mm/1000+db)/2
    half=db/2; straight=detail.straight_before_bend_m
    depth=straight+radius+half
    is90=anchor.termination=='GANCHO_90'
    reach=radius+detail.tail_length_m if is90 else 2*radius
    x=bar.x_m+(g.offset_x_m if side=='support' else 0)
    y=bar.y_m+(g.offset_y_m if side=='support' else 0)
    endx=x+sign*reach if detail.bend_axis=='X' else x
    endy=y+sign*reach if detail.bend_axis=='Y' else y
    xmin,xmax=min(x,endx)-half,max(x,endx)+half
    ymin,ymax=min(y,endy)-half,max(y,endy)+half
    # Gancho 180 vuelve hacia la interfaz: la cola debe quedar dentro del lado.
    zmin=min(straight,straight-detail.tail_length_m) - half if not is90 else straight-half
    B,L,H=(g.support_x_m,g.support_y_m,g.support_depth_m) if side=='support' else (g.column_x_m,g.column_y_m,g.supported_height_m)
    mincover=min(xmin+B/2,B/2-xmax,ymin+L/2,L/2-ymax,H-depth)
    bending_min=6*db if db<=.0254+1e-9 else 8*db if db<=.0349+1e-9 else 10*db
    tail_min=12*db if is90 else max(4*db,.065)
    required_cover=.075 if detail.exposure=='CONTRA_SUELO' else .04
    hypotheses=['Gancho vertical en plano X-z/Y-z; proyección a borde exterior del doblez, no longitud de arco.',
        'Cola y diámetro interior declarados; sin factores reductores de §12.5.3/12.5.4.',
        'Exposición limitada a vaciado contra suelo o elemento protegido; otras exposiciones requieren detalle propio.']
    for suffix,title,demand,capacity,unit,eq,ref in [
        ('bend','Diámetro interior de doblado',bending_min,detail.inside_bend_diameter_mm/1000,'m','D_interior >= múltiplo db, Tabla 7.1','§7.2.1, Tabla 7.1'),
        ('tail','Extensión recta del gancho',tail_min,detail.tail_length_m,'m','cola >= 12db (90); max(4db,65mm) (180)','§7.1.1/7.1.2'),
        ('cover_declared','Recubrimiento declarado del alojamiento',required_cover,detail.clear_cover_m,'m','c_declarado >= mínimo exposición','§7.7.1(a)/(c)'),
        ('fit','Recubrimiento físico del gancho',detail.clear_cover_m,mincover,'m','min(distancia envolvente a caras exteriores) >= c_declarado','§7.7.1; geometría declarada'),
        ('projection','Proyección física dentro de longitud disponible',depth,anchor.available_m,'m','z_exterior = recta + (D_interior+db)/2 + db/2 <= disponible','§12.5.2, Fig.12.5.2'),
        ('tail_side','Cola del retorno dentro del lado de la interfaz',0,zmin,'m','z_min_cola >= 0; no atraviesa la interfaz','Modelo geométrico del gancho'),
    ]:
        out.add(key+':'+suffix,title,ref,demand=demand,capacity=capacity,unit=unit,
            equation=eq,substitution=f'{demand:.12g} <= {capacity:.12g} {unit}',
            inputs={'db_m':db,'D_interior_mm':detail.inside_bend_diameter_mm,'recta_m':straight,
                    'cola_m':detail.tail_length_m,'proyeccion_m':depth},hypotheses=hypotheses,
            message='El detalle se comprueba en '+side+'; no se infiere de la parrilla de cimentación.')
    if tension_required:
        dev=hook_development_length(db,req.materials.fy_MPa,fc,'90' if is90 else '180')
        out.add(key,'Desarrollo a tracción con gancho','§12.5.1–12.5.3; §12.1.3',
            demand=dev.ldg_m,capacity=depth,unit='m',equation=dev.equation_symbolic,
            substitution=dev.equation_substituted+f'; proyección real={depth:.12g} m',hypotheses=hypotheses,
            inputs={'fc_MPa':fc,'fy_MPa':req.materials.fy_MPa,'db_m':db},
            message='Capacidad de anclaje condicionada a geometría y desarrollo del otro lado, comprobados separadamente.')
    else:
        out.add(key,'Gancho sin crédito en compresión','§12.5.5',status=S.INFO,applicable=False,
            message='Sin demanda de tracción: el gancho no aporta desarrollo; se verifica únicamente la recta antes del doblez.')
    if compression_required:
        ldc=max(.24*req.materials.fy_MPa/min(sqrt(fc),SQRT_FC_MAX_MPA)*db,
                .043*req.materials.fy_MPa*db,.2)
        out.add(key+':compression','Desarrollo recto antes del gancho en compresión','§12.3; §12.5.5',
            demand=ldc,capacity=straight,unit='m',equation='ldc <= recta antes de tangencia; el gancho no aporta en compresión',
            substitution=f'{ldc:.12g} <= {straight:.12g} m',hypotheses=hypotheses,
            message='Hay combinación con compresión; se exige desarrollo recto separado, sin acreditar el doblez.')
    return xmin,xmax,ymin,ymax,max(0,zmin),depth


def check_hook_clearance(req,out,envelopes):
    """Envolventes que se cruzan no demuestran distancia libre; requieren revisión 3D.

    Se admite separación demostrada por cajas disjuntas. Una intersección de cajas
    no se presenta como choque seguro ni se usa para rechazar sin resolver la curva.
    """
    diameters={b.id:rebar_by_designation(b.designation).diameter_mm/1000 for b in req.bars or []}
    for (id,side),box in envelopes.items():
        for other in req.bars or []:
            if other.id==id:continue
            other_box=envelopes.get((other.id,side))
            if other_box is None:
                anchor=getattr(other,side+'_anchor')
                if anchor is None:continue
                r=diameters[other.id]/2
                x=other.x_m+(req.geometry.offset_x_m if side=='support' else 0)
                y=other.y_m+(req.geometry.offset_y_m if side=='support' else 0)
                other_box=(x-r,x+r,y-r,y+r,0,anchor.available_m)
            # Incluir el tramo vertical de otra barra doblada: una curva puede
            # cruzar su fuste aunque los dos dobleces estén a cotas distintas.
            other_box=(*other_box[:4],0,other_box[5])
            gap=sqrt(sum(max(0,other_box[i]-box[i+1],box[i]-other_box[i+1])**2 for i in (0,2,4)))
            db=max(diameters[id],diameters[other.id])
            compression=any(a.P_kN>0 for a in req.actions)
            minimum=max(.04 if compression else .025,1.5*db if compression else db)
            if gap<minimum-1e-12:
                out.add(f'anchor:{id}:{side}:clearance:{other.id}','Separación entre trayectorias de barras',
                    '§7.6; detalle tridimensional',status=S.NOT_VERIFIED,tbd='TBD-C14',
                    message=f'La distancia garantizada por envolventes de {id}/{other.id} es {gap:.12g} m < {minimum:.12g} m; falta demostrar distancia libre entre curvas reales (§7.6; no incluye restricción de agregado).')
