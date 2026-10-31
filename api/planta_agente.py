"""Rutas aditivas del agente de proyecto (C3). El agente se activa A PROPÓSITO: crear una sesión
es activarlo, y la respuesta de `/estado` dice qué sale de la máquina.

Las sesiones viven en la memoria del servidor local. Responder una tarjeta es la acción del
proyectista; el agente no tiene ninguna ruta para aplicarla.
"""

from __future__ import annotations

import secrets

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from agente import config
from agente.sesion import Sesion

router = APIRouter(prefix="/api/planta/agente", tags=["Planta · agente"])
_SESIONES: dict[str, Sesion] = {}


def _sesion(sid: str) -> Sesion:
    if sid not in _SESIONES:
        raise HTTPException(404, detail=f"No hay sesión «{sid}» del agente.")
    return _SESIONES[sid]


@router.get("/estado")
def estado() -> dict:
    try:
        cfg = config.leer()
    except ValueError as exc:
        raise HTTPException(500, detail=str(exc)) from exc
    return {"disponible": config.hay_credenciales(), "modelo": cfg.modelo, "esfuerzo": cfg.esfuerzo,
            "respaldo_ante_rechazo": cfg.respaldo, "privacidad": config.PRIVACIDAD,
            "sin_agente": "Sin clave o sin conexión, el programa sigue completo en modo manual."}


class NuevaSesion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict


@router.post("/sesion")
def nueva_sesion(req: NuevaSesion) -> dict:
    try:
        s = Sesion(req.proyecto)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    sid = secrets.token_hex(8)
    _SESIONES[sid] = s
    return {"sesion": sid, "privacidad": config.PRIVACIDAD}


class Mensaje(BaseModel):
    model_config = ConfigDict(extra="forbid")
    texto: str = Field(min_length=1)


@router.post("/{sid}/mensaje")
def mensaje(sid: str, req: Mensaje) -> dict:
    from agente.bucle import conversar

    s = _sesion(sid)
    if not config.hay_credenciales():
        raise HTTPException(409, detail="No hay clave de API en el servidor (ANTHROPIC_API_KEY): el agente no está "
                                        "disponible. El programa sigue completo en modo manual.")
    salida = conversar(s, req.texto)
    salida["proyecto"] = s.proyecto
    return salida


@router.get("/{sid}/en-curso")
def en_curso(sid: str) -> dict:
    """La herramienta que el agente está usando ahora: el indicador del panel."""
    return {"herramienta": _sesion(sid).en_curso}


@router.get("/{sid}/tarjetas")
def tarjetas(sid: str) -> list[dict]:
    return [t.a_json() for t in _sesion(sid).tarjetas.values()]


class Respuesta(BaseModel):
    model_config = ConfigDict(extra="forbid")
    aceptar: bool


@router.post("/{sid}/tarjetas/{tid}")
def responder(sid: str, tid: str, req: Respuesta) -> dict:
    """Aceptar o Rechazar: lo hace el proyectista. Devuelve el proyecto, con el registro."""
    s = _sesion(sid)
    try:
        return {"proyecto": s.responder_tarjeta(tid, req.aceptar), "tarjeta": s.tarjetas[tid].a_json()}
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc


@router.put("/{sid}/proyecto")
def actualizar_proyecto(sid: str, req: NuevaSesion) -> dict:
    """La interfaz manda el proyecto cuando el proyectista lo edita a mano."""
    s = _sesion(sid)
    try:
        s.proyecto = Sesion(req.proyecto).proyecto
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    return {"proyecto": s.proyecto}
