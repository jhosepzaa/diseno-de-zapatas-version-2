"""Rutas aditivas del proyecto en planta (C0, C2). No calculan ingeniería: validan y migran
contratos, aplican la geometría del lote y llaman al motor con sus endpoints de hoy."""

from __future__ import annotations

from typing import Any, Literal

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from planta import candidatas, comparador, geometria, herramientas, modelo, unidades
from planta.evaluacion import evaluar
from planta.lindero_modelo import CorrespondenciaCAD, DocumentoLindero

router = APIRouter(prefix="/api/planta", tags=["Planta"])


class RevisionLinderoEntrada(BaseModel):
    model_config = ConfigDict(extra='forbid')
    documento: DocumentoLindero
    lote_actual: list[modelo.Vertice] = Field(default_factory=list)
    elementos: list[dict] = Field(default_factory=list)
    unidades: modelo.UnitsInput


class AplicarLinderoEntrada(RevisionLinderoEntrada):
    aceptar: Literal[True]


class EstimarAlineacionEntrada(BaseModel):
    model_config = ConfigDict(extra='forbid')
    referencias: list[CorrespondenciaCAD] = Field(min_length=2)


class BarrasVistaEntrada(BaseModel):
    model_config = ConfigDict(extra='forbid')
    elementos: list[modelo.Elemento]


class BarrasDeclararEntrada(BarrasVistaEntrada):
    ids: list[str] | None = None
    todos: bool = False
    barra: str | None = None
    gancho: bool | None = None
    aceptar: Literal[True]


@router.post('/barras/vista')
def vista_barras(req: BarrasVistaEntrada):
    from planta.barras import efectivos
    return {'elementos':[efectivos(e) for e in req.elementos]}


@router.post('/barras/declarar')
def declarar_barras(req: BarrasDeclararEntrada):
    from datetime import datetime, timezone
    from uuid import uuid4
    from planta.barras import declarar
    try:
        elementos=declarar([e.model_dump(mode='json') for e in req.elementos],req.ids,req.todos,req.barra,req.gancho)
        ahora=datetime.now(timezone.utc)
        registro=modelo.EntradaRegistro(id='barras.'+uuid4().hex,fecha=ahora,autor='proyectista',
            accion='declarar_barras',resumen='Declaración explícita de barra vertical o gancho.',
            justificacion=f'Elementos={req.ids if not req.todos else "todos"}; barra={req.barra}; gancho={req.gancho}. Se conservan los campos no declarados.',
            respuesta='aceptada',respondida_en=ahora)
        return {'elementos':elementos,'entrada_registro':registro.model_dump(mode='json')}
    except (ValueError, ValidationError) as exc:
        raise _422(exc) from exc


@router.post('/lindero/estimar-alineacion')
def estimar_alineacion(req: EstimarAlineacionEntrada) -> dict:
    from planta.alineacion import diagnostico, estimar
    try:
        a = estimar(req.referencias)
        return {'alineacion': a.model_dump(mode='json'), 'ajuste': diagnostico(a)}
    except (ValueError, OverflowError) as exc:
        raise _422(exc) from exc


@router.post('/lindero/vista-previa')
def vista_lindero(req: RevisionLinderoEntrada) -> dict:
    from planta.linderos import vista_previa
    try:
        return vista_previa(req.documento, req.lote_actual, req.elementos, req.unidades.length)
    except (ValueError, ValidationError, OverflowError) as exc:
        raise _422(exc) from exc


@router.post('/lindero/aplicar')
def aplicar_lindero(req: AplicarLinderoEntrada) -> dict:
    from planta.linderos import aplicar
    return aplicar(vista_lindero(req))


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


class VerificarEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lote: list[modelo.Vertice] | None = None
    elementos: list[dict]
    unidades: dict | None = None


@router.post("/elementos/verificar")
def verificar_elementos(req: VerificarEntrada) -> dict:
    """Consulta de EDICIÓN (pestaña 02): ¿cada elemento cae en el lote?, ¿con quién se superpone?

    No es la validación del archivo: acepta elementos sin cargas y un lote incompleto o que aún
    no es simple, sin 422. `dentro_del_lote` es null mientras no hay un lote simple. Un elemento
    que todavía no es válido (sección a medio escribir) se informa con `error` y no entra en las
    superposiciones. Misma geometría que valida el archivo (`planta/geometria.py`); las
    coordenadas van todas en la misma unidad, y el resultado no depende de cuál sea."""
    lote = None
    if req.lote is not None and len(req.lote) >= 3:
        puntos = [(v.x_m, v.y_m) for v in req.lote]
        if not geometria.defectos_de_poligono(puntos):
            lote = puntos
    validos, salida = [], []
    for crudo in req.elementos:
        id_ = str(crudo.get("id", "")) if isinstance(crudo, dict) else ""
        try:
            e = modelo.Elemento.model_validate(crudo)
        except (ValidationError, ValueError) as exc:
            mensaje = exc.errors(include_url=False, include_context=False, include_input=False)                 if isinstance(exc, ValidationError) else str(exc)
            salida.append({"id": id_, "dentro_del_lote": None, "superpuesto_con": [], "error": str(mensaje)})
            continue
        validos.append(e)
        dentro = None if lote is None else all(geometria.convexo_dentro_de_poligono(h, lote) for h in e.huellas())
        if lote is not None and e.tipo == 'apoyo_sin_seccion':
            dentro=geometria.punto_en_poligono((e.x_m,e.y_m),lote)
        salida.append({"id": e.id, "dentro_del_lote": dentro, "superpuesto_con": []})
    por_id = {f["id"]: f for f in salida if "error" not in f}
    for i, a in enumerate(validos):
        for b in validos[i + 1:]:
            if any(geometria.convexos_se_superponen(ha, hb) for ha in a.huellas() for hb in b.huellas()):
                por_id[a.id]["superpuesto_con"].append(b.id)
                por_id[b.id]["superpuesto_con"].append(a.id)
    return {"elementos": salida}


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


class GrupoManualEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    accion: Literal["crear", "aprobar", "retirar", "eliminar", "editar", "elegir"]
    id: str = Field(min_length=1)
    tipologia: Literal["aislada", "combinada", "conectada"] | None = None
    miembros: list[str] | None = None
    peticion: dict | None = None
    alternativa: str | None = None
    regla: Literal["R1", "R2", "R3"] | None = None
    motivo: str = ""


@router.post("/grupos/manual")
def grupo_manual(req: GrupoManualEntrada) -> dict:
    from planta.manual import grupo

    if req.accion == "crear" and (req.tipologia is None or not req.miembros):
        raise HTTPException(422, detail="Crear un grupo requiere tipología y miembros.")
    try:
        return grupo(req.proyecto, req.accion, req.id, req.tipologia, req.miembros,
                     req.peticion, req.alternativa, req.regla, req.motivo)
    except (ValidationError, ValueError, KeyError) as exc:
        raise _422(exc) from exc
