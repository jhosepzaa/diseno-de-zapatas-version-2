"""Enlace revisable del proyecto importado con el doble lindero; no calcula ingeniería."""
import copy
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from planta import doble_lindero as dl, modelo, motor, unidades
from planta.importacion import firma
from planta.evaluacion import evaluar, fila

router=APIRouter(prefix='/api/planta/doble-lindero',tags=['Planta · doble lindero'])


class Entrada(BaseModel):
    model_config=ConfigDict(extra='forbid')
    proyecto:dict
    peticion:dict|None=None


class Crear(Entrada):
    revision_proyecto:str
    revision_peticion:str


class ConfirmarPreliminar(Entrada):
    ruta:str


def _preparar(req):
    p=modelo.abrir(unidades.regenerar_peticiones(req.proyecto))
    base=copy.deepcopy(req.peticion if req.peticion is not None else p.plantillas.get('doble_lindero',{}))
    ms=dl.miembros(p,base)
    peticion=dl.derivar(p,ms,base)
    dto,faltan=motor.validar_peticion('doble_lindero',peticion)
    return p,ms,peticion,dto,faltan


@router.post('/vista-previa')
def vista_previa(req:Entrada):
    try:
        p,ms,peticion,dto,faltan=_preparar(req)
        from planta import preliminares
        return dict(peticion=peticion,miembros=ms,datos_faltantes=faltan,puede_crear=dto is not None,
                    supuestos=[t.model_dump(mode='json') for t in preliminares.trazas(peticion,'vista-doble')],
                    aviso_peso_via=('El perfil recomienda peso EXPLICITO. El motor no lo admite en los ejes vía; '
                                   'su tratamiento queda pendiente, sin suponerlo incluido en ETABS.'
                                   if peticion.get(preliminares.HABILITADOS) and any(v.get('via_line') and not v['beam'].get('self_weight_mode') for v in peticion['beams']) else None),
                    revision_proyecto=firma(req.proyecto),revision_peticion=firma(peticion),
                    contencion_previa=[t.model_dump(mode='json') for t in dl.precontencion(p,peticion)],
                    predimensionamiento=[t.model_dump(mode='json') for t in dl.trazas_predimensionamiento(p,peticion)],
                    aviso='Conexiones propuestas para revisión. Ni la plantilla ni el predimensionamiento aprueban el diseño.')
    except (ValueError,KeyError) as exc:
        raise HTTPException(422,detail=str(exc)) from exc


@router.post('/crear')
def crear(req:Crear):
    try:
        p,ms,peticion,dto,faltan=_preparar(req)
        if req.revision_proyecto!=firma(req.proyecto) or req.revision_peticion!=firma(peticion):
            raise ValueError('La vista previa está obsoleta; revise de nuevo las conexiones y declaraciones.')
        if faltan:raise ValueError('Faltan datos: '+'; '.join(faltan))
        ocupados={m for g in p.grupos if g.aprobacion.estado!='rechazado' for m in g.miembros}
        if ocupados.intersection(ms):raise ValueError('Hay elementos con un grupo activo; retire ese grupo antes de duplicar cargas.')
        ahora=datetime.now(timezone.utc).isoformat()
        datos=modelo.guardar(p);ids={g.id for g in p.grupos}
        gid=next(f'G{i}' for i in range(1,100000) if f'G{i}' not in ids)
        datos['grupos'].append(dict(id=gid,tipologia='doble_lindero',miembros=ms,peticion=peticion,
            propuesta=dict(origen='proyectista',justificacion='Vinculación revisada: dos corridas y vigas eje por eje.',propuesto_en=ahora),
            aprobacion=dict(estado='pendiente')))
        datos['registro'].append(dict(id=f'doble-{ahora}',fecha=ahora,autor='proyectista',accion='crear_grupo',
            resumen=f'{gid}: doble lindero pendiente de aprobación',justificacion='Se conservan nudos originales, columnas y cruces; crear no aprueba ni verifica el sistema.',
            respuesta='aceptada',respondida_en=ahora))
        return dict(proyecto=modelo.guardar(modelo.abrir(datos)),grupo=gid)
    except (ValueError,KeyError) as exc:
        raise HTTPException(422,detail=str(exc)) from exc


@router.post('/probar')
def probar(req:Entrada):
    try:
        p,ms,peticion,dto,faltan=_preparar(req)
        ev=evaluar(p,'prueba-doble','doble_lindero',ms,peticion)
        alternativas = (ev.resultado.respuesta or {}).get('top', []) if ev.resultado else []
        return dict(evaluacion=fila(ev),peticion=peticion,
                    piezas=ev.elegida.fila if ev.elegida else None,
                    traza_motor=next((a['trace'] for a in alternativas if ev.elegida and a['id']==ev.elegida.id),[]),
                    traza_rechazadas={id_:[t.model_dump(mode='json') for t in ts] for id_,ts in ev.traza_descartadas.items()})
    except (ValueError,KeyError) as exc:
        raise HTTPException(422,detail=str(exc)) from exc


@router.post('/guardar-plantilla')
def guardar_plantilla(req:Entrada):
    """Acción manual: conserva declaraciones aun incompletas, sin aprobar grupos."""
    try:
        p,ms,peticion,dto,faltan=_preparar(req)
        base={k:copy.deepcopy(peticion.get(k,{})) for k in ('top_cover','search')}
        from planta.preliminares import HABILITADOS, ORIGENES
        for campo in (HABILITADOS, ORIGENES):
            if campo in peticion:base[campo]=copy.deepcopy(peticion[campo])
        for l in ('line_a','line_b'):
            v=peticion[l]
            base[l]=dict(label=v['label'],edge=v['edge'],strip={k:x for k,x in v['strip'].items()
                if k in ('rigid_body_declaration','wall_side_anchorage_declared','top_hook_type_transverse')})
        base['beams']=[]
        if peticion.get('far_lines'):
            base['far_lines'] = [{**{k:x for k,x in l.items() if k not in ('columns','start_clearance_m')},
                                  'columns':[{'label':c['label']} for c in l['columns']]} for l in peticion['far_lines']]
        for v in peticion['beams']:
            b={k:copy.deepcopy(v[k]) for k in ('label','column_a','column_b','beam','depth_search','via_line') if k in v}
            b['beam'].pop('concrete_unit_weight_kNm3',None)  # es el material único del proyecto
            if v.get('far_footing'):
                b['far_footing']={k:x for k,x in v['far_footing'].items() if k in ('label','B_m','L_m','h_m','hook_type_x','hook_type_y','top_hook_type_x','top_hook_type_y')}
            base['beams'].append(b)
        datos=modelo.guardar(p);datos['plantillas']['doble_lindero']=base
        ahora=datetime.now(timezone.utc).isoformat()
        datos['registro'].append(dict(id='plantilla-doble-'+ahora,fecha=ahora,autor='proyectista',accion='declarar_plantilla_doble',
            resumen='Declaraciones manuales de doble lindero; no aprueba grupos ni acredita un diseño.',
            justificacion='Plantilla conservada con datos pendientes: '+'; '.join(faltan),respuesta='aceptada',respondida_en=ahora))
        return dict(proyecto=modelo.guardar(modelo.abrir(datos)),datos_faltantes=faltan)
    except (ValueError,KeyError) as exc:
        raise HTTPException(422,detail=str(exc)) from exc


@router.post('/activar-preliminares')
def activar_preliminares(req:Entrada):
    from planta.preliminares import activar
    try:
        datos = guardar_plantilla(req)['proyecto'] if req.peticion is not None else req.proyecto
        return {'proyecto':activar(datos)}
    except (ValueError,KeyError) as exc:
        raise HTTPException(422,detail=str(exc)) from exc


@router.post('/confirmar-preliminar')
def confirmar_preliminar(req:ConfirmarPreliminar):
    from planta.preliminares import ORIGENES
    try:
        p,ms,peticion,dto,faltan=_preparar(req)
        if req.ruta not in peticion.get(ORIGENES,{}):
            raise ValueError('Ese dato ya cambió o no corresponde a un supuesto vigente.')
        del peticion[ORIGENES][req.ruta]
        salida=guardar_plantilla(Entrada(proyecto=req.proyecto,peticion=peticion))
        evento=salida['proyecto']['registro'][-1]
        evento['accion']='confirmar_criterio_preliminar'
        evento['resumen']=f'Dato de plantilla revisado por el proyectista: {req.ruta}.'
        evento['justificacion']='Se conserva el valor de la plantilla y se retira su origen supuesto. '+evento['justificacion']
        return salida
    except (ValueError,KeyError) as exc:
        raise HTTPException(422,detail=str(exc)) from exc
