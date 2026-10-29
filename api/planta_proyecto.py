"""Rutas aditivas del proyecto en planta (C0, C2). No calculan ingeniería: validan y migran
contratos, aplican la geometría del lote y llaman al motor con sus endpoints de hoy."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from planta import candidatas, comparador, geometria, herramientas, modelo, unidades
from planta.evaluacion import evaluar

router = APIRouter(prefix="/api/planta", tags=["Planta"])


def _422(exc: Exception) -> HTTPException:
    if isinstance(exc, ValidationError):
        return HTTPException(422, detail=exc.errors(include_context=False, include_input=False, include_url=False))
    return HTTPException(422, detail=str(exc))


def _proyecto(datos: dict) -> modelo.Proyecto:
    try:
        return modelo.abrir(datos)
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


@router.get("/proyecto/esquema")
def esquema_proyecto() -> dict:
    """JSON Schema del archivo de proyecto v2. Lo consumen las pestañas Terreno y Columnas."""
    return modelo.Proyecto.model_json_schema()


@router.post("/proyecto/abrir")
def abrir_proyecto(archivo: dict = Body(...)) -> dict:
    """Valida un archivo v2, o migra un v1 a un proyecto de un grupo. Devuelve el v2.

    422 si el lote no es simple, si un elemento sale del lote o se superpone a otro, si
    un grupo no casa con su petición, con sus elementos o con el lote, o si su petición
    declara otro suelo (DI-1)."""
    return modelo.guardar(_proyecto(archivo))


@router.post("/proyecto/regenerar")
def regenerar(archivo: dict = Body(...)) -> dict:
    """Reescribe en la petición de cada grupo lo que sale de sus elementos y del lote."""
    try:
        return unidades.regenerar_peticiones(archivo)
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


class UnidadesProyecto(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    unidades: dict


@router.post("/proyecto/unidades")
def unidades_proyecto(req: UnidadesProyecto) -> dict:
    """El proyecto v2 entero en otras unidades. El valor físico no cambia (§9 bis)."""
    try:
        return unidades.reescribir(req.proyecto, req.unidades)
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


class LoteEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vertices: list[modelo.Vertice]


@router.post("/lote")
def lote(req: LoteEntrada) -> dict:
    """¿Es simple el polígono? Área y perímetro, en la unidad de los vértices."""
    puntos = [(v.x_m, v.y_m) for v in req.vertices]
    defectos = geometria.defectos_de_poligono(puntos)
    return {
        "simple": not defectos,
        "defectos": defectos,
        "area": abs(geometria.area_firmada(puntos)) if len(puntos) >= 3 else 0.0,
        "perimetro": geometria.perimetro(puntos) if len(puntos) >= 2 else 0.0,
    }


class GrupoDePrueba(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipologia: Literal["aislada", "combinada", "conectada"]
    miembros: list[str] = Field(min_length=1)


class CompararEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    opciones: list[list[GrupoDePrueba]] = Field(min_length=1)


@router.post("/comparar")
def comparar(req: CompararEntrada) -> dict:
    """Diseña cada opción con el motor, sin guardar nada, y aplica contención e interferencias."""
    p = _proyecto(req.proyecto)
    return comparador.comparar(p, [[g.model_dump() for g in o] for o in req.opciones])


class DisenarEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    grupos: list[str] | None = None


@router.post("/disenar")
def disenar(req: DisenarEntrada) -> dict:
    """Diseño por lotes de los grupos APROBADOS y estado del proyecto."""
    return comparador.disenar_planta(_proyecto(req.proyecto), req.grupos)


@router.post("/candidatas")
def listar_candidatas(archivo: dict = Body(...)) -> dict[str, Any]:
    """Diseña la aislada de cada columna y aplica las reglas R1–R3. Solo propone."""
    p = _proyecto(archivo)
    aisladas = {e.id: evaluar(p, e.id, "aislada", [e.id]) for e in p.elementos if not e.fuera_de_alcance}
    return candidatas.listar(p, aisladas)


@router.get("/herramientas")
def herramientas_del_agente() -> list[dict]:
    """Las ocho herramientas del agente, en el formato de la API de Anthropic."""
    return herramientas.definiciones_para_anthropic()
