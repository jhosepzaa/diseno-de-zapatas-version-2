"""Rutas de la pantalla «Proyecto en planta» de la pestaña 03 (fase 8, 2026-10-31).

Son de la sesión principal y envuelven, sin reescribirlas, las herramientas de planta de la
sesión de planta (`planta/`, C2):
- `comparador.disenar_planta` y `comparador.comparar`;
- `candidatas.listar`;
- la derivación de la petición de un grupo (`evaluacion.base_de`, `ordenar_miembros` y
  `derivacion.peticion_efectiva`), la misma que usa el agente al aceptar «crear grupo».

Lo que añaden es lo que la pantalla necesita y la planta no da:
1. **Regenerar antes de usar.** El borrador se edita en las pestañas 01 y 02, y la petición
   guardada de un grupo deja de casar con sus elementos (la planta da 422). Cada ruta
   reescribe primero lo derivado (`unidades.regenerar_peticiones`) y devuelve el proyecto
   regenerado.
2. **Las piezas en 3D** de cada cimentación diseñada: la huella de la planta con su cota de
   fondo y de cara superior, desde el peralte de la alternativa del motor y la Df del
   proyecto. Es geometría de presentación: ningún número de ingeniería se calcula aquí.

No calculan ingeniería ni cambian ningún estado.
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from engine.units.unit_registry import to_si
from planta import candidatas, comparador, derivacion, modelo, motor, unidades, verificaciones
from planta.evaluacion import Evaluacion, base_de, evaluar, ordenar_miembros

router = APIRouter(prefix="/api/proyecto-planta", tags=["Proyecto en planta · pantalla"])

# Altura de presentación de las columnas sobre el nivel del terreno en la escena 3D. Es solo
# dibujo: el motor no modela la columna por encima de la zapata.
ALTURA_COLUMNA_ESCENA_M = 0.6


def _422(exc: Exception) -> HTTPException:
    if isinstance(exc, ValidationError):
        return HTTPException(422, detail=exc.errors(include_context=False, include_input=False, include_url=False))
    return HTTPException(422, detail=str(exc))


def _regenerado(datos: dict) -> tuple[dict, modelo.Proyecto]:
    """El proyecto con las peticiones de sus grupos reescritas desde los elementos y el lote."""
    try:
        nuevo = unidades.regenerar_peticiones(datos) if datos.get("grupos") else modelo.guardar(modelo.abrir(datos))
        return nuevo, modelo.abrir(nuevo)
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


# --------------------------------------------------------------------- crear un grupo


# Nombre en pantalla de las rutas del contrato que suelen faltar en los datos de grupo.
_NOMBRES = {
    "analysis_model": "modelo de análisis",
    "couple_transfer_mode": "reparto del par",
    "beam": "viga de conexión",
    "beam.support_mode": "apoyo de la viga",
    "beam.self_weight_mode": "peso propio de la viga",
    "beam.soffit_above_base_m": "z_b de la viga",
    "search": "búsqueda",
    "top_cover": "recubrimiento de la cara superior",
}


def _legible(falta: str) -> str:
    """«analysis_model: Field required» → «modelo de análisis (analysis_model)»."""
    ruta, _, motivo = falta.partition(": ")
    nombre = _NOMBRES.get(ruta)
    if nombre and motivo == "Field required":
        return f"{nombre} ({ruta})"
    return f"{nombre} ({ruta}): {motivo}" if nombre else falta


class CrearGrupo(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    tipologia: Literal["aislada", "combinada", "conectada"]
    miembros: list[str] = Field(min_length=1)
    origen: Literal["proyectista", "regla"] = "proyectista"
    regla: Literal["R1", "R2", "R3"] | None = None
    justificacion: str = ""


@router.post("/grupos/crear")
def crear_grupo(req: CrearGrupo) -> dict:
    """Añade un grupo PENDIENTE de aprobación. La petición se deriva de los elementos, del lote
    y de la plantilla de su tipología; si a la plantilla le falta algo, 422 con la lista."""
    datos, p = _regenerado(req.proyecto)
    no_existen = [m for m in req.miembros if m not in {e.id for e in p.elementos}]
    if no_existen:
        raise HTTPException(422, detail=f"No existen en el proyecto: {no_existen}.")
    placas = [m for m in req.miembros if p.elemento(m).fuera_de_alcance]
    if placas:
        raise HTTPException(422, detail=(
            f"{placas}: las placas están fuera de alcance (DI-3); se dibujan y se leen sus cargas, "
            "pero no se diseña su cimentación."))
    ocupados = {m: g.id for g in p.grupos if g.aprobacion.estado != "rechazado" for m in g.miembros}
    repetidos = {m: ocupados[m] for m in req.miembros if m in ocupados}
    if repetidos:
        detalle = ", ".join(f"{m} en {g}" for m, g in repetidos.items())
        raise HTTPException(422, detail=f"Ya tienen grupo: {detalle}. Quite o rechace ese grupo primero.")

    base = base_de(p, req.tipologia, req.miembros)
    miembros = ordenar_miembros(p, req.tipologia, req.miembros, base)
    try:
        peticion = derivacion.peticion_efectiva(p, req.tipologia, miembros, base)
    except derivacion.DerivacionImposible as exc:
        raise HTTPException(422, detail=f"Fuera del alcance de esta versión: {exc}") from exc
    _, faltan = motor.validar_peticion(req.tipologia, peticion)
    if faltan:
        raise HTTPException(422, detail=(
            f"Faltan datos de grupo de la {req.tipologia} (pestaña 03 › Datos de grupo): "
            + "; ".join(_legible(f) for f in faltan) + "."))

    usados = {g.id for g in p.grupos}
    gid = next(f"G{n}" for n in range(1, 100_000) if f"G{n}" not in usados)
    nuevo = copy.deepcopy(datos)
    nuevo.setdefault("grupos", []).append({
        "id": gid, "tipologia": req.tipologia, "miembros": miembros,
        "propuesta": {"origen": req.origen, "regla": req.regla, "justificacion": req.justificacion,
                      "propuesto_en": _ahora()},
        "aprobacion": {"estado": "pendiente"},
        "peticion": peticion,
    })
    try:
        return {"proyecto": modelo.guardar(modelo.abrir(nuevo)), "grupo": gid}
    except (ValidationError, ValueError) as exc:
        raise _422(exc) from exc


# --------------------------------------------------------------------- diseñar la planta


def _m(proyecto, valor: float | None) -> float:
    return 0.0 if valor is None else to_si(valor, "length", proyecto.unidades.length)


def piezas_3d(proyecto, ev: Evaluacion) -> list[dict]:
    """Huellas de la cimentación elegida con sus cotas (SI, z = 0 en el terreno, hacia arriba).

    - Zapatas: fondo en −Df y cara superior en −Df + h, con el h de la alternativa del motor.
    - Viga de la conectada: fondo en −Df + z_b (0 si no se declara) y canto el de la viga.
    - Columnas: su sección, desde la cara superior de su zapata hasta un poco por encima del
      terreno (`ALTURA_COLUMNA_ESCENA_M`, solo dibujo)."""
    if ev.elegida is None:
        return []
    fila = ev.elegida.fila
    Df = _m(proyecto, proyecto.terreno.suelo.Df_m)
    peralte = {
        "zapata": fila.get("h_m"),
        "zapata_exterior": fila.get("exterior_h_m"),
        "zapata_interior": fila.get("interior_h_m"),
    }
    piezas = []
    for h in ev.huellas:
        if h.pieza == "viga":
            viga = (ev.peticion or {}).get("beam") or {}
            z_inf = -Df + _m(proyecto, viga.get("soffit_above_base_m"))
            piezas.append({"pieza": "viga", "vertices_m": h.vertices, "z_inf_m": z_inf,
                           "z_sup_m": z_inf + _m(proyecto, viga.get("h_m"))})
        else:
            piezas.append({"pieza": h.pieza, "vertices_m": h.vertices, "z_inf_m": -Df,
                           "z_sup_m": -Df + float(peralte[h.pieza])})
    for i, m in enumerate(ev.miembros):
        if ev.tipologia == "conectada":
            pieza = "zapata_exterior" if i == 0 else "zapata_interior"
        else:
            pieza = "zapata"
        tope = next(p["z_sup_m"] for p in piezas if p["pieza"] == pieza)
        for seccion in verificaciones.secciones_si(proyecto, proyecto.elemento(m)):
            piezas.append({"pieza": "columna", "elemento": m, "vertices_m": seccion,
                           "z_inf_m": tope, "z_sup_m": ALTURA_COLUMNA_ESCENA_M})
    return piezas


class ConProyecto(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict


@router.post("/disenar")
def disenar(req: ConProyecto) -> dict:
    """Diseño por lotes de los grupos aprobados (`comparador.disenar_planta`), con el proyecto
    regenerado y las piezas 3D de cada cimentación elegida."""
    datos, p = _regenerado(req.proyecto)
    registro: dict[str, Evaluacion] = {}
    salida = comparador.disenar_planta(p, None, registro)
    salida["piezas"] = {clave: piezas_3d(p, ev) for clave, ev in registro.items()}
    salida["proyecto"] = datos
    return salida


class GrupoDePrueba(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tipologia: Literal["aislada", "combinada", "conectada"]
    miembros: list[str] = Field(min_length=1)


class Comparar(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    opciones: list[list[GrupoDePrueba]] = Field(min_length=1)


@router.post("/comparar")
def comparar(req: Comparar) -> dict:
    """Las opciones de agrupación, diseñadas sin guardar nada (`comparador.comparar`)."""
    _, p = _regenerado(req.proyecto)
    return comparador.comparar(p, [[g.model_dump() for g in o] for o in req.opciones])


@router.post("/candidatas")
def listar_candidatas(req: ConProyecto) -> dict[str, Any]:
    """Reglas R1–R3 sobre la aislada de cada columna (`candidatas.listar`). Solo proponen."""
    _, p = _regenerado(req.proyecto)
    aisladas = {e.id: evaluar(p, e.id, "aislada", [e.id]) for e in p.elementos if not e.fuera_de_alcance}
    return candidatas.listar(p, aisladas)


__all__ = ["router", "piezas_3d", "ALTURA_COLUMNA_ESCENA_M"]
