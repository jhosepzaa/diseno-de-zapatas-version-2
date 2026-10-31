"""Rutas aditivas de ETABS 22 (C1). Leer, proponer la correspondencia, vista previa y aplicar.

Leer y proponer no cambian nada. Aplicar cambia las cargas del proyecto: es la acción de la
tarjeta «Aceptar» del proyectista (DI-12), y recalcula la vista previa aquí mismo en vez de
fiarse de la que le manden.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from etabs import asignacion, correspondencia
from etabs.lectura import a_json, desde_json
from planta import modelo

router = APIRouter(prefix="/api/planta/etabs", tags=["Planta · ETABS"])


def _422(exc: Exception) -> HTTPException:
    if isinstance(exc, ValidationError):
        return HTTPException(422, detail=exc.errors(include_context=False, include_input=False, include_url=False))
    return HTTPException(422, detail=str(exc))


class LeerEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    ruta_edb: str = Field(min_length=1, description="Modelo de ETABS 22 en esta máquina. Se lee una copia.")
    casos: list[str] | None = Field(default=None, description="Casos o combinaciones a leer; sin indicar, todos menos los modales.")


@router.post("/leer")
def leer(req: LeerEntrada) -> dict:
    """Abre una COPIA del modelo en ETABS 22, analiza si falta y lee. Tarda de 1 a 4 minutos."""
    from etabs.lector_api22 import leer as leer_api

    try:
        lectura = leer_api(req.ruta_edb, req.casos)
    except PermissionError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except (ValueError, FileNotFoundError) as exc:
        raise _422(exc) from exc
    return {"lectura": a_json(lectura), "resumen": lectura.resumen(),
            "propuesta": correspondencia.proponer(lectura)}


class LecturaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lectura: dict


@router.post("/correspondencia/propuesta")
def propuesta(req: LecturaEntrada) -> dict:
    return correspondencia.proponer(desde_json(req.lectura))


class VistaEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    lectura: dict
    correspondencia: correspondencia.Correspondencia


def _vista(req: VistaEntrada) -> dict:
    try:
        p = modelo.abrir(req.proyecto)
        lectura = desde_json(req.lectura)
        errores = correspondencia.validar(lectura, req.correspondencia)
        if errores:
            raise ValueError(" ".join(errores))
        return asignacion.vista_previa(p, lectura, req.correspondencia)
    except PermissionError as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


@router.post("/vista-previa")
def vista_previa(req: VistaEntrada) -> dict:
    """Qué cargas recibiría cada elemento: «nuevo», «actualiza» o «sin apoyo». No cambia nada."""
    return _vista(req)


class AplicarEntrada(VistaEntrada):
    elementos: list[str] | None = Field(default=None, description="Los aceptados; sin indicar, todos los que tienen cargas.")


@router.post("/aplicar")
def aplicar(req: AplicarEntrada) -> dict:
    """Escribe las cargas aceptadas en el proyecto y regenera las peticiones de sus grupos."""
    vista = _vista(req)
    try:
        return asignacion.aplicar(req.proyecto, vista, req.elementos)
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc
