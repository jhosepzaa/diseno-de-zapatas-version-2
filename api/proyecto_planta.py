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
3. **Por qué el motor no aceptó nada** (F11-4, 2026-11-03): el reparto de los rechazos que ya
   entrega la respuesta de cada tipología, con un ejemplo por motivo (`rechazos_del_motor`).

No calculan ingeniería ni cambian ningún estado.
"""

from __future__ import annotations

import copy
from datetime import datetime, timezone
from typing import Any, Literal

from fastapi import APIRouter, Body, HTTPException
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from api.unit_fields import PROJECT_UNIT_FIELDS, UNIT_FIELDS, fill_unit_defaults
from engine.units.unit_registry import convert_for_display, to_si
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


# --------------------------------------------------------------------- valores por defecto
#
# DEFECTO CORREGIDO (2026-11-02). Los contratos de la API tienen valores por defecto escritos en
# SI —24 kN/m³ para el concreto, pasos de búsqueda de 0,1 m…—, pero cada número de una petición
# se lee en las unidades que declara. Un proyecto en tonf/m³ que no declaraba el peso del
# concreto lo tomaba como 24 tonf/m³: diez veces más pesado. En el diseño individual no pasaba
# porque la pantalla envía siempre el valor; en el proyecto en planta, sí.
#
# Antes de derivar nada, cada campo con unidad que el proyecto, una plantilla o la petición de
# un grupo NO declaran recibe su valor por defecto CONVERTIDO a las unidades del proyecto: el
# mismo valor físico que el programa quiso siempre (§9 bis). Lo que el proyectista declaró no se
# toca, y las secciones de las columnas no entran porque salen siempre de los elementos.
# Desde el 2026-11-03 la API general hace lo mismo al validar cada petición; aquí se sigue
# haciendo para que las plantillas y el archivo guarden el valor en las unidades del proyecto.
# Una sola implementación: `api.unit_fields.fill_unit_defaults`.

def con_defectos_en_unidades(datos: dict) -> dict:
    """El proyecto con los valores por defecto de los campos con unidad en sus unidades."""
    from api import schemas

    salida = copy.deepcopy(datos)
    try:
        unidades = modelo.UnitsInput.model_validate(salida.get("unidades") or {}).model_dump()
    except ValidationError:
        return salida
    fill_unit_defaults(salida, modelo.Proyecto, PROJECT_UNIT_FIELDS, unidades)
    dto = {"aislada": ("DesignRequest", schemas.DesignRequest, ("column.",)),
           "combinada": ("CombinedDesignRequest", schemas.CombinedDesignRequest, ("columns",)),
           "conectada": ("ConnectedDesignRequest", schemas.ConnectedDesignRequest,
                         ("exterior.bx", "exterior.by", "interior.bx", "interior.by"))}
    for tipologia, (nombre, modelo_dto, derivadas) in dto.items():
        peticiones = [g["peticion"] for g in salida.get("grupos") or []
                      if g.get("tipologia") == tipologia and isinstance(g.get("peticion"), dict)]
        if isinstance((salida.get("plantillas") or {}).get(tipologia), dict):
            peticiones.append(salida["plantillas"][tipologia])
        for peticion in peticiones:
            if tipologia == "combinada":
                _posicion_de_la_combinada(peticion)
            fill_unit_defaults(peticion, modelo_dto, UNIT_FIELDS[nombre], unidades, derivadas)
    return salida


def _posicion_de_la_combinada(peticion: dict) -> None:
    """En la planta, la posición de la combinada la elige el programa salvo que se declare
    (decisión del proyectista, 2026-11-03). El 0,25 m del contrato fija el borde inicial a esa
    distancia del eje de la primera columna: la zapata no podía crecer hacia atrás y crecía de
    lado (2,60 × 7,25 m en `P2_tres_tipologias_si`). Con None el motor centra la resultante de la
    combinación permanente y recorta contra los linderos, como en el diseño individual (§13)."""
    busqueda = peticion.setdefault("search", {})
    if isinstance(busqueda, dict):
        busqueda.setdefault("first_column_edge_distance_m", None)


def _rellenar_base(base: dict, tipologia: str, datos: dict) -> None:
    """La base de un grupo nuevo (plantilla o vacía) con los valores por defecto en unidades."""
    tmp = con_defectos_en_unidades({**datos, "plantillas": {tipologia: base}})
    base.clear()
    base.update(tmp["plantillas"][tipologia])


def _regenerado(datos: dict) -> tuple[dict, modelo.Proyecto]:
    """El proyecto con las peticiones de sus grupos reescritas desde los elementos y el lote."""
    datos = con_defectos_en_unidades(datos)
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
    _rellenar_base(base, req.tipologia, datos)
    miembros = ordenar_miembros(p, req.tipologia, req.miembros, base)
    try:
        peticion = derivacion.peticion_efectiva(p, req.tipologia, miembros, base)
    except derivacion.DerivacionImposible as exc:
        # Columnas con distintos casos de carga (F11-1): no es un límite del programa sino un
        # dato que falta, y se dice cómo completarlo (decisión del proyectista A + B, 2026-11-03).
        if "mismos tipos de carga" in str(exc):
            raise HTTPException(422, detail=(
                f"Faltan casos de carga: {exc}. Declárelos en la pestaña 02 en cada columna; si de "
                "verdad valen cero, «Completar con cero los casos que faltan» los declara en cero."
            )) from exc
        raise HTTPException(422, detail=f"Fuera del alcance de esta versión: {exc}") from exc
    _, faltan = motor.validar_peticion(req.tipologia, peticion)
    # El recubrimiento de la cara superior de la combinada no lo exige el contrato (es opcional
    # en el DTO), pero sin él el motor no diseña: la tabla de E.060 §7.7.1 depende de la
    # exposición. Un grupo aprobado sin él quedaba «sin diseñar» con un error del motor (flujo
    # completo de la fase 11, 2026-11-03). Se pide aquí, como lo pide Datos de grupo.
    cubierta = peticion.get("top_cover") if req.tipologia == "combinada" else None
    if req.tipologia == "combinada" and not (isinstance(cubierta, dict)
                                              and (cubierta.get("case") or cubierta.get("explicit_mm"))):
        faltan = [*faltan, "top_cover: Field required"]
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


# ------------------------------------------------------------------ rechazos del motor (F11-4)


def _busqueda_automatica(ev: Evaluacion) -> bool:
    """Si el programa estimó los rangos en planta (`auto_ranges`, o algún rango sin declarar)."""
    if ev.tipologia == "aislada":
        return False
    busqueda = (ev.peticion or {}).get("search") or {}
    if busqueda.get("auto_ranges"):
        return True
    clase = {"combinada": "CombinedSearchInput", "conectada": "ConnectedSearchInput"}[ev.tipologia]
    from api import schemas
    campos = getattr(schemas, clase).model_fields
    rangos = [n for n in campos if (n.endswith("_min_m") or n.endswith("_max_m")) and not n.startswith("h_")]
    return any(busqueda.get(n) is None for n in rangos)


def rechazos_del_motor(ev: Evaluacion) -> dict | None:
    """Por qué el motor no aceptó ninguna geometría, con lo que ya entrega su respuesta.

    Es presentación (F11-4): se leen los campos de la respuesta del endpoint de la tipología
    —los mismos que muestra el diseño individual— sin cambiar ningún estado, número ni texto.
    Solo cuando el motor no aceptó nada; si aceptó, lo que importa es la alternativa elegida.
    """
    r = ev.resultado
    if r is None or r.error is not None or r.aceptadas or not r.respuesta:
        return None
    d = r.respuesta
    motivos: list[dict] = []
    titular = ""
    if ev.tipologia == "aislada":
        for g in d.get("discarded", []):
            motivos.append({"motivo": g["reason"], "cuenta": g["count"], "causa_principal": None,
                            "ejemplo": g.get("example_explanation", ""), "referencias": []})
    elif ev.tipologia == "combinada":
        for g in d.get("discard_groups", []):
            ej = g.get("example")
            motivos.append({"motivo": f"{g['label']} — {g['aspect']}", "cuenta": g["count"],
                            "causa_principal": g.get("primary_count"),
                            "ejemplo": " ".join(ej.get("texts", [])) if ej else "",
                            "referencias": list(g.get("code_references", []))})
        for g in d.get("unresolved_groups", []):
            motivos.append({"motivo": g["reason"], "cuenta": g["count"], "causa_principal": None,
                            "ejemplo": "", "referencias": []})
    else:
        titular = d.get("headline", "")
        # `rejected` es una muestra (las primeras): el ejemplo es la primera de cada motivo, si está.
        ejemplos: dict[str, str] = {}
        for x in d.get("rejected", []):
            ejemplos.setdefault(x["reason"], x.get("detail", ""))
        for motivo, n in d.get("rejections_by_reason", {}).items():
            motivos.append({"motivo": motivo, "cuenta": n, "causa_principal": None,
                            "ejemplo": ejemplos.get(motivo, ""), "referencias": []})
    motivos.sort(key=lambda m: -m["cuenta"])
    return {
        "evaluadas": r.evaluadas,
        "titular": titular,
        "motivos": motivos,
        "varias_causas_por_geometria": ev.tipologia == "combinada",
        "busqueda_automatica": _busqueda_automatica(ev),
        "nota_busqueda": r.nota,
    }


def _con_rechazos(fila_: dict, ev: Evaluacion | None) -> dict:
    fila_["rechazos"] = rechazos_del_motor(ev) if ev is not None else None
    return fila_


@router.post("/disenar")
def disenar(req: ConProyecto) -> dict:
    """Diseño por lotes de los grupos aprobados (`comparador.disenar_planta`), con el proyecto
    regenerado, las piezas 3D de cada cimentación elegida y, en cada grupo, los rechazos del
    motor cuando no aceptó nada."""
    datos, p = _regenerado(req.proyecto)
    registro: dict[str, Evaluacion] = {}
    salida = comparador.disenar_planta(p, None, registro)
    for clave, f in salida["grupos"].items():
        _con_rechazos(f, registro.get(clave))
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
    registro: dict[str, Evaluacion] = {}
    salida = comparador.comparar(p, [[g.model_dump() for g in o] for o in req.opciones], registro)
    for o in salida["opciones"]:
        for i, f in enumerate(o["grupos"], 1):
            _con_rechazos(f, registro.get(f"O{o['opcion']}.{i}"))
    return salida


@router.post("/candidatas")
def listar_candidatas(req: ConProyecto) -> dict[str, Any]:
    """Reglas R1–R3 sobre la aislada de cada columna (`candidatas.listar`). Solo proponen."""
    _, p = _regenerado(req.proyecto)
    aisladas = {e.id: evaluar(p, e.id, "aislada", [e.id]) for e in p.elementos if not e.fuera_de_alcance}
    return candidatas.listar(p, aisladas)



# --------------------------------------------------------------------- archivo del proyecto
#
# Decisión del proyectista del 2026-11-02 (1A): el proyecto en planta se puede GUARDAR SIEMPRE.
# Un proyecto se arma en varios días —el lote primero, el estudio de suelos después—, y no
# poder guardarlo a medias es perder trabajo.
#
# - Si pasa la validación completa del archivo v2 (`modelo.abrir`), se guarda como v2 tal cual.
# - Si no, se guarda como BORRADOR v2: la misma forma, con `borrador: true`, los datos que
#   faltan (`faltantes`) y los que no casan (`problemas`). Un borrador NO se diseña: al abrirlo,
#   la pantalla dice qué falta.
#
# El modelo del proyecto (`planta/modelo.py`) no cambia: el borrador se valida aquí, con las
# mismas piezas (`Elemento`, `UnitsInput`) donde se puede, y solo admite vacíos lo que el
# proyectista aún no dio. Así un borrador nunca se confunde con un proyecto listo.

class _LoteBorrador(BaseModel):
    model_config = ConfigDict(extra="forbid")
    vertices: list[modelo.Vertice] = Field(default_factory=list)


class _TerrenoBorrador(BaseModel):
    model_config = ConfigDict(extra="forbid")
    lote: _LoteBorrador | None = None
    perfil_suelo: Literal["S0", "S1", "S2", "S3", "S4"] | None = None
    zona_sismica: Literal[1, 2, 3, 4] | None = None
    vs30_m_s: float | None = Field(default=None, gt=0)
    # Lo que se haya declarado del suelo, con vacíos: se valida entero al completar el proyecto.
    suelo: dict[str, Any] = Field(default_factory=dict)


class ArchivoBorrador(BaseModel):
    """Archivo de un proyecto en planta incompleto (`borrador: true`)."""

    model_config = ConfigDict(extra="forbid")
    formato: Literal["zapata-proyecto"] = modelo.FORMATO
    version: Literal[2] = modelo.VERSION
    borrador: Literal[True] = True
    nombre: str = "Proyecto sin nombre"
    guardado_en: datetime | None = None
    unidades: modelo.UnitsInput = Field(default_factory=modelo.UnitsInput)
    materiales: dict[str, Any] = Field(default_factory=dict)
    terreno: _TerrenoBorrador = Field(default_factory=_TerrenoBorrador)
    elementos: list[modelo.Elemento] = Field(default_factory=list)
    grupos: list[dict[str, Any]] = Field(default_factory=list)
    criterios: dict[str, Any] = Field(default_factory=dict)
    registro: list[dict[str, Any]] = Field(default_factory=list)
    plantillas: dict[str, dict[str, Any]] = Field(default_factory=dict)
    origen_v1: dict[str, Any] | None = None
    revision_lindero: modelo.RevisionLindero | None = None
    faltantes: list[str] = Field(default_factory=list)
    problemas: list[str] = Field(default_factory=list)


_CLAVES_DE_BORRADOR = ("borrador", "faltantes", "problemas")


def _positivo(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0


def faltantes(datos: dict) -> list[str]:
    """Lo que el proyecto necesita para diseñarse y aún no tiene, en el orden de la pantalla."""
    terreno = datos.get("terreno") or {}
    lote = (terreno.get("lote") or {}).get("vertices") or []
    suelo = terreno.get("suelo") or {}
    mat = datos.get("materiales") or {}
    f = []
    if len(lote) < 3:
        f.append("límite del lote")
    for clave, nombre in (("qadm_kPa", "qa"), ("gamma_kNm3", "γ"), ("Df_m", "Df")):
        if not _positivo(suelo.get(clave)):
            f.append(nombre)
    for clave, nombre in (("fc_MPa", "f'c"), ("fy_MPa", "fy")):
        if not _positivo(mat.get(clave)):
            f.append(nombre)
    return f


def _mensajes(exc: Exception) -> list[str]:
    if isinstance(exc, ValidationError):
        return [(".".join(str(x) for x in e["loc"]) + ": " if e["loc"] else "") + e["msg"].removeprefix("Value error, ")
                for e in exc.errors(include_context=False, include_input=False, include_url=False)]
    return [str(exc)]


@router.post("/archivo/preparar")
def preparar_archivo(req: ConProyecto) -> dict:
    """El contenido del archivo a guardar: v2 si el proyecto está completo y es válido, borrador
    v2 si no, con lo que falta y lo que no casa. Nunca rechaza un proyecto por estar a medias."""
    datos = {k: v for k, v in copy.deepcopy(req.proyecto).items() if k not in _CLAVES_DE_BORRADOR}
    datos["guardado_en"] = _ahora()
    falta = faltantes(datos)
    problemas: list[str] = []
    if not falta:
        try:
            # Con los valores por defecto en las unidades del proyecto, como en el diseño: la
            # pantalla guarda solo lo que el proyectista escribió (f'c y fy) y los grupos llevan el
            # peso del concreto convertido. Sin esto, el modelo comparaba esos 2,44732 tonf/m³
            # con los 24 de su defecto (DI-1) y el proyecto se guardaba como BORRADOR (defecto
            # hallado en el flujo completo de la fase 11, 2026-11-03).
            completo = modelo.guardar(modelo.abrir(con_defectos_en_unidades(datos)))
            return {"archivo": completo, "completo": True, "faltantes": [], "problemas": []}
        except (ValidationError, ValueError) as exc:
            problemas = _mensajes(exc)
    try:
        borrador = ArchivoBorrador.model_validate({**datos, "faltantes": falta, "problemas": problemas})
    except ValidationError as exc:
        raise _422(exc) from exc
    return {"archivo": borrador.model_dump(mode="json"), "completo": False, "faltantes": falta, "problemas": problemas}


@router.post("/archivo/abrir")
def abrir_archivo(archivo: dict = Body(...)) -> dict:
    """Abre un proyecto en planta: v2 completo (validado entero), borrador v2 (validado como
    borrador) o v1 de una sola cimentación, convertido en un proyecto de un grupo (DI-1)."""
    if not isinstance(archivo, dict) or archivo.get("formato") != modelo.FORMATO:
        raise HTTPException(422, detail="El archivo no es un proyecto de este programa (falta la marca de formato).")
    try:
        if archivo.get("borrador") is True:
            b = ArchivoBorrador.model_validate(archivo)
            # Lo que falta se vuelve a contar: el archivo pudo editarse a mano.
            datos = b.model_dump(mode="json", exclude={"faltantes", "problemas", "borrador"})
            return {"proyecto": datos, "borrador": True, "faltantes": faltantes(datos),
                    "problemas": b.problemas, "convertido_de_v1": False}
        p = modelo.abrir(con_defectos_en_unidades(archivo))
    except (ValidationError, ValueError) as exc:
        raise HTTPException(422, detail="El archivo no se abrió: " + " ".join(_mensajes(exc))) from exc
    datos = modelo.guardar(p)
    return {"proyecto": datos, "borrador": False, "faltantes": faltantes(datos), "problemas": [],
            "convertido_de_v1": archivo.get("version") == 1}


class CambioDeUnidades(BaseModel):
    model_config = ConfigDict(extra="forbid")
    proyecto: dict
    unidades: dict


@router.post("/archivo/unidades")
def cambiar_unidades(req: CambioDeUnidades) -> dict:
    """El proyecto en otras unidades, completo o a medias. El valor físico no cambia: es la
    misma conversión de `planta.unidades.reescribir`, con los mismos mapas auditados de
    `api/unit_fields.py`; a un proyecto a medias solo no se le regeneran las peticiones, que
    se regeneran al diseñar."""
    datos = {k: v for k, v in copy.deepcopy(req.proyecto).items() if k not in _CLAVES_DE_BORRADOR}
    if not faltantes(datos):
        try:
            return {"proyecto": unidades.reescribir(datos, req.unidades)}
        except (ValidationError, ValueError):
            pass   # válido a medias: se convierte igual, sin regenerar
    try:
        desde = modelo.UnitsInput.model_validate(datos.get("unidades") or {}).model_dump()
        hasta = modelo.UnitsInput.model_validate(req.unidades).model_dump()
    except ValidationError as exc:
        raise _422(exc) from exc
    _convertir(datos, PROJECT_UNIT_FIELDS, desde, hasta)
    datos["unidades"] = hasta
    dto = {"aislada": "DesignRequest", "combinada": "CombinedDesignRequest", "conectada": "ConnectedDesignRequest"}
    for g in datos.get("grupos") or []:
        if g.get("tipologia") in dto and isinstance(g.get("peticion"), dict):
            _convertir(g["peticion"], UNIT_FIELDS[dto[g["tipologia"]]], desde, hasta)
            if "units" in g["peticion"]:
                g["peticion"]["units"] = hasta
    for tipologia, plantilla in (datos.get("plantillas") or {}).items():
        if tipologia in dto and isinstance(plantilla, dict):
            _convertir(plantilla, UNIT_FIELDS[dto[tipologia]], desde, hasta)
            if "units" in plantilla:
                plantilla["units"] = hasta
    return {"proyecto": datos}


def _convertir(datos: dict, mapa: dict[str, str], desde: dict, hasta: dict) -> None:
    """Cada campo del mapa, de la unidad `desde` a `hasta`, con `convert_for_display` (el factor
    exacto y las cifras declaradas). Los vacíos se dejan vacíos. Misma regla que
    `planta.unidades`, que no la expone."""
    for ruta, magnitud in mapa.items():
        a, b = desde.get(magnitud), hasta.get(magnitud)
        if a != b:
            _aplicar(datos, ruta.split("."), lambda v, m=magnitud, a=a, b=b: convert_for_display(v, m, a, b))


def _aplicar(obj: Any, segmentos: list[str], fn) -> None:
    if obj is None:
        return
    cabeza, resto = segmentos[0], segmentos[1:]
    if cabeza.endswith("[]"):
        for e in (obj.get(cabeza[:-2]) if isinstance(obj, dict) else None) or []:
            _aplicar(e, resto, fn)
        return
    if not isinstance(obj, dict) or cabeza not in obj:
        return
    if resto:
        _aplicar(obj[cabeza], resto, fn)
    elif isinstance(obj[cabeza], (int, float)) and not isinstance(obj[cabeza], bool):
        obj[cabeza] = fn(obj[cabeza])

__all__ = ["router", "piezas_3d", "ALTURA_COLUMNA_ESCENA_M"]
