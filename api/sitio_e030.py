"""Parámetros de sitio de E.030 (2026) para la pestaña Terreno (fase 4). No calcula: traduce
el contrato y llama a `engine.codes.peru.e030_site` y a la condición única de E.030 art. 65.1
(`engine.beam.connecting_beam.SeismicContext`). Solo informa (DI-6)."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from engine.beam.connecting_beam import SeismicContext
from engine.codes.peru import e030_site
from engine.units.unit_registry import KIND_TABLES, pressure_to_kPa

router = APIRouter(prefix="/api/e030", tags=["E.030 · sitio"])


class SitioRequest(BaseModel):
    zona: Literal[1, 2, 3, 4]
    perfil: Literal["S0", "S1", "S2", "S3", "S4"]
    # m/s siempre: no es una unidad que el proyectista elija (CLAUDE.md §9 bis).
    vs30_m_s: float | None = Field(default=None, gt=0)
    # qadm del proyecto, en la unidad de presión del proyecto, para E.030 art. 65.1. Opcional:
    # sin ella el aviso solo mira perfil y zona, y lo dice.
    qadm: float | None = Field(default=None, gt=0)
    unidad_presion: str = "kPa"


class Art651(BaseModel):
    aplica: bool
    motivo: str
    referencia: str = "E.030 (2026) art. 65.1"
    efecto: str = "Solo informa: no cambia el estado del proyecto ni de ninguna cimentación (DI-6)."


class SitioResponse(BaseModel):
    zona: int
    perfil: str
    Z: float
    S: float | None
    TP_s: float
    TL_s: float
    vs30_m_s: float | None
    origen: str
    nota: str
    referencias: list[str]
    art_65_1: Art651


@router.get("/tablas")
def tablas() -> dict:
    """Las Tablas Nº 1, N° 3, N° 4 y N° 5 tal como las imprime la norma."""
    return e030_site.tablas()


@router.post("/sitio", response_model=SitioResponse)
def sitio(req: SitioRequest) -> SitioResponse:
    if req.unidad_presion not in KIND_TABLES["pressure"]:
        raise HTTPException(422, detail=f"Unidad de presión «{req.unidad_presion}» desconocida.")
    try:
        p = e030_site.parametros_sitio(req.zona, req.perfil, req.vs30_m_s)
    except ValueError as exc:
        raise HTTPException(422, detail=str(exc)) from exc
    qadm_kPa = None if req.qadm is None else pressure_to_kPa(req.qadm, req.unidad_presion)
    aplica, motivo = SeismicContext(
        soil_profile=req.perfil, seismic_zone=req.zona, qadm_kPa=qadm_kPa
    ).triggers_e030_65_1()
    if req.qadm is None and not aplica:
        motivo += " No se declaró qadm, así que no se evaluó el criterio de 0,10 MPa."
    return SitioResponse(
        zona=p.zona, perfil=p.perfil, Z=p.Z, S=p.S, TP_s=p.TP_s, TL_s=p.TL_s,
        vs30_m_s=p.vs30_m_s, origen=p.origen, nota=p.nota, referencias=list(p.referencias),
        art_65_1=Art651(aplica=aplica, motivo=motivo),
    )
