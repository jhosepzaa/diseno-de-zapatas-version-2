"""Rutas aditivas del agente de proyecto (C3). El agente se activa A PROPÓSITO: crear una sesión
es activarlo, y la respuesta de `/estado` dice qué sale de la máquina.

Las sesiones viven en la memoria del servidor local. Responder una tarjeta es la acción del
proyectista; el agente no tiene ninguna ruta para aplicarla.
"""

from __future__ import annotations

import secrets
from contextlib import contextmanager
from threading import Lock

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from agente import config
from agente.sesion import Sesion, ProyectoDesactualizado

router = APIRouter(prefix="/api/planta/agente", tags=["Planta · agente"])
_SESIONES: dict[str, Sesion] = {}
_CANDADOS: dict[str, Lock] = {}


def _sesion(sid: str) -> Sesion:
    if sid not in _SESIONES:
        raise HTTPException(404, detail=f"No hay sesión «{sid}» del agente.")
    return _SESIONES[sid]


@contextmanager
def _operacion(sid: str, revision: str | None):
    s = _sesion(sid)
    candado = _CANDADOS.setdefault(sid, Lock())
    if not candado.acquire(blocking=False):
        raise HTTPException(409, detail="La sesión está ocupada. Espere a que termine la operación.")
    try:
        if revision is not None and revision != s.revision_proyecto:
            raise HTTPException(409, detail="El proyecto de la sesión cambió. Sincronice antes de continuar.")
        yield s
    finally:
        candado.release()


@router.get("/estado")
def estado() -> dict:
    try:
        cfg = config.leer()
    except ValueError as exc:
        raise HTTPException(500, detail=str(exc)) from exc
    return {"disponible": config.hay_credenciales(), "modelo": cfg.modelo, "esfuerzo": cfg.esfuerzo,
            "respaldo_ante_rechazo": cfg.respaldo, "privacidad": config.PRIVACIDAD,
            "sin_agente": "Sin clave o sin conexión, el programa sigue completo en modo manual."}


class EntradaRevision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    revision: str | None = None


class NuevaSesion(EntradaRevision):
    proyecto: dict


@router.post("/sesion")
def nueva_sesion(req: NuevaSesion) -> dict:
    try:
        s = Sesion(req.proyecto)
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    sid = secrets.token_hex(8)
    _SESIONES[sid] = s
    return {"sesion": sid, "privacidad": config.PRIVACIDAD, "revision": s.revision_proyecto}


class Mensaje(EntradaRevision):
    texto: str = Field(min_length=1)


@router.post("/{sid}/mensaje")
def mensaje(sid: str, req: Mensaje) -> dict:
    """Los fallos del proveedor vuelven como respuesta explicada, con motivo_fin/error_api."""
    from agente.bucle import conversar

    _sesion(sid)
    if not config.hay_credenciales():
        raise HTTPException(409, detail="No hay clave de API en el servidor (ANTHROPIC_API_KEY): el agente no está "
                                        "disponible. El programa sigue completo en modo manual.")
    with _operacion(sid, req.revision) as s:
        salida = conversar(s, req.texto)
        salida["proyecto"] = s.proyecto
        salida["revision"] = s.revision_proyecto
    return salida


@router.get("/{sid}/en-curso")
def en_curso(sid: str) -> dict:
    """La herramienta que el agente está usando ahora: el indicador del panel."""
    return {"herramienta": _sesion(sid).en_curso}


@router.get("/{sid}/tarjetas")
def tarjetas(sid: str) -> list[dict]:
    return [t.a_json() for t in _sesion(sid).tarjetas.values()]


class Respuesta(EntradaRevision):
    aceptar: bool


@router.post("/{sid}/tarjetas/{tid}")
def responder(sid: str, tid: str, req: Respuesta) -> dict:
    """Aceptar o Rechazar: lo hace el proyectista. Devuelve el proyecto, con el registro."""
    try:
        with _operacion(sid, req.revision) as s:
            proyecto = s.responder_tarjeta(tid, req.aceptar)
            return {"proyecto": proyecto, "tarjeta": s.tarjetas[tid].a_json(), "revision": s.revision_proyecto}
    except ProyectoDesactualizado as exc:
        raise HTTPException(409, detail=str(exc)) from exc
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc


@router.put("/{sid}/proyecto")
def actualizar_proyecto(sid: str, req: NuevaSesion) -> dict:
    """La interfaz manda el proyecto cuando el proyectista lo edita a mano."""
    try:
        with _operacion(sid, req.revision) as s:
            anterior = s.revision_proyecto
            s.proyecto = Sesion(req.proyecto).proyecto
            if anterior != s.revision_proyecto:
                s.evaluaciones.clear()
            return {"proyecto": s.proyecto, "revision": s.revision_proyecto}
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, detail=str(exc)) from exc
