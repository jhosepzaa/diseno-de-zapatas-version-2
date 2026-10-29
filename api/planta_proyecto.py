"""Rutas aditivas del proyecto en planta (C0). No calculan: validan y migran contratos."""

from __future__ import annotations

from fastapi import APIRouter, Body, HTTPException
from pydantic import ValidationError

from planta import herramientas, modelo

router = APIRouter(prefix="/api/planta", tags=["Planta"])


def _422(exc: Exception) -> HTTPException:
    if isinstance(exc, ValidationError):
        return HTTPException(422, detail=exc.errors(include_context=False, include_input=False, include_url=False))
    return HTTPException(422, detail=str(exc))


@router.get("/proyecto/esquema")
def esquema_proyecto() -> dict:
    """JSON Schema del archivo de proyecto v2. Lo consumen las pestañas Terreno y Columnas."""
    return modelo.Proyecto.model_json_schema()


@router.post("/proyecto/abrir")
def abrir_proyecto(archivo: dict = Body(...)) -> dict:
    """Valida un archivo v2, o migra un v1 a un proyecto de un grupo. Devuelve el v2.

    422 si el lote no es simple, si un elemento sale del lote o se superpone a otro, si
    un grupo no casa con su petición o si su petición declara otro suelo (DI-1)."""
    try:
        return modelo.guardar(modelo.abrir(archivo))
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


@router.get("/herramientas")
def herramientas_del_agente() -> list[dict]:
    """Las ocho herramientas del agente, en el formato de la API de Anthropic."""
    return herramientas.definiciones_para_anthropic()
