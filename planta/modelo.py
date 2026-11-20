"""Modelo de proyecto en planta, formato de archivo v2 (DI-1).

QUÉ ES UN PROYECTO
    terreno (lote, perfil, zona y EL suelo) + materiales + unidades + elementos con sus
    cargas por tipo + grupos de cimentación. Cada grupo guarda la PETICIÓN de su tipología
    tal como la acepta hoy la API (`DesignRequest`, `CombinedDesignRequest`,
    `ConnectedDesignRequest`, `StripDesignRequest`): el motor no cambia y cada grupo se diseña con su endpoint.

DECISIONES DE CONTRATO (todas trazables a DI-1 o al encargo; ninguna es de ingeniería)
- La petición de cada grupo se guarda LITERAL, como diccionario, y se valida contra su
  DTO sin sustituirla por el resultado de la validación. Los validadores de la API
  mutan la petición —`combination_set` se expande en `combination_definitions` y activa
  `allow_seismic_reduction_80pct`—, y guardar la versión expandida haría que el archivo
  ya no se pudiera volver a abrir («no declare `combination_definitions` propias»).
  Guardarla literal es lo que hace hoy `ui/src/lib/project.ts` y lo que garantiza la ida
  y vuelta sin pérdida.
- Un solo suelo, unos materiales y unas unidades por proyecto (DI-1, decidido): la
  petición de cada grupo debe declarar exactamente los mismos. Si difieren, 422; nunca
  se elige uno en silencio.
- Los números van en las unidades declaradas en `unidades`, igual que en las peticiones
  de la API (el sufijo `_m`, `_kN` es el nombre del campo, no una promesa de SI). El
  motor convierte a SI al calcular (CLAUDE.md §9 bis).
- Las cargas de un elemento son las de la pantalla «cargas por tipo» de hoy: CM, CV, SX y
  SY, con SX y SY a nivel de RESISTENCIA (`ui/src/components/CargasPorTipo.tsx`). Cada
  una conserva su origen: manual o ETABS, con los casos y los apoyos que la forman.
- Ningún dato de proyectista lleva valor por defecto inventado: la holgura mínima y los
  umbrales de las reglas R1–R3 valen `None` hasta que el proyectista los declara. Sin
  declarar, la holgura mínima toma 0,10 m, criterio del programa decidido por el
  proyectista el 2026-11-03 (`planta.verificaciones.holgura_minima_m`).
"""

from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from api.schemas import (
    CombinedDesignRequest,
    ConnectedDesignRequest,
    DesignRequest,
    MaterialsInput,
    SoilInput,
    StripDesignRequest,
    DoubleEdgeDesignRequest,
    FootingGroupDesignRequest,
    SupportedElementInput,
    UnitsInput,
)
from engine.domain.column import ColumnShape
from planta import derivacion, geometria
from planta.lindero_modelo import RevisionLindero

FORMATO = "zapata-proyecto"
VERSION = 2

Tipologia = Literal["aislada", "combinada", "conectada", "corrida", "doble_lindero", "grupo_zapatas"]

PETICION_POR_TIPOLOGIA: dict[str, type[BaseModel]] = {
    "aislada": DesignRequest,
    "combinada": CombinedDesignRequest,
    "conectada": ConnectedDesignRequest,
    "corrida": StripDesignRequest,
    "doble_lindero": DoubleEdgeDesignRequest,
    "grupo_zapatas": FootingGroupDesignRequest,
}

# Miembros que admite cada tipología, tal como las modela el motor.
MIEMBROS_POR_TIPOLOGIA: dict[str, tuple[int, int | None]] = {
    "aislada": (1, 1),
    "combinada": (2, None),
    "conectada": (2, 2),
    "corrida": (2, None),
    "doble_lindero": (4, None),  # configuración de conectada: dos líneas y sus vigas
    "grupo_zapatas": (2, None),  # zapatas unidas por vigas en X y en Y, con los muros y apoyos que cargan (E7)
}

# DI-10, decidido: criterio del PROGRAMA, no de la norma. En metros; quien lo use lo lleva a
# la unidad del proyecto con `engine/units/unit_registry.py`.
TOLERANCIA_ASIGNACION_ETABS_PREDETERMINADA_M = 0.05


class _Estricto(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ------------------------------------------------------------------ terreno


class Vertice(_Estricto):
    x_m: float
    y_m: float


class Lote(_Estricto):
    """Polígono del lote en planta, en ejes del proyecto. Simple, de 3 vértices o más."""

    vertices: list[Vertice] = Field(min_length=3)

    @model_validator(mode="after")
    def _simple(self) -> "Lote":
        defectos = geometria.defectos_de_poligono(self.puntos())
        if defectos:
            raise ValueError("El polígono del lote no es simple. " + " ".join(defectos))
        return self

    def puntos(self) -> list[geometria.Punto]:
        return [(v.x_m, v.y_m) for v in self.vertices]


class Terreno(_Estricto):
    # None solo en un proyecto migrado de v1, que no guardaba el lote (ver `Proyecto`).
    lote: Lote | None = None
    # E.030 (2026), Tabla N° 3 y Tabla Nº 1. Solo informan (DI-6): entran por el art. 65.1.
    perfil_suelo: Literal["S0", "S1", "S2", "S3", "S4"] | None = None
    zona_sismica: Literal[1, 2, 3, 4] | None = None
    # Sistema sismorresistente de E.030 en cada dirección (Fase 15, AC-3, 2026-11-20): decide si las vigas de
    # cimentación siguen §21.4 (muros estructurales) o §21.5 (pórticos, dual) por §21.12.3.3; en albañilería, solo
    # §21.12.3.2 (AC-4). Sin declarar, el confinamiento y el cortante por capacidad quedan NO VERIFICADOS.
    sistema_x: Literal["porticos", "dual", "muros_estructurales", "albanileria"] | None = None
    sistema_y: Literal["porticos", "dual", "muros_estructurales", "albanileria"] | None = None
    # Vs̄30 en m/s, siempre (no es una unidad que el proyectista elija). Solo para interpolar
    # S, TP y TL de E.030 (2026) en S2 y S3 (`/api/e030/sitio`); la cimentación no lo usa.
    vs30_m_s: float | None = Field(default=None, gt=0)
    # EL suelo del proyecto (DI-1: uno solo). Los mismos datos que `SoilInput` hoy.
    suelo: SoilInput


# ---------------------------------------------------------------- elementos


class Rectangulo(_Estricto):
    """Un rectángulo en ejes LOCALES del elemento, por su centro y sus lados."""

    cx_m: float = 0.0
    cy_m: float = 0.0
    bx_m: float = Field(gt=0)
    by_m: float = Field(gt=0)


class Seccion(_Estricto):
    """Sección del elemento en sus ejes locales (antes de girar θ).

    Columna y placa: un rectángulo `bx_m × by_m` centrado en el punto del elemento.
    Placa en L: dos alas rectangulares declaradas, situadas respecto del punto del
    elemento —que es el punto al que se refieren sus cargas—. El programa no infiere el
    espesor ni las proporciones de un ala."""

    forma: ColumnShape | Literal["L", "sin_seccion"] = "rectangular"
    bx_m: float | None = Field(default=None, ge=0)
    by_m: float | None = Field(default=None, ge=0)
    alas: list[Rectangulo] | None = None

    @model_validator(mode="after")
    def _coherente(self) -> "Seccion":
        if self.forma == 'sin_seccion':
            if self.bx_m != 0 or self.by_m != 0 or self.alas is not None:
                raise ValueError('Un apoyo sin sección lleva bx=by=0 y no tiene alas.')
            return self
        if self.forma == "L":
            if self.alas is None or len(self.alas) != 2:
                raise ValueError("Una sección en L se declara con sus dos alas.")
            if self.bx_m is not None or self.by_m is not None:
                raise ValueError("Una sección en L no lleva bx_m ni by_m: la definen sus alas.")
            if geometria.distancia_entre_convexos(*(_rect_local(a) for a in self.alas)) > 0:
                raise ValueError("Las dos alas de una sección en L deben tocarse.")
            return self
        if self.alas is not None:
            raise ValueError("Solo una sección en L lleva alas.")
        if self.bx_m is None or self.by_m is None:
            raise ValueError("Una sección rectangular o cuadrada necesita bx_m y by_m.")
        if min(self.bx_m, self.by_m) <= 0:
            raise ValueError('Una sección rectangular o cuadrada necesita dimensiones positivas.')
        if self.forma == "cuadrada" and not math.isclose(self.bx_m, self.by_m, rel_tol=1e-12):
            raise ValueError("Una sección cuadrada tiene bx_m igual a by_m.")
        return self

    def rectangulos_locales(self) -> list[Rectangulo]:
        if self.forma == 'sin_seccion':
            return []
        if self.forma == "L":
            return list(self.alas or [])
        return [Rectangulo(bx_m=self.bx_m, by_m=self.by_m)]


def _rect_local(r: Rectangulo) -> list[geometria.Punto]:
    return geometria.rectangulo(r.cx_m, r.cy_m, r.bx_m, r.by_m)


TipoCarga = Literal["CM", "CV", "SX", "SY"]

# Correspondencia con `LoadCaseInput` de la API: la de la pantalla de cargas por tipo.
CASO_API_POR_TIPO: dict[str, tuple[str, str | None]] = {
    "CM": ("CM", None),
    "CV": ("CV", None),
    "SX": ("CS", "RESISTENCIA"),
    "SY": ("CS", "RESISTENCIA"),
}


class OrigenEtabs(_Estricto):
    """De dónde sale una carga leída de ETABS (C1 la completa)."""

    version: Literal["16", "22"]
    archivo: str = ""
    casos: list[str] = Field(min_length=1, description="Casos o patrones de ETABS que forman esta carga")
    apoyos: list[str] = Field(min_length=1, description="Apoyos de ETABS asignados al elemento")
    leido_en: datetime | None = None
    referencias_modales: list[str] = Field(default_factory=list,
        description="Combinación, caso y modo seleccionados, conservados como procedencia documental")


class OrigenArchivo(_Estricto):
    fuentes: list[dict[str, str]] = Field(min_length=1)
    casos: list[str] = Field(min_length=1)
    apoyos: list[str] = Field(min_length=1)
    leido_en: datetime
    referencia: str


class CargaPorTipo(_Estricto):
    """Una carga sin factorizar del elemento, en el punto del elemento y en ejes del proyecto.

    `Mx_kNm` es el momento que desplaza la resultante a lo largo de X (ex = Mx/Q,
    E.050 art. 28.1, `docs/convenciones_ejes.md`), no el momento alrededor del eje X.
    SX y SY están a nivel de RESISTENCIA (DI-9)."""

    tipo: TipoCarga
    P_kN: float = 0.0
    Mx_kNm: float = 0.0
    My_kNm: float = 0.0
    Hx_kN: float = 0.0
    Hy_kN: float = 0.0
    origen: Literal["manual", "etabs", "archivo"] = "manual"
    etabs: OrigenEtabs | None = None
    archivo: OrigenArchivo | None = None

    @model_validator(mode="after")
    def _origen(self) -> "CargaPorTipo":
        if (self.origen == "etabs") != (self.etabs is not None):
            raise ValueError("Una carga de ETABS lleva su origen `etabs`, y una manual no lo lleva.")
        if (self.origen == 'archivo') != (self.archivo is not None):
            raise ValueError('Una carga de archivo conserva sus fuentes, casos, apoyos y referencia.')
        return self


class Elemento(_Estricto):
    id: str = Field(min_length=1)
    tipo: Literal["columna", "placa", "placa_L", "muro", "apoyo_sin_seccion"]
    seccion: Seccion
    x_m: float
    y_m: float
    theta_deg: float = 0.0
    cargas: list[CargaPorTipo] = Field(default_factory=list)
    vertical_bar: str | None = None
    vertical_bar_hooked: bool | None = None
    vertical_bar_origin: Literal['proyectista', 'supuesto_agente'] | None = None
    vertical_bar_hooked_origin: Literal['proyectista', 'supuesto_agente'] | None = None
    confinado: bool | None = None
    linea_fuente: str | None = None
    clave_importacion: str | None = None
    tension_punching_declared: bool = False

    @model_validator(mode="after")
    def _coherente(self) -> "Elemento":
        # P12-5: misma designación del catálogo y contrato que la API; sin inferir datos.
        SupportedElementInput(element_type=self.tipo_motor, vertical_bar=self.vertical_bar, vertical_bar_hooked=self.vertical_bar_hooked)
        if (self.tipo == 'apoyo_sin_seccion') != (self.seccion.forma == 'sin_seccion'):
            raise ValueError('Solo el apoyo sin sección lleva sección nula.')
        if self.tipo == 'apoyo_sin_seccion' and (self.vertical_bar is not None or self.vertical_bar_hooked is not None):
            raise ValueError('Un apoyo sin sección es una carga: no tiene barra ni gancho.')
        if self.tipo == 'muro' and (self.seccion.forma != 'rectangular' or self.seccion.bx_m == self.seccion.by_m):
            raise ValueError('El muro de albañilería es rectangular con espesor menor que su longitud.')
        if self.confinado is not None and self.tipo != 'muro':
            raise ValueError('La declaración confinado corresponde al muro de albañilería.')
        if (self.tipo == "placa_L") != (self.seccion.forma == "L"):
            raise ValueError(f"El elemento {self.id}: una placa en L, y solo ella, tiene sección en L.")
        tipos = [c.tipo for c in self.cargas]
        if len(set(tipos)) != len(tipos):
            raise ValueError(f"El elemento {self.id} repite un tipo de carga.")
        return self

    def huellas(self) -> list[list[geometria.Punto]]:
        """Rectángulos de la sección en coordenadas del proyecto."""
        c, s = math.cos(math.radians(self.theta_deg)), math.sin(math.radians(self.theta_deg))
        return [
            geometria.rectangulo(self.x_m + r.cx_m * c - r.cy_m * s, self.y_m + r.cx_m * s + r.cy_m * c,
                                 r.bx_m, r.by_m, self.theta_deg)
            for r in self.seccion.rectangulos_locales()
        ]

    @property
    def tipo_motor(self) -> str:
        return {'placa': 'PLACA', 'muro': 'MURO_ALBANILERIA',
                'apoyo_sin_seccion': 'APOYO_SIN_SECCION'}.get(self.tipo, 'COLUMNA')

    @property
    def fuera_de_alcance(self) -> bool:
        """P12-1: placa rectangular admitida; P12-10 a P12-13 siguen pendientes."""
        return self.tipo == "placa_L"


# ------------------------------------------------------------------- grupos


class Propuesta(_Estricto):
    """Quién propuso el grupo y por qué."""

    origen: Literal["proyectista", "regla", "agente", "migracion_v1"]
    regla: Literal["R1", "R2", "R3", "T1", "T3", "T4", "T5"] | None = None
    justificacion: str = ""
    propuesto_en: datetime | None = None

    @model_validator(mode="after")
    def _regla(self) -> "Propuesta":
        if (self.origen == "regla") != (self.regla is not None):
            raise ValueError("Una propuesta de regla nombra su regla R1–R3 o T1/T3/T4 de planta total, y solo ella.")
        return self


class Aprobacion(_Estricto):
    estado: Literal["pendiente", "aprobado", "rechazado"] = "pendiente"
    decidido_en: datetime | None = None
    nota: str = ""

    @model_validator(mode="after")
    def _fecha(self) -> "Aprobacion":
        if self.estado != "pendiente" and self.decidido_en is None:
            raise ValueError("Una aprobación o un rechazo llevan su fecha.")
        return self


class Grupo(_Estricto):
    """Una cimentación del proyecto: sus elementos, su tipología y su petición.

    `miembros` va en el orden de la petición: el de `columns` en la combinada y
    [exterior, interior] en la conectada. En corrida, los miembros siguen siendo elementos
    físicos; los paños importados se expanden en sus nudos originales al derivar la petición."""

    id: str = Field(min_length=1)
    tipologia: Tipologia
    miembros: list[str] = Field(min_length=1)
    propuesta: Propuesta
    aprobacion: Aprobacion = Field(default_factory=Aprobacion)
    peticion: dict[str, Any]
    alternativa_elegida: str | None = None

    @model_validator(mode="after")
    def _coherente(self) -> "Grupo":
        if len(set(self.miembros)) != len(self.miembros):
            raise ValueError(f"El grupo {self.id} repite un miembro.")
        minimo, maximo = MIEMBROS_POR_TIPOLOGIA[self.tipologia]
        if len(self.miembros) < minimo or (maximo is not None and len(self.miembros) > maximo):
            cuantos = f"{minimo}" if minimo == maximo else f"{minimo} o más"
            raise ValueError(f"El grupo {self.id} ({self.tipologia}) necesita {cuantos} miembros.")
        peticion = self.peticion_validada()
        if self.tipologia != 'corrida' and self.peticion.get('strip') is not None:
            raise ValueError('La petición con strip pertenece a corrida; no se procesa como combinada.')
        columnas = {
            "aislada": 1,
            "combinada": len(getattr(peticion, "columns", [])),
            "conectada": 2,
            "corrida": len(self.miembros),  # los paños se expanden en nudos fuente
            "doble_lindero": len(self.miembros),
            "grupo_zapatas": len(self.miembros),  # cada miembro es columna de una zapata o carga del sistema
        }[self.tipologia]
        if columnas != len(self.miembros):
            raise ValueError(
                f"El grupo {self.id} tiene {len(self.miembros)} miembros y su petición {columnas} columnas."
            )
        return self

    def peticion_validada(self) -> BaseModel:
        """La petición validada por su DTO. Es una COPIA: lo que se guarda es `peticion`."""
        return PETICION_POR_TIPOLOGIA[self.tipologia].model_validate(self.peticion)


# --------------------------------------------------------- criterios y registro


class Criterios(_Estricto):
    """Datos que declara el proyectista para las herramientas de planta. Sin valores por
    defecto escritos en el archivo: hasta que se declaran, las herramientas que los necesitan
    los piden, salvo la holgura mínima, que tiene criterio del programa."""

    # DI-11, y umbral de R1 (DI-4): «queda a menos de la holgura». None = 0,10 m, criterio del
    # programa por decisión del proyectista (2026-11-03): `verificaciones.holgura_minima_m`.
    holgura_minima_m: float | None = Field(
        default=None, ge=0, description="DI-11 y DI-4 R1. None = 0,10 m, criterio del programa (2026-11-03).")
    # DI-4, R2 y R3: hasta qué distancia se busca el vecino interior perpendicular al lindero.
    distancia_busqueda_vecino_m: float | None = Field(default=None, gt=0, description="DI-4 R2 y R3")
    tolerancia_asignacion_etabs_m: float | None = Field(
        default=None, gt=0,
        description="DI-10. None = 0,05 m, criterio del programa declarado.",
    )


class EntradaRegistro(_Estricto):
    """Una propuesta (del agente, de una regla o del proyectista) y su respuesta."""

    id: str = Field(min_length=1)
    fecha: datetime
    autor: Literal["agente", "regla", "proyectista"]
    accion: str = Field(min_length=1)
    resumen: str = ""
    justificacion: str = ""
    respuesta: Literal["pendiente", "aceptada", "rechazada"] = "pendiente"
    respondida_en: datetime | None = None


class OrigenV1(_Estricto):
    """Lo que hace falta para devolver un proyecto migrado a su archivo v1 exacto."""

    tipologia: Tipologia
    guardado_en: Any = None
    claves_cabecera: list[str] = Field(default_factory=list)
    notas: list[str] = Field(default_factory=list)


# ----------------------------------------------------------------- proyecto


class Proyecto(_Estricto):
    formato: Literal["zapata-proyecto"] = FORMATO
    version: Literal[2] = VERSION
    nombre: str = "Proyecto sin nombre"
    guardado_en: datetime | None = None
    unidades: UnitsInput = Field(default_factory=UnitsInput)
    materiales: MaterialsInput
    terreno: Terreno
    revision_lindero: RevisionLindero | None = None
    elementos: list[Elemento] = Field(default_factory=list)
    grupos: list[Grupo] = Field(default_factory=list)
    criterios: Criterios = Field(default_factory=Criterios)
    registro: list[EntradaRegistro] = Field(default_factory=list)
    # Lo que el proyectista declara UNA VEZ por tipología para las alternativas de prueba que
    # aún no son grupos (candidatas, comparador): la parte de la petición que es del grupo
    # —búsqueda, ganchos, viga, declaraciones de la conectada—. Lo derivado de los elementos
    # y del lote se escribe encima. Sin plantilla, el comparador dice qué falta; no lo completa.
    plantillas: dict[Tipologia, dict[str, Any]] = Field(default_factory=dict)
    # Solo en proyectos migrados: un v1 no guardaba lote ni posiciones en planta.
    origen_v1: OrigenV1 | None = None

    @model_validator(mode="after")
    def _coherente(self) -> "Proyecto":
        errores: list[str] = []
        if self.terreno.lote is None and self.origen_v1 is None:
            errores.append("El proyecto necesita el polígono del lote.")

        ids = [e.id for e in self.elementos]
        repetidos = sorted({i for i in ids if ids.count(i) > 1})
        if repetidos:
            errores.append(f"Identificadores de elemento repetidos: {repetidos}.")
        por_id = {e.id: e for e in self.elementos}

        gids = [g.id for g in self.grupos]
        if len(set(gids)) != len(gids):
            errores.append("Identificadores de grupo repetidos.")
        aprobados_por_elemento: dict[str, list[str]] = {}
        for g in self.grupos:
            faltan = [m for m in g.miembros if m not in por_id]
            if faltan:
                errores.append(f"El grupo {g.id} nombra elementos que no existen: {faltan}.")
            placas = [m for m in g.miembros if m in por_id and por_id[m].fuera_de_alcance]
            if placas:
                errores.append(
                    f"El grupo {g.id} incluye placas en L {placas}: están fuera de alcance (P12-10 a P12-13), "
                    "se dibujan y se leen sus cargas pero no se diseñan."
                )
            # En el grupo de zapatas el apoyo sin sección no es una columna: es una carga que descansa en una viga (R-A).
            if g.tipologia not in ('combinada', 'corrida', 'grupo_zapatas') and any(por_id[m].tipo == 'apoyo_sin_seccion' for m in g.miembros if m in por_id):
                errores.append(f'El grupo {g.id}: un apoyo sin sección solo se admite en combinada (S1 A).')
            if g.aprobacion.estado == "aprobado":
                for m in g.miembros:
                    aprobados_por_elemento.setdefault(m, []).append(g.id)
            errores.extend(self._mismos_datos_de_proyecto(g))
            if not faltan and not placas:
                errores.extend(
                    f"El grupo {g.id} no casa con sus elementos o con el lote — {d}."
                    for d in derivacion.diferencias(self, g.tipologia, g.miembros, g.peticion, g.peticion_validada())
                )
        for elemento, grupos in aprobados_por_elemento.items():
            if len(grupos) > 1:
                errores.append(f"El elemento {elemento} está en más de un grupo aprobado: {grupos}.")

        if self.terreno.lote is not None:
            lote = self.terreno.lote.puntos()
            for e in self.elementos:
                if e.tipo == 'apoyo_sin_seccion' and not geometria.punto_en_poligono((e.x_m,e.y_m),lote):
                    errores.append(f'El apoyo {e.id} queda fuera del lote.')
                if not all(geometria.convexo_dentro_de_poligono(h, lote) for h in e.huellas()):
                    errores.append(f"El elemento {e.id} queda fuera del lote.")
        for i, a in enumerate(self.elementos):
            for b in self.elementos[i + 1:]:
                if any(geometria.convexos_se_superponen(ha, hb) for ha in a.huellas() for hb in b.huellas()):
                    errores.append(f"Los elementos {a.id} y {b.id} se superponen.")
        if errores:
            raise ValueError(" ".join(errores))
        return self

    def _mismos_datos_de_proyecto(self, g: Grupo) -> list[str]:
        """DI-1: un suelo, unos materiales y unas unidades por proyecto.

        Se comparan las secciones de la petición TAL COMO SE GUARDAN, validadas cada una
        por su DTO: no la petición entera, cuyo validador activa la reducción sísmica en
        la copia del suelo."""
        errores = []
        for clave, modelo, propio, nombre in (
            ("soil", SoilInput, self.terreno.suelo, "suelo"),
            ("materials", MaterialsInput, self.materiales, "materiales"),
            ("units", UnitsInput, self.unidades, "unidades"),
        ):
            crudo = g.peticion.get(clave, {} if clave == "units" else None)
            if crudo is None:
                continue  # la validación de la petición ya lo rechazó
            if modelo.model_validate(crudo).model_dump() != propio.model_dump():
                errores.append(
                    f"La petición del grupo {g.id} declara otros {nombre} que el proyecto: "
                    "el proyecto tiene uno solo (DI-1)."
                )
        return errores

    def elemento(self, id_: str) -> Elemento:
        for e in self.elementos:
            if e.id == id_:
                return e
        raise KeyError(id_)


# ------------------------------------------------------------- archivo y v1


def abrir(datos: dict) -> Proyecto:
    """Abre un archivo de proyecto: v2 tal cual, v1 migrado a un proyecto de un grupo."""
    if not isinstance(datos, dict) or datos.get("formato") != FORMATO:
        raise ValueError("El archivo no es un proyecto de este programa (falta la marca de formato).")
    if datos.get("version") == 1:
        return migrar_v1(datos)
    if datos.get("version") == VERSION:
        return Proyecto.model_validate(datos)
    raise ValueError(f"Formato de proyecto {datos.get('version')!r} desconocido.")


def guardar(proyecto: Proyecto) -> dict:
    """El contenido del archivo v2. Sin resultados: se recalculan desde las peticiones."""
    return proyecto.model_dump(mode="json")


def migrar_v1(datos: dict) -> Proyecto:
    """Un archivo v1 (`ui/src/lib/project.ts`) como proyecto de un grupo (DI-1).

    La petición pasa LITERAL al grupo. Los elementos se derivan de ella sin inventar
    nada: un v1 no tiene planta, de modo que la primera columna queda en el origen y las
    demás a la distancia que declara la petición (posiciones RELATIVAS, dichas en
    `origen_v1.notas`); y no tiene lote, de modo que `terreno.lote` queda vacío hasta que
    el proyectista lo dibuje."""
    tipologia = datos.get("tipologia")
    if tipologia == "viga":
        raise ValueError(
            "Un proyecto de viga de conexión no es una cimentación en planta: se abre en el "
            "diseño individual (DI-2)."
        )
    if tipologia in ('doble_lindero', 'grupo_zapatas'):
        raise ValueError('Este sistema se conserva como proyecto v2; su petición independiente no es un archivo v1.')
    if tipologia not in PETICION_POR_TIPOLOGIA:
        raise ValueError(f"El archivo dice ser de la tipología «{tipologia}», que no existe.")
    peticion = datos.get("peticion")
    if not isinstance(peticion, dict):
        raise ValueError("El archivo no contiene ninguna petición.")
    tipologia_original = tipologia
    if tipologia == 'combinada' and peticion.get('strip') is not None:
        tipologia = 'corrida'  # compatibilidad con el archivo individual de 022dbff
    try:
        validada = PETICION_POR_TIPOLOGIA[tipologia].model_validate(peticion)
    except ValidationError as exc:
        raise ValueError(f"La petición v1 no es válida para la tipología {tipologia}: {exc}") from exc

    notas: list[str] = [
        "Proyecto migrado de un archivo v1: no tenía lote ni posiciones en planta. Las "
        "posiciones de los elementos son RELATIVAS, con la primera columna en el origen.",
    ]
    elementos = _elementos_v1(tipologia, validada, notas)
    grupo = Grupo(
        id="G1",
        tipologia=tipologia,
        miembros=[e.id for e in elementos],
        propuesta=Propuesta(origen="migracion_v1", justificacion="Archivo v1 de una sola cimentación."),
        peticion=peticion,
    )
    return Proyecto(
        nombre=validada.project_name,
        unidades=UnitsInput.model_validate(peticion.get("units", {})),
        materiales=MaterialsInput.model_validate(peticion["materials"]),
        terreno=Terreno(suelo=SoilInput.model_validate(peticion["soil"])),
        elementos=elementos,
        grupos=[grupo],
        origen_v1=OrigenV1(
            tipologia=tipologia_original,
            guardado_en=datos.get("guardado_en"),
            claves_cabecera=[k for k in datos if k != "peticion"],
            notas=notas,
        ),
    )


def exportar_v1(proyecto: Proyecto) -> dict:
    """El archivo v1 del que salió un proyecto migrado, idéntico. Prueba de ida y vuelta."""
    if proyecto.origen_v1 is None or len(proyecto.grupos) != 1:
        raise ValueError("Solo un proyecto migrado de v1, con su único grupo, vuelve a v1.")
    cabecera = {"formato": FORMATO, "version": 1, "tipologia": proyecto.origen_v1.tipologia,
                "guardado_en": proyecto.origen_v1.guardado_en}
    salida = {k: cabecera[k] for k in proyecto.origen_v1.claves_cabecera if k in cabecera}
    salida["peticion"] = proyecto.grupos[0].peticion
    return salida


def _cargas_por_tipo(casos, elemento: str, notas: list[str]) -> list[CargaPorTipo]:
    """Las cargas del elemento, solo si los casos son exactamente los de «cargas por tipo».

    Cualquier otra declaración (combinaciones directas, otros nombres o tipos) no se
    reinterpreta: la petición del grupo las conserva intactas, y el elemento queda sin
    cargas por tipo, con una nota que lo dice."""
    if not casos:
        notas.append(f"{elemento}: cargas en modo directo; quedan en la petición del grupo.")
        return []
    cargas = []
    for caso in casos:
        esperado = CASO_API_POR_TIPO.get(caso.name)
        if esperado is None or (caso.kind, caso.level) != esperado:
            notas.append(
                f"{elemento}: el caso «{caso.name}» ({caso.kind}) no es uno de CM, CV, SX o SY "
                "por tipo; las cargas quedan en la petición del grupo."
            )
            return []
        cargas.append(CargaPorTipo(tipo=caso.name, P_kN=caso.P_kN, Mx_kNm=caso.Mx_kNm,
                                   My_kNm=caso.My_kNm, Hx_kN=caso.Hx_kN, Hy_kN=caso.Hy_kN))
    return cargas


def _seccion(col) -> Seccion:
    if col.element_type == 'APOYO_SIN_SECCION':
        return Seccion(forma='sin_seccion',bx_m=0,by_m=0)
    return Seccion(forma=col.shape, bx_m=col.bx_m, by_m=col.by_m)


def _soportado(col) -> dict:
    """Conserva en la migración v1 el tipo y los datos de anclaje declarados."""
    return {"tension_punching_declared":col.tension_punching_declared,
            "tipo": {'PLACA':'placa','MURO_ALBANILERIA':'muro','APOYO_SIN_SECCION':'apoyo_sin_seccion'}.get(col.element_type,'columna'),
            "vertical_bar": col.vertical_bar, "vertical_bar_hooked": col.vertical_bar_hooked}


def _ids(etiquetas: list[str]) -> list[str]:
    limpias = [e.strip() for e in etiquetas]
    if all(limpias) and len(set(limpias)) == len(limpias):
        return limpias
    return [f"E{i}" for i in range(1, len(etiquetas) + 1)]


def _elementos_v1(tipologia: str, req, notas: list[str]) -> list[Elemento]:
    if tipologia == "aislada":
        return [Elemento(id="C1", **_soportado(req.column), seccion=_seccion(req.column), x_m=0.0, y_m=0.0,
                         cargas=_cargas_por_tipo(req.load_cases, "C1", notas))]
    if tipologia in ("combinada", "corrida"):
        eje = req.search.longitudinal_direction
        ids = _ids([c.label for c in req.columns])
        salida = []
        for id_, c in zip(ids, req.columns):
            # Igual que el motor: con el eje longitudinal en Y, el desplazamiento transversal es X.
            x, y = ((c.distance_from_first_m, c.transverse_offset_m) if eje == "X"
                    else (c.transverse_offset_m, c.distance_from_first_m))
            salida.append(Elemento(id=id_, **_soportado(c), seccion=_seccion(c), x_m=x, y_m=y,
                                   cargas=_cargas_por_tipo(c.load_cases, id_, notas)))
        return salida
    # Conectada: la interior, hacia el interior desde el lindero (s positiva, CLAUDE.md §10).
    ids = _ids([req.exterior.label, req.interior.label])
    hacia_interior = -1.0 if req.anchor.edge in ("X_MAX", "Y_MAX") else 1.0
    d = hacia_interior * req.axis_distance_m
    xi, yi = (d, 0.0) if req.longitudinal_axis == "X" else (0.0, d)
    return [
        Elemento(id=ids[0], **_soportado(req.exterior), seccion=_seccion(req.exterior), x_m=0.0, y_m=0.0,
                 cargas=_cargas_por_tipo(req.exterior.load_cases, ids[0], notas)),
        Elemento(id=ids[1], **_soportado(req.interior), seccion=_seccion(req.interior), x_m=xi, y_m=yi,
                 cargas=_cargas_por_tipo(req.interior.load_cases, ids[1], notas)),
    ]


def ahora() -> datetime:
    return datetime.now(timezone.utc)
