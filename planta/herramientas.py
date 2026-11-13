"""Esquemas de las herramientas del agente: entradas y salidas (C0).

El agente SOLO ve estos esquemas (encargo §4, C3). Son exactamente las ocho herramientas
del encargo, y ninguna escribe un número de ingeniería:

| Herramienta            | Nivel (DI-12)       |
|------------------------|---------------------|
| leer_proyecto          | sin preguntar       |
| leer_etabs             | sin preguntar       |
| listar_candidatas      | sin preguntar       |
| comparar_alternativas  | sin preguntar (no guarda nada en el proyecto) |
| disenar_planta         | sin preguntar (solo lo APROBADO por el proyectista) |
| leer_pendientes        | sin preguntar       |
| explicar_rechazo       | sin preguntar       |
| proponer               | crea una tarjeta Aceptar / Rechazar; no aplica nada |

Las implementaciones llegan en C1–C3; aquí solo está el contrato. El formato de salida
de `definiciones_para_anthropic` es el de la API de Anthropic (`name`, `description`,
`input_schema`), con `additionalProperties: false` en todo objeto.

Los estados se entregan como los da la API: `status` (CheckStatus crudo) y
`status_label` (vocabulario único, `engine/results/vocabulary.py`). Estos esquemas no
reescriben el mapa.
"""

from __future__ import annotations

import copy
import fnmatch
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator
from planta.lindero_modelo import DocumentoLindero
from etabs.intercambio import CorrespondenciaArchivos


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ============================================================== ENTRADAS


class LeerProyectoEntrada(_Estricto):
    secciones: list[Literal["terreno", "elementos", "grupos", "criterios", "registro"]] | None = Field(
        default=None, description="Qué partes del proyecto leer. Sin indicar: todas.")
    revisar_lindero: DocumentoLindero | None = Field(
        default=None, description='Documento CAD con referencias homólogas para una vista previa corregible. No aplica cambios.')
    estimar_alineacion: bool = Field(default=False, description='Estimar escala y giro desde las referencias del documento revisado.')


class LeerEtabsEntrada(_Estricto):
    archivo: str = Field(min_length=1, description="Modelo .EDB de ETABS 22 o archivo F2K SAFE 12 en la máquina local. Solo lectura.")
    casos: list[str] | None = Field(default=None, description="Casos o combinaciones a leer; sin indicar, todos menos los modales.")
    ruta_excel: str | None = None
    correspondencia_archivos: CorrespondenciaArchivos | None = None
    apoyos_archivos: list[str] | None = None
    archivo_geometria: str | None = Field(default=None,description='JSON de configuración geométrica declarada; permite revisar la importación A… sin aplicarla.')


class ListarCandidatasEntrada(_Estricto):
    elementos: list[str] | None = Field(default=None, description="Restringe a estos elementos. Sin indicar: todos.")


class AlternativaDePrueba(_Estricto):
    tipologia: Literal["aislada", "combinada", "conectada", "corrida", "doble_lindero"]
    miembros: list[str] = Field(min_length=1, description="En la conectada: [exterior, interior].")


class CompararAlternativasEntrada(_Estricto):
    opciones: list[list[AlternativaDePrueba]] = Field(
        min_length=1,
        description="Cada opción, una forma de cimentar: p. ej. [[aislada C1], [aislada C2]] frente a [[combinada C1 C2]].")


class DisenarPlantaEntrada(_Estricto):
    grupos: list[str] | None = Field(default=None, description="Grupos APROBADOS a diseñar. Sin indicar: todos los aprobados.")


class LeerPendientesEntrada(_Estricto):
    grupo: str | None = None


class ExplicarRechazoEntrada(_Estricto):
    grupo: str = Field(min_length=1)
    alternativa: str = Field(min_length=1, description="alternative_id tal como lo entrega el motor.")


AccionPropuesta = Literal[
    "importar_archivos",
    "declarar_barras",
    "aplicar_lindero",
    "aplicar_cargas_etabs",
    "confirmar_correspondencia",
    "crear_grupo",
    "deshacer_grupo",
    "elegir_alternativa",
    "cambiar_dato",
]

# Rutas del proyecto que el agente NUNCA propone cambiar (DI-12, CLAUDE.md §13): datos del
# EMS, factores de seguridad, holguras y umbrales, ganchos, rigidez de la viga y toda
# declaración obligatoria sin valor por defecto. Patrones `fnmatch` sobre la ruta con puntos.
RUTAS_PROHIBIDAS_AL_AGENTE: tuple[str, ...] = (
    "elementos.*.vertical_bar_origin",
    "elementos.*.vertical_bar_hooked_origin",
    "grupos.*.peticion.*vertical_bar*",
    "plantillas.*.*vertical_bar*",
    "plantillas.*.soil*",
    "plantillas.combinada.top_cover*",
    "plantillas.corrida.top_cover*",
    "plantillas.corrida.strip*",
    "grupos.*.peticion.strip*",
    "plantillas.doble_lindero*",
    "grupos.*.peticion.beams*",
    "grupos.*.peticion.line_a*",
    "grupos.*.peticion.line_b*",
    "grupos.*.peticion.far_lines*",
    "grupos.*.peticion.preliminares*",
    "elementos.*.tension_punching_declared",
    "revision_lindero*",
    "terreno.suelo*",
    "criterios*",
    "materiales*",
    "grupos.*.peticion.soil*",
    "grupos.*.peticion.materials*",
    "grupos.*.peticion.*hook_type*",
    "grupos.*.peticion.analysis_model",
    "grupos.*.peticion.couple_transfer_mode",
    "grupos.*.peticion.beam*",
    "grupos.*.peticion.anchor*",
    "grupos.*.peticion.search.cover_override_mm",
    "grupos.*.peticion.top_cover*",
    "grupos.*.aprobacion*",
    "elementos.*.cargas*",
)


def ruta_prohibida_al_agente(ruta: str) -> bool:
    from planta.preliminares import RUTA_AGENTE
    if ruta == RUTA_AGENTE:
        return False
    return any(fnmatch.fnmatchcase(ruta, p) for p in RUTAS_PROHIBIDAS_AL_AGENTE)


class CambioPropuesto(_Estricto):
    ruta: str = Field(min_length=1, description="Ruta con puntos dentro del proyecto, p. ej. grupos.G2.peticion.search.h_max_m")
    valor: str | float | int | bool | None

    @model_validator(mode="after")
    def _perfil_preliminar(self):
        from planta.preliminares import RUTA_AGENTE
        if self.ruta == RUTA_AGENTE and self.valor is not True:
            raise ValueError('El agente solo puede proponer activar el catálogo preliminar autorizado.')
        return self


class CorrespondenciaPropuesta(_Estricto):
    CM: list[str]
    CV: list[str]
    SX: list[str]
    SY: list[str]


class ProponerEntrada(_Estricto):
    """Una tarjeta para el proyectista. No cambia el proyecto: lo cambia su «Aceptar»."""

    accion: AccionPropuesta
    resumen: str = Field(min_length=1, max_length=300)
    justificacion: str = Field(min_length=1, description="Con la evidencia del motor: estados, volúmenes, motivos.")
    revision_lindero: str | None = Field(default=None, description='aplicar_lindero: id R… devuelto por leer_proyecto al revisar un documento.')
    barra_vertical: str | None = None
    gancho_vertical: bool | None = None
    todos_elementos: bool = False
    declaracion_usuario: str | None = Field(default=None, description='Petición explícita del usuario que autoriza cambiar la barra o gancho.')
    lectura_etabs: str | None = Field(default=None, description="aplicar_cargas_etabs: id de la lectura de leer_etabs.")
    correspondencia: CorrespondenciaPropuesta | None = Field(
        default=None, description="confirmar_correspondencia: casos o combinaciones de ETABS de cada tipo.")
    elementos: list[str] | None = Field(
        default=None, description="aplicar_cargas_etabs: elementos a los que se aplican; sin indicar, todos los asignados.")
    grupo: str | None = None
    tipologia: Literal["aislada", "combinada", "conectada", "corrida", "doble_lindero"] | None = None
    miembros: list[str] | None = None
    alternativa: str | None = None
    cambios: list[CambioPropuesto] | None = None

    @model_validator(mode="after")
    def _completa_y_permitida(self) -> "ProponerEntrada":
        requeridos = {
            "importar_archivos": ("lectura_etabs",),
            "declarar_barras": ("declaracion_usuario",),
            "aplicar_lindero": ("revision_lindero",),
            "aplicar_cargas_etabs": ("lectura_etabs",),
            "confirmar_correspondencia": ("lectura_etabs", "correspondencia"),
            "crear_grupo": ("tipologia", "miembros"),
            "deshacer_grupo": ("grupo",),
            "elegir_alternativa": ("grupo", "alternativa"),
            "cambiar_dato": ("cambios",),
        }[self.accion]
        faltan = [c for c in requeridos if not getattr(self, c)]
        if faltan:
            raise ValueError(f"La propuesta «{self.accion}» necesita {faltan}.")
        if self.accion == 'declarar_barras':
            from api.schemas import SupportedElementInput
            if self.barra_vertical is None and self.gancho_vertical is None:
                raise ValueError('Declare una barra o un gancho para cambiar.')
            if bool(self.elementos) == self.todos_elementos:
                raise ValueError('Elija elementos concretos o todos_elementos, sin mezclar ambos.')
            SupportedElementInput(element_type='MURO_ALBANILERIA' if self.barra_vertical == 'SIN_REFUERZO' else 'COLUMNA',
                                  vertical_bar=self.barra_vertical,vertical_bar_hooked=self.gancho_vertical)
        for cambio in self.cambios or []:
            if ruta_prohibida_al_agente(cambio.ruta):
                raise ValueError(
                    f"El agente no propone valores para «{cambio.ruta}»: es un dato del proyectista "
                    "(DI-12). Puede señalar que falta, no completarlo."
                )
            if cambio.ruta.split('.')[-1] in ('vertical_bar','vertical_bar_hooked','confinado') and not self.declaracion_usuario:
                raise ValueError('Cambiar barras o declarar confinamiento exige una declaración explícita del usuario.')
        return self


# =============================================================== SALIDAS


class EstadoMotor(_Estricto):
    status: str = Field(description="CheckStatus crudo de la API.")
    status_label: str = Field(description="Rótulo del vocabulario único, tal como lo entrega la API.")


class GrupoEvaluado(_Estricto):
    """Salida de `planta.evaluacion.fila`. Volúmenes y huellas en SI."""

    tipologia: Literal["aislada", "combinada", "conectada"]
    miembros: list[str]
    alternativa: str | None
    estado_motor: EstadoMotor | None
    estado: str | None = Field(description="Peor de motor y planta (CheckStatus crudo). None: no se pudo diseñar.")
    status_label: str | None
    open_tbds: list[str]
    volumen_concreto_m3: float | None
    masa_acero_kg: float | None
    posicion_en_orden_del_motor: int | None = Field(description="0 = la primera del motor; otra, se apartó y `motivos` dice por qué.")
    aceptadas_por_el_motor: int
    descartadas_por_planta: int
    motivos: list[str]
    datos_faltantes: list[str] = Field(description="Datos del proyectista que impiden diseñar; nunca se suponen.")
    fuera_de_alcance: str | None
    error_motor: Any
    truncado: bool
    nota_busqueda: str
    huellas: list[dict[str, Any]]
    traza: list[dict[str, Any]] = Field(description="CalculationTraceEntry de planta, scope «proyecto».")


class Opcion(_Estricto):
    opcion: int
    grupos: list[GrupoEvaluado]
    interferencias: list[dict[str, Any]]
    estado: str | None
    status_label: str | None
    volumen_concreto_m3: float | None
    masa_acero_kg: float | None


class CompararAlternativasSalida(_Estricto):
    opciones: list[Opcion]
    orden_del_motor: list[int] = Field(description="Números de opción en el orden del motor (menor volumen de concreto).")
    criterio_de_orden: str
    sin_orden: list[int] = Field(description="Opciones con algún grupo sin diseñar: sin totales ni estado.")


class Candidata(_Estricto):
    id: str
    regla: Literal["R1", "R2", "R3"]
    tipologia: Literal["combinada", "conectada"]
    miembros: list[str]
    motivo: str
    fuera_de_alcance: str | None = None


class ListarCandidatasSalida(_Estricto):
    candidatas: list[Candidata]
    umbrales_faltantes: list[str]
    notas: list[str]


class Pendiente(_Estricto):
    grupo: str
    scope: str
    id: str
    descripcion: str
    open_tbd: str | None
    accion_que_lo_resuelve: str


class LeerPendientesSalida(_Estricto):
    pendientes: list[Pendiente]


class ExplicarRechazoSalida(_Estricto):
    grupo: str
    alternativa: str
    estado: EstadoMotor
    entradas_de_traza: list[dict[str, Any]] = Field(description="TraceEntryOut del motor, sin reescribir.")
    motivos: list[str]


class LeerEtabsSalida(_Estricto):
    """Salida de `POST /api/planta/etabs/leer`: la lectura completa, su resumen y la PROPUESTA de
    correspondencia, que el agente presenta en una tarjeta y confirma el proyectista (DI-9)."""

    lectura: str | dict[str, Any] = Field(description="Para el agente, el id de la lectura en su sesión (p. ej. L1); "
                                                       "la ruta de la API devuelve la lectura completa.")
    resumen: dict[str, Any]
    propuesta: dict[str, Any]


class DisenarPlantaSalida(_Estricto):
    grupos: dict[str, GrupoEvaluado]
    no_disenados: dict[str, str]
    interferencias: list[dict[str, Any]]
    estado_proyecto: str | None
    status_label: str | None
    pendientes: list[str] = Field(description="Lo que impide dar la planta por resuelta: elementos sin grupo, placas, grupos sin diseñar.")
    aviso_e030_65_1: dict[str, Any] = Field(description="DI-6: solo informa, no cambia ningún estado.")


class ProponerSalida(_Estricto):
    tarjeta: str = Field(description="id de la entrada del registro, en estado pendiente.")


# ============================================================ CATÁLOGO


class Herramienta(_Estricto):
    nombre: str
    descripcion: str
    entrada: type[BaseModel]
    salida: type[BaseModel] | None
    nivel: Literal["sin_preguntar", "tarjeta"]


HERRAMIENTAS: tuple[Herramienta, ...] = (
    Herramienta(nombre="leer_proyecto", entrada=LeerProyectoEntrada, salida=None, nivel="sin_preguntar",
                descripcion="Lee el proyecto: terreno, elementos, grupos, criterios declarados y registro."),
    Herramienta(nombre="leer_etabs", entrada=LeerEtabsEntrada, salida=LeerEtabsSalida, nivel="sin_preguntar",
                descripcion="Lee las reacciones de ETABS y PROPONE la correspondencia de casos. No aplica nada."),
    Herramienta(nombre="listar_candidatas", entrada=ListarCandidatasEntrada, salida=ListarCandidatasSalida,
                nivel="sin_preguntar",
                descripcion="Candidatas de agrupación de las reglas R1–R3, con la regla que las originó."),
    Herramienta(nombre="comparar_alternativas", entrada=CompararAlternativasEntrada,
                salida=CompararAlternativasSalida, nivel="sin_preguntar",
                descripcion="Diseña alternativas de prueba con el motor, sin guardarlas, y aplica contención e interferencias."),
    Herramienta(nombre="disenar_planta", entrada=DisenarPlantaEntrada, salida=DisenarPlantaSalida,
                nivel="sin_preguntar", descripcion="Diseño por lotes de los grupos APROBADOS por el proyectista."),
    Herramienta(nombre="leer_pendientes", entrada=LeerPendientesEntrada, salida=LeerPendientesSalida,
                nivel="sin_preguntar",
                descripcion="Entradas NO VERIFICADO de las trazas, con la acción del proyectista que las resuelve."),
    Herramienta(nombre="explicar_rechazo", entrada=ExplicarRechazoEntrada, salida=ExplicarRechazoSalida,
                nivel="sin_preguntar", descripcion="Las entradas de traza que rechazan una alternativa."),
    Herramienta(nombre="proponer", entrada=ProponerEntrada, salida=ProponerSalida, nivel="tarjeta",
                descripcion="Crea una tarjeta Aceptar / Rechazar para el proyectista. No cambia el proyecto."),
)


def _cerrar_objetos(esquema: Any) -> Any:
    """`additionalProperties: false` en todo objeto con propiedades."""
    if isinstance(esquema, dict):
        if esquema.get("type") == "object" and "properties" in esquema:
            esquema.setdefault("additionalProperties", False)
        for v in esquema.values():
            _cerrar_objetos(v)
    elif isinstance(esquema, list):
        for v in esquema:
            _cerrar_objetos(v)
    return esquema


def definiciones_para_anthropic() -> list[dict[str, Any]]:
    """Las herramientas en el formato `tools` de la API de Anthropic."""
    return [
        {
            "name": h.nombre,
            "description": h.descripcion,
            "input_schema": _cerrar_objetos(copy.deepcopy(h.entrada.model_json_schema())),
        }
        for h in HERRAMIENTAS
    ]
