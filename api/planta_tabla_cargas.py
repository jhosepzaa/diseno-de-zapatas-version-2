"""M9 (2026-11-23): tabla de cargas por columna al proyecto. Ruta aditiva; no calcula: lee y valida
(`planta/tabla_cargas.py`) y devuelve las cargas por tipo que la pantalla muestra antes de aplicarlas."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict

from planta import modelo
from planta.tabla_cargas import TablaInvalida, leer

router = APIRouter(prefix="/api/planta", tags=["Planta"])


class TablaCargasEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    texto: str
    elementos: list[modelo.Elemento]
    sismo_resistencia_confirmado: bool = False


@router.post("/tabla-cargas")
def tabla_cargas(req: TablaCargasEntrada):
    try:
        salida = leer(req.texto, [e.id for e in req.elementos], req.sismo_resistencia_confirmado)
    except TablaInvalida as exc:
        raise HTTPException(422, str(exc)) from None
    # Cada elemento resultante debe seguir siendo válido con sus cargas nuevas.
    por_id = {e.id: e for e in req.elementos}
    for fila in salida["elementos"]:
        datos = por_id[fila["id"]].model_dump(mode="json")
        datos["cargas"] = fila["cargas"]
        modelo.Elemento.model_validate(datos)
    return salida
