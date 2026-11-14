"""Rutas aditivas de fase 14: reglas locales y progreso, sin proveedor de IA."""
from __future__ import annotations

import copy
import threading
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from planta import total
from planta.importacion import firma

router=APIRouter(prefix='/api/planta',tags=['Planta · propuesta completa'])
_lock=threading.RLock()
_motor_lock=threading.Lock()
_ejecutor=ThreadPoolExecutor(max_workers=1,thread_name_prefix='planta-total')
_tareas={}
_propuestas={}


class Entrada(BaseModel):
    model_config=ConfigDict(extra='forbid')
    proyecto:dict


class Aplicar(Entrada):
    propuesta_id:str
    aceptar:bool


class DeclararMuro(BaseModel):
    model_config=ConfigDict(extra='forbid')
    id:str
    confinado:bool|None=None
    vertical_bar:str|None=None
    vertical_bar_hooked:bool|None=None


class PrepararEdb(Entrada):
    lectura:dict
    correspondencia:dict
    muros:list[DeclararMuro]=Field(default_factory=list)
    apoyos_sin_seccion:list[str]=Field(default_factory=list)
    lineas_columnas:dict[str,str]=Field(default_factory=dict)


def _error(exc):
    return HTTPException(422,detail=str(exc))


def _guardar(r):
    with _lock:
        _propuestas[r['id']]=copy.deepcopy(r)
        while len(_propuestas)>16:
            _propuestas.pop(next(iter(_propuestas)))
    return r


@router.post('/proponer-todo')
def proponer(req:Entrada):
    try:
        with _motor_lock:
            return _guardar(total.proponer(req.proyecto))
    except (ValueError,KeyError) as exc:
        raise _error(exc) from exc


@router.post('/proponer-todo/aplicar')
def aplicar(req:Aplicar):
    if req.aceptar is not True:
        raise HTTPException(422,detail='Aplicar requiere la aceptación explícita del proyectista.')
    with _lock:
        r=copy.deepcopy(_propuestas.get(req.propuesta_id))
    if r is None:
        raise HTTPException(409,detail='La propuesta no está disponible en este servidor; calcúlela de nuevo.')
    try:
        return dict(proyecto=total.aplicar(req.proyecto,r))
    except ValueError as exc:
        raise _error(exc) from exc


def _calcular(id_,datos):
    def progreso(**campos):
        with _lock:
            if _tareas[id_]['cancelar']:
                raise ValueError('Propuesta descartada. El cálculo se detuvo entre evaluaciones.')
            _tareas[id_].update(campos)
    try:
        with _motor_lock:
            progreso(estado='calculando',etapa='Preparando elementos, líneas y fuentes de carga.')
            r=_guardar(total.proponer(datos,progreso))
        with _lock:
            _tareas[id_].update(estado='cancelada' if _tareas[id_]['cancelar'] else 'completa',resultado=r)
    except Exception as exc:
        with _lock:
            _tareas[id_].update(estado='cancelada' if _tareas[id_]['cancelar'] else 'error',error=str(exc))


@router.post('/proponer-todo/tareas')
def iniciar(req:Entrada):
    try:
        total.preparar(req.proyecto)
    except ValueError as exc:
        raise _error(exc) from exc
    id_=uuid4().hex
    with _lock:
        for anterior in list(_tareas):
            if len(_tareas)<16:
                break
            if _tareas[anterior]['estado'] in ('completa','error','cancelada'):
                _tareas.pop(anterior)
        _tareas[id_]=dict(tarea=id_,estado='en_cola',etapa='En espera. Las evaluaciones del motor son secuenciales.',
                          revision_proyecto=firma(req.proyecto),cancelar=False)
    _ejecutor.submit(_calcular,id_,copy.deepcopy(req.proyecto))
    return dict(tarea=id_,revision_proyecto=firma(req.proyecto))


@router.get('/proponer-todo/tareas/{id_}')
def consultar(id_:str):
    with _lock:
        if id_ not in _tareas:
            raise HTTPException(404,detail='No existe esa tarea en el servidor actual.')
        return copy.deepcopy({k:v for k,v in _tareas[id_].items() if k!='cancelar'})


@router.delete('/proponer-todo/tareas/{id_}')
def descartar(id_:str):
    with _lock:
        if id_ not in _tareas:
            raise HTTPException(404,detail='No existe esa tarea.')
        _tareas[id_]['cancelar']=True
    return dict(mensaje='Descartada. Una llamada al motor que ya esté en curso terminará antes de detenerse.')


@router.post('/etabs/preparar-planta')
def preparar_edb(req:PrepararEdb):
    from planta.edb_planta import preparar
    try:
        r=preparar(req.proyecto,req.lectura,req.correspondencia,
                   [m.model_dump() for m in req.muros],req.apoyos_sin_seccion,req.lineas_columnas)
        return dict(**r,revision_proyecto=firma(req.proyecto))
    except (ValueError,KeyError,TypeError) as exc:
        raise _error(exc) from exc
