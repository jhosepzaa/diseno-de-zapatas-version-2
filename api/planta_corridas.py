"""Rutas aditivas de planta para el contrato de corrida recibido de main 25aa1a4."""
from __future__ import annotations

import copy
from dataclasses import replace
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from api import schemas
from api.unit_fields import UNIT_FIELDS, fill_unit_defaults
from planta import comparador, corrida, derivacion, modelo, motor, unidades
from planta.evaluacion import ordenar_miembros

router = APIRouter(prefix='/api/planta/corridas', tags=['Planta · corrida armada'])


class Entrada(BaseModel):
    model_config = ConfigDict(extra='forbid')
    proyecto: dict


class Crear(Entrada):
    linea: str
    peticion: dict


class Comparar(Entrada):
    opciones: list[list[dict]]


def _abrir(datos):
    # El adaptador existente sigue atendiendo las otras tipologías, sin modificar su contrato.
    from api.proyecto_planta import con_defectos_en_unidades
    datos = con_defectos_en_unidades(datos)
    return unidades.regenerar_peticiones(datos)


@router.post('/lineas')
def lineas(req: Entrada):
    try:
        return {'lineas': corrida.lineas(modelo.abrir(_abrir(req.proyecto)))}
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc


@router.post('/crear')
def crear(req: Crear):
    try:
        datos = _abrir(req.proyecto)
        p = modelo.abrir(datos)
        seleccion = next((l for l in corrida.lineas(p) if l['linea'] == req.linea), None)
        if seleccion is None or seleccion['error']:
            raise ValueError(seleccion['error'] if seleccion else 'La línea no existe.')
        miembros = seleccion['miembros']
        ocupados = {m for g in p.grupos if g.aprobacion.estado != 'rechazado' for m in g.miembros}
        if ocupados.intersection(miembros):
            raise ValueError('La línea contiene elementos que ya tienen grupo; retire o rechace ese grupo primero.')
        base = copy.deepcopy(req.peticion)
        # Solo defaults de presentación ya publicados por el motor; no se responden
        # rigidez, recubrimiento, barra ni gancho por el proyectista.
        base.setdefault('search', {}).setdefault('first_column_edge_distance_m', None)
        fill_unit_defaults(base, schemas.StripDesignRequest, UNIT_FIELDS['StripDesignRequest'],
                           p.unidades.model_dump(), ('columns', 'strip'))
        miembros = ordenar_miembros(p, 'corrida', miembros, {'search': {'longitudinal_direction': seleccion['eje']}})
        peticion = derivacion.peticion_efectiva(p, 'corrida', miembros, base)
        _, faltantes = motor.validar_peticion('corrida', peticion)
        if faltantes:
            raise ValueError('; '.join(faltantes))
        ids = {g.id for g in p.grupos}
        gid = next(f'G{n}' for n in range(1, 100000) if f'G{n}' not in ids)
        ahora = datetime.now(timezone.utc).isoformat()
        datos['grupos'].append(dict(id=gid, tipologia='corrida', miembros=miembros, peticion=peticion,
            propuesta=dict(origen='proyectista', justificacion=f'Corrida armada: {req.linea}; nudos originales sin duplicar paños.', propuesto_en=ahora),
            aprobacion=dict(estado='pendiente')))
        datos['registro'].append(dict(id=f'crear-corrida-{ahora}', fecha=ahora, autor='proyectista',
            accion='crear_grupo', resumen=f'{gid}: corrida {req.linea}',
            justificacion='Nudos fuente archivados; traslado de referencia aprobado, sin repartir cargas nuevas.',
            respuesta='aceptada', respondida_en=ahora))
        return {'proyecto': modelo.guardar(modelo.abrir(datos)), 'grupo': gid}
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc


def _rechazos(ev):
    if ev.tipologia=='grupo_zapatas':
        r=ev.resultado
        if not r or r.aceptadas:return None
        return dict(evaluadas=r.evaluadas,titular=r.error or '',motivos=[],
            varias_causas_por_geometria=True,busqueda_automatica=True,nota_busqueda=r.nota)
    if ev.tipologia=='doble_lindero':
        r=ev.resultado
        if not r or r.aceptadas:return None
        return dict(evaluadas=r.evaluadas,titular=r.error or '',
            motivos=[dict(motivo=k,cuenta=v,causa_principal=None,ejemplo='',referencias=[]) for k,v in (r.respuesta or {}).get('discard_summary',{}).items()],
            varias_causas_por_geometria=True,busqueda_automatica=True,nota_busqueda=r.nota)
    from api.proyecto_planta import rechazos_del_motor
    # Mismo DTO de respuesta. El adaptador de presentación de combinada conoce todos
    # sus campos; no cambia estados, acciones ni geometrías de la corrida.
    return rechazos_del_motor(replace(ev, tipologia='combinada') if ev.tipologia == 'corrida' else ev)


@router.post('/disenar')
def disenar(req: Entrada):
    try:
        datos = _abrir(req.proyecto)
        p = modelo.abrir(datos)
        registro = {}
        salida = comparador.disenar_planta(p, None, registro)
        for gid, ev in registro.items():
            salida['grupos'][gid]['rechazos'] = _rechazos(ev)
        salida['piezas'] = {gid: _piezas(p, ev) for gid, ev in registro.items()}
        salida['acero'] = {gid: _acero(p, ev) for gid, ev in registro.items()}
        salida['proyecto'] = datos
        return salida
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc


def _acero(p, ev):
    """Trayectorias del acero del sistema de zapatas y vigas (Fase 15) con z desde el terreno: la base de las zapatas
    está en −Df, como en `_piezas`. Las demás tipologías tienen su propio visor de armado."""
    if ev.tipologia != 'grupo_zapatas' or ev.elegida is None:
        return []
    from engine.units.unit_registry import to_si
    df = to_si(p.terreno.suelo.Df_m, 'length', p.unidades.length)
    return [dict(t, points=[[x, y, z - df] for x, y, z in t['points']])
            for t in (ev.elegida.fila.get('steel_paths') or [])]


def _piezas(p,ev):
    from api.proyecto_planta import piezas_3d
    if ev.tipologia=='grupo_zapatas':
        if ev.elegida is None:return []
        from engine.units.unit_registry import to_si
        from api.proyecto_planta import ALTURA_COLUMNA_ESCENA_M
        from planta import verificaciones
        f=ev.elegida.fila;df=to_si(p.terreno.suelo.Df_m,'length',p.unidades.length)
        alturas={'zapata_'+z['label']:z['h_m'] for z in f['footings']}
        alturas.update({'viga_'+v['label']:v['h_m'] for v in f['beams']})
        piezas=[dict(pieza='viga' if h.pieza.startswith('viga_') else 'zapata',elemento=h.pieza,
                     vertices_m=h.vertices,z_inf_m=-df,z_sup_m=-df+alturas[h.pieza]) for h in ev.huellas]
        tope={m:-df+z['h_m'] for z,s in zip(f['footings'],ev.peticion['sistema']['zapatas']) for m in s['miembros']}
        for m in ev.miembros:
            e=p.elemento(m)
            if e.tipo=='apoyo_sin_seccion':continue
            for seccion in verificaciones.secciones_si(p,e):
                piezas.append(dict(pieza='columna',elemento=m,vertices_m=seccion,
                                   z_inf_m=tope.get(m,-df),z_sup_m=ALTURA_COLUMNA_ESCENA_M))
        return piezas
    if ev.tipologia!='doble_lindero':return piezas_3d(p,ev)
    if ev.elegida is None:return []
    from engine.units.unit_registry import to_si
    f=ev.elegida.fila;df=to_si(p.terreno.suelo.Df_m,'length',p.unidades.length)
    alturas={'line_a':f['h_a_m'],'line_b':f['h_b_m']}
    alturas.update({'zapata_'+z['label']:z['h_m'] for z in f['far_footings']})
    cotas={}
    for v in ev.peticion['beams']:
        alturas['viga_'+v['label']]=to_si(v['beam']['h_m'],'length',p.unidades.length)
        cotas['viga_'+v['label']]=to_si(v['beam'].get('soffit_above_base_m') or 0,'length',p.unidades.length)
    return [dict(pieza='viga' if h.pieza.startswith('viga_') else 'zapata',elemento=h.pieza,
                 vertices_m=h.vertices,z_inf_m=-df+cotas.get(h.pieza,0),
                 z_sup_m=-df+cotas.get(h.pieza,0)+alturas[h.pieza]) for h in ev.huellas]


@router.post('/comparar')
def comparar(req: Comparar):
    from api.planta_proyecto import GrupoDePrueba
    try:
        opciones = [[GrupoDePrueba.model_validate(g).model_dump() for g in o] for o in req.opciones]
        p = modelo.abrir(_abrir(req.proyecto))
        registro = {}
        salida = comparador.comparar(p, opciones, registro)
        for o in salida['opciones']:
            for i, f in enumerate(o['grupos'], 1):
                f['rechazos'] = _rechazos(registro[f"O{o['opcion']}.{i}"])
        return salida
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
