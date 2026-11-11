"""Doble lindero: dos corridas en linderos opuestos unidas por vigas (Fase 13, paso 5).

Decisiones del proyectista: D13-4 A, y L1 A, L2 A y L3 A del 2026-11-08
(`docs/fase13_paso5_doble_lindero.md`). Es hipótesis de modelación, no norma.

EL MODELO
=========
Cada viga une dos tramos tributarios, uno de cada corrida, y se resuelve como una conectada
`CUERPO_RIGIDO` plana con la misma recta de presión sobre las dos huellas (L1 A, `connected_statics`).
De ahí salen la carga y el momento que la viga le entrega a cada tramo. La corrida entera recibe esa
diferencia como una carga SIN SECCIÓN en el eje de la viga, y se verifica con el solver de la corrida
(L2 A): el reparto a lo largo, la presión pico y el acero siguen siendo suyos. La viga se diseña con
el motor existente. El ancho B es uno por línea.

Esa carga no punzona, porque no es una columna: si se sumara a la columna, su momento se leería como
momento transferido por la columna, y lo transfiere la viga.

LA TORSIÓN (L3 A)
=================
Entre dos vigas, el par del muro descentrado llega a la viga por torsión de la corrida. El motor no
tiene diseño a torsión en zapatas: se compara Tu con φ·Tth (E.060 §11.6.4.1). Por debajo se permite
despreciarla, PASS. Por encima queda NO VERIFICADO con TBD-C17, nunca FAIL, porque superar el umbral
no es un incumplimiento demostrado: es que hace falta un diseño que el motor no tiene.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict, Field, model_validator

from engine.analysis.connected_statics import correct_loads, distribute_couple
from engine.analysis.connecting_beam_statics import ConnectingBeamStatics, solve_connecting_beam
from engine.beam.connecting_beam import ConnectingBeamResult, SeismicContext, design_connecting_beam
from engine.codes.base import IConcreteCode
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
from engine.domain.connected_layout import (
    AnalysisModel,
    BeamSelfWeightMode,
    ConnectedElement,
    ConnectedFootingLayout,
    ConnectingBeamSpec,
    CoupleTransferMode,
    EdgeAnchor,
)
from engine.domain.loads import (
    ComponentAction,
    LoadCaseSet,
    LoadCombination,
    LoadCombinationType,
    LoadComposition,
)
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import SoilProfile
from engine.beam.beam_depth_search import (
    BeamDepthSearch,
    effective_depth_m,
    initial_depth_m,
    one_layer,
    stirrup_m,
)
from engine.beam.beam_trace import build_beam_trace
from engine.foundation.combined_solver import CombinedFootingResult, solve_combined_footing
from engine.domain.search_parameters import DepthSearchParameters
from engine.foundation.connected_solver import _system_trace
from engine.foundation.depth_solver import evaluate_candidate
from engine.foundation.self_weight import compute_self_weight
from engine.foundation.strip_footing import StripDeclaration
from engine.foundation.unilateral_contact import ContactFieldImpossible, solve_unilateral_contact
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.results.calculation_trace import CalculationTrace, CalculationTraceEntry
from engine.results.footing_candidate import FootingCandidate
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import ContactPressureModel

BEAM_NODE = Column(shape="cuadrada", bx_m=0.0, by_m=0.0, element_type="APOYO_SIN_SECCION")
TBD_TORSION = "TBD-C17"
# E.060 §11.6.2: los valores de √f'c de torsión no deben exceder de 8,3 MPa.
SQRT_FC_TORSION_LIMIT_MPA = 8.3

EJE_POR_EJE_NOTE = (
    "D13-4 A y L2 A (decisiones del proyectista): corridas en una dirección y vigas en la otra forman "
    "una parrilla, y se resuelve eje por eje, con el tramo tributario de la corrida como zapata de "
    "cada extremo. Es hipótesis de modelación, no norma."
)
REACTION_NOTE = (
    "L6 A (decisión del proyectista): la carga vertical de cada eje es la reacción de la corrida sobre "
    "su tramo, según el contacto a lo largo (D13-3 A), menos el peso del tramo; el vuelco del muro en su "
    "plano lo resuelve la continuidad, no cada tramo solo. El momento transversal sigue siendo el de sus "
    "cargas, sobre el eje de la corrida. Una sola pasada: esa reacción se calcula sin excentricidad "
    "transversal y sin lo que la viga le devuelve a la corrida."
)
REDISTRIBUTION_CASE = "reparto a lo largo de la corrida"
REDISTRIBUTION_KIND = "REPARTO"
TORSION_NOTE = (
    "L3 A (decisión del proyectista): Tu en el eje de la viga, sumando los momentos de las cargas del "
    "lado y descontando la parte del momento de la reacción proporcional a la longitud de ese lado. "
    "Supone esa reacción uniforme a lo largo del tramo y no aprovecha la sección crítica a d de la "
    "cara. Las cargas sobre el eje de la viga no entran: van directamente a ella."
)


class LineSide(BaseModel):
    """Una línea del sistema, en la geometría del candidato.

    Una corrida en su lindero (`edge` X_MIN, X_MAX, Y_MIN o Y_MAX, con `strip`), o una combinada interior
    en el extremo de las vigas (V3 A, 2026-11-10): `edge` es solo el eje de las vigas, «X» o «Y», sin
    lindero en esa dirección, y no lleva `strip`."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    strip: StripDeclaration | None = None
    layout: CombinedFootingLayout
    h_m: float = Field(..., gt=0)
    edge: str = Field(..., description="Borde junto al lindero, o solo el eje de las vigas en una combinada interior")

    # Ganchos declarados de la parrilla inferior de una combinada interior: (longitudinal, transversal).
    bottom_hooks: tuple[str, str] = ("ninguno", "ninguno")

    @property
    def anchored(self) -> bool:
        return self.edge.endswith(("MIN", "MAX"))


class FarFootingSearch(BaseModel):
    """Rango de una zapata concéntrica sin dimensiones declaradas. Cuadrada en planta."""

    side_min_m: float = Field(default=1.0, gt=0)
    side_max_m: float = Field(default=3.0, gt=0)
    side_step_m: float = Field(default=0.2, gt=0)
    h_min_m: float = Field(default=0.5, gt=0)
    h_max_m: float = Field(default=0.8, gt=0)
    h_step_m: float = Field(default=0.1, gt=0)

    def candidates(self) -> list[tuple[float, float]]:
        """(lado, peralte), de menor a mayor volumen."""
        def rango(lo: float, hi: float, paso: float) -> list[float]:
            n = int((hi - lo) / paso + 1e-9)
            return [round(lo + i * paso, 9) for i in range(n + 1)]

        return sorted(
            ((s, h) for s in rango(self.side_min_m, self.side_max_m, self.side_step_m)
             for h in rango(self.h_min_m, self.h_max_m, self.h_step_m)),
            key=lambda c: (c[0] ** 2 * c[1], c[0]),
        )


FAR_SEARCH_NOTE = (
    "Las zapatas concéntricas sin dimensiones declaradas se buscan cuadradas: para cada geometría de "
    "corrida, la de menor volumen cuyo eje no despegue y que no falle. Es heurística de búsqueda, no un "
    "criterio de diseño: cada una se verifica igual."
)


class FarFooting(BaseModel):
    """La zapata concéntrica del otro extremo, cuando la viga no llega a la otra corrida.

    D13-4 A: en los ejes 1 y 2 la viga va de la corrida a la columna interior. Si sus dimensiones se
    declaran, el motor las verifica con las cargas corregidas. Si no, las busca (`FarFootingSearch`)."""

    label: str = Field(..., min_length=1)
    column: Column
    loads: LoadCaseSet
    B_m: float | None = Field(default=None, gt=0)
    L_m: float | None = Field(default=None, gt=0)
    h_m: float | None = Field(default=None, gt=0)
    hook_type_x: str = "ninguno"
    hook_type_y: str = "ninguno"
    top_hook_type_x: str = "ninguno"
    top_hook_type_y: str = "ninguno"


class BeamCrossing(BaseModel):
    """Un elemento interior en planta, para revisar si la viga le pasa por encima o a través (L8).

    Coordenadas respecto de la viga: `s_m` a lo largo, desde el eje de la columna de su primer extremo y
    hacia el otro; `t_m`, perpendicular a su eje. Los lados son los del elemento: la columna, o su
    zapata si la tiene. El motor no conoce los demás elementos del proyecto: se los dice la petición."""

    label: str = Field(..., min_length=1)
    s_m: float
    t_m: float = 0.0
    size_along_m: float = Field(..., gt=0)
    size_across_m: float = Field(..., gt=0)


class BeamTie(BaseModel):
    """Una viga que corre transversal a las corridas, por el eje de sus columnas.

    O une las dos corridas (`column_a` y `column_b`), o una corrida con una zapata concéntrica
    (`far_footing` y una sola columna)."""

    label: str = Field(..., min_length=1)
    column_a: str | None = None
    column_b: str | None = None
    far_footing: FarFooting | None = None
    # V3 A: el otro extremo es la columna `far_column` de la combinada interior `far_line`.
    far_line: str | None = None
    far_column: str | None = None
    axis_distance_m: float = Field(..., gt=0)
    beam: ConnectingBeamSpec
    crossings: list[BeamCrossing] = Field(default_factory=list)
    # V2 (2026-11-09): con búsqueda, h y d de `beam` se sustituyen por los del primer peralte que verifica.
    depth_search: BeamDepthSearch | None = None
    # V3-e y V3-f (2026-11-10): el eje une las dos corridas pasando por la combinada `via_line`. `via_columns`
    # son su columna del lado de a y la del lado de b; `via_distance_m`, de column_a a la primera, por el eje.
    via_line: str | None = None
    via_columns: tuple[str, str] | None = None
    via_distance_m: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _extremos(self) -> "BeamTie":
        via = (self.via_line, self.via_columns, self.via_distance_m)
        if any(x is not None for x in via):
            if any(x is None for x in via):
                raise ValueError(
                    f"Viga {self.label}: el paso por una combinada nombra su línea, sus dos columnas y la distancia."
                )
            if (self.column_a is None or self.column_b is None or self.far_footing is not None
                    or self.far_line is not None):
                raise ValueError(f"Viga {self.label}: un eje que pasa por una combinada une una columna de cada corrida.")
            if not self.via_distance_m < self.axis_distance_m:
                raise ValueError(f"Viga {self.label}: la combinada debe quedar entre las dos corridas.")
            if self.depth_search is not None:
                raise ValueError(
                    f"Viga {self.label}: la búsqueda del peralte no está implementada en un eje de tres huellas."
                )
            if self.beam.self_weight_mode is BeamSelfWeightMode.EXPLICITO:
                raise ValueError(
                    f"Viga {self.label}: el peso propio EXPLÍCITO de la viga no está implementado en un eje de tres "
                    "huellas. Declárelo en las cargas de columna o despréciselo."
                )
        n = sum(x is not None for x in (self.column_a, self.column_b))
        if (self.far_line is None) != (self.far_column is None):
            raise ValueError(f"Viga {self.label}: la combinada interior se nombra con su línea y su columna.")
        if self.far_line is not None and self.far_footing is not None:
            raise ValueError(f"Viga {self.label}: el otro extremo es una combinada o una zapata, no las dos.")
        lejano = self.far_footing is not None or self.far_line is not None
        if not lejano and n != 2:
            raise ValueError(f"Viga {self.label}: sin zapata concéntrica, debe nombrar una columna de cada corrida.")
        if lejano and n != 1:
            raise ValueError(f"Viga {self.label}: con zapata concéntrica, nombra una sola columna de corrida.")
        if self.far_footing is not None:
            dims = (self.far_footing.B_m, self.far_footing.L_m, self.far_footing.h_m)
            if any(d is None for d in dims) and any(d is not None for d in dims):
                raise ValueError(f"Viga {self.label}: declare las tres dimensiones de la zapata, o ninguna.")
        return self


@dataclass(frozen=True)
class Tramo:
    """Lo que le toca a una viga en una corrida. Longitudes en m."""

    column: ColumnOnFooting
    start_m: float
    end_m: float
    members: tuple[ColumnOnFooting, ...]
    shares: tuple[float, ...] = ()

    @property
    def length_m(self) -> float:
        return self.end_m - self.start_m

    def share_of(self, member: ColumnOnFooting) -> float:
        """La parte de ese elemento que le toca a este tramo: 1, o 1/2 si cae justo en el corte."""
        for m, parte in zip(self.members, self.shares or (1.0,) * len(self.members)):
            if m is member or m.label == member.label:
                return parte
        return 0.0


def tributary_tramos(layout: CombinedFootingLayout, column_labels: list[str]) -> list[Tramo]:
    """Parte la corrida entre sus vigas por los puntos medios, y sus extremos van a la viga más cercana.

    Los elementos se asignan por su posición. Uno justo en el punto medio se reparte por mitades: suele
    ser un segmento de muro entre dos columnas, reducido a su centro, y darlo entero a un tramo dobla
    la carga y la torsión de ese lado."""
    por_etiqueta = {c.label: c for c in layout.columns}
    faltan = [e for e in column_labels if e not in por_etiqueta]
    if faltan:
        raise ValueError(f"Las vigas nombran columnas que no están en la corrida: {faltan}.")
    columnas = sorted((por_etiqueta[e] for e in column_labels), key=layout.longitudinal_position_m)
    pos = [layout.longitudinal_position_m(c) for c in columnas]
    if any(b - a <= 1e-9 for a, b in zip(pos, pos[1:])):
        raise ValueError("Dos vigas de una misma corrida no pueden llegar al mismo punto.")
    cortes = [0.0] + [(a + b) / 2.0 for a, b in zip(pos, pos[1:])] + [layout.longitudinal_length_m]
    tramos = []
    for i, col in enumerate(columnas):
        ini, fin = cortes[i], cortes[i + 1]
        ultimo = i == len(columnas) - 1
        miembros, partes = [], []
        for c in layout.columns:
            s = layout.longitudinal_position_m(c)
            en_inicio = i > 0 and abs(s - ini) <= 1e-9
            en_fin = not ultimo and abs(s - fin) <= 1e-9
            if en_inicio or en_fin:
                miembros.append(c)
                partes.append(0.5)
            elif (i == 0 or s > ini) and (ultimo or s < fin):
                miembros.append(c)
                partes.append(1.0)
        tramos.append(Tramo(column=col, start_m=ini, end_m=fin, members=tuple(miembros), shares=tuple(partes)))
    return tramos


def _offset_t(layout: CombinedFootingLayout, c: ColumnOnFooting) -> float:
    return c.offset_y_m if layout.longitudinal_direction == "X" else c.offset_x_m


def _combo(c: ColumnOnFooting, nombre: str) -> LoadCombination:
    return next(k for k in c.loads.service + c.loads.factored if k.name == nombre)


def _momento_t(combo, eje_viga: str) -> float:
    return combo.Mx_kNm if eje_viga == "X" else combo.My_kNm


def _accion(comp: ComponentAction, eje_viga: str, P: float, M: float, factor_signo: float = 1.0) -> ComponentAction:
    """Un componente con solo P y el momento del eje de la viga. H no pasa por la viga."""
    return comp.model_copy(update={
        "P_kN": factor_signo * P,
        "Mx_kNm": factor_signo * M if eje_viga == "X" else 0.0,
        "My_kNm": factor_signo * M if eje_viga == "Y" else 0.0,
        "Hx_kN": 0.0, "Hy_kN": 0.0,
    })


def _factor_peso(combo: LoadCombination) -> float:
    """Factor del peso de la corrida en la combinación: el mismo criterio que D10C-1."""
    if combo.composition is None or combo.type is not LoadCombinationType.FACTORIZADA:
        return 1.0
    return combo.composition.dead_load_factor or 0.0


def tramo_reaction_kN(
    layout: CombinedFootingLayout, tramo: Tramo, nombre: str, W_total_kN: float,
) -> tuple[float, float]:
    """(reacción de la corrida sobre el tramo, peso factorizado del tramo), L6 A.

    El campo es el del contacto a lo largo: la resultante de TODOS los elementos, con su peso, y sin
    excentricidad transversal, que es la que restituyen las vigas."""
    a_lo_largo_x = layout.longitudinal_direction == "X"
    P = M = 0.0
    k = None
    for c in layout.columns:
        k = _combo(c, nombre)
        P += k.P_kN
        M += (k.Mx_kNm + k.P_kN * c.offset_x_m) if a_lo_largo_x else (k.My_kNm + k.P_kN * c.offset_y_m)
    Wu = _factor_peso(k) * W_total_kN
    Pt = P + Wu
    if Pt <= 0.0:
        raise ValueError(f"DESPEGUE: en «{nombre}» la corrida no tiene carga hacia abajo (P + W = {Pt:.2f} kN).")
    e = M / Pt
    try:
        campo = (
            solve_unilateral_contact(Pt, layout.B_m, layout.L_m, e, 0.0) if a_lo_largo_x
            else solve_unilateral_contact(Pt, layout.B_m, layout.L_m, 0.0, e)
        )
    except ContactFieldImpossible as exc:
        raise ValueError(f"DESPEGUE: en «{nombre}» la resultante cae fuera de la corrida: {exc}") from exc
    largo = layout.longitudinal_length_m
    s0, s1 = tramo.start_m - largo / 2.0, tramo.end_m - largo / 2.0
    R = (
        campo.force_over_rectangle(s0, s1, -layout.L_m / 2.0, layout.L_m / 2.0) if a_lo_largo_x
        else campo.force_over_rectangle(-layout.B_m / 2.0, layout.B_m / 2.0, s0, s1)
    )
    return R, Wu * tramo.length_m / largo


def tramo_loads(
    layout: CombinedFootingLayout, tramo: Tramo, eje_viga: str, W_total_kN: float | None = None,
) -> LoadCaseSet:
    """Lo que recibe el eje de su tramo, reducido al eje de su columna en la dirección de la viga.

    El momento es `M = Σ (M_j + P_j·t_j) − P·t_col`: una vez que la conectada le suma `P·offset` de la
    columna (E.050 28.1), queda el de las cargas del tramo sobre el eje de la corrida.

    Con `W_total_kN`, P es la reacción de la corrida sobre el tramo menos su peso (L6 A). Sin él, la
    suma de sus cargas directas.

    La diferencia con las cargas directas no es de ningún caso: va en una componente propia, que ni
    estabiliza ni se reduce con el sismo, porque con despegue a lo largo no es lineal en los casos."""
    t_col = _offset_t(layout, tramo.column)

    def una(nombre: str, tipo: LoadCombinationType) -> LoadCombination:
        base = _combo(tramo.column, nombre)
        P = M = 0.0
        comps: list[ComponentAction] = []
        hay_comp = False
        for c in tramo.members:
            k = _combo(c, nombre)
            brazo = _offset_t(layout, c) - t_col
            parte = tramo.share_of(c)
            P += parte * k.P_kN
            M += parte * (_momento_t(k, eje_viga) + k.P_kN * brazo)
            if k.composition is not None:
                hay_comp = True
                comps += [
                    _accion(g, eje_viga, parte * g.P_kN, parte * (_momento_t(g, eje_viga) + g.P_kN * brazo))
                    for g in k.composition.components
                ]
        if W_total_kN is not None:
            R, Wu = tramo_reaction_kN(layout, tramo, nombre, W_total_kN)
            P_eje = R - Wu
            diferencia = P_eje - P
            P = P_eje
            M -= diferencia * t_col
            if hay_comp:
                comps.append(ComponentAction(
                    case_name=REDISTRIBUTION_CASE, kind=REDISTRIBUTION_KIND, factor=1.0, P_kN=diferencia,
                    Mx_kNm=-diferencia * t_col if eje_viga == "X" else 0.0,
                    My_kNm=-diferencia * t_col if eje_viga == "Y" else 0.0,
                    Hx_kN=0.0, Hy_kN=0.0,
                ))
        composicion = None
        if hay_comp:
            composicion = LoadComposition(
                components=comps, dead_load_factor=base.composition.dead_load_factor,
            )
        campos = {"P_kN": P, "Mx_kNm": 0.0, "My_kNm": 0.0, "Hx_kN": 0.0, "Hy_kN": 0.0, "composition": composicion}
        campos["Mx_kNm" if eje_viga == "X" else "My_kNm"] = M
        return base.model_copy(update=campos)

    return LoadCaseSet(
        service=[una(k.name, LoadCombinationType.SERVICIO) for k in tramo.column.loads.service],
        factored=[una(k.name, LoadCombinationType.FACTORIZADA) for k in tramo.column.loads.factored],
    )


def _holgura(layout: CombinedFootingLayout, col: ColumnOnFooting, edge: str) -> float:
    """Distancia de la cara de la columna al borde de la corrida junto al lindero."""
    eje = edge[0]
    ancho = layout.B_m if eje == "X" else layout.L_m
    offset = col.offset_x_m if eje == "X" else col.offset_y_m
    lado = col.placement.column.bx_m if eje == "X" else col.placement.column.by_m
    signo = 1.0 if edge.endswith("MAX") else -1.0
    a = ancho / 2.0 - signo * offset
    return a - lado / 2.0


@dataclass(frozen=True)
class BeamStatics:
    """Una viga resuelta: su sistema plano, sus cargas corregidas y su diseño."""

    tie: BeamTie
    layout: ConnectedFootingLayout
    tramo_a: Tramo | None
    tramo_b: Tramo | None
    input_a: LoadCaseSet | None
    input_b: LoadCaseSet | None
    footprints: object
    corrected: object
    beam_statics: list[ConnectingBeamStatics]
    design: ConnectingBeamResult
    depth_entry: CalculationTraceEntry | None = None
    ends: tuple[str | None, str | None] = (None, None)


class LineDiscarded(ValueError):
    """Una corrida ya falla: en un barrido no hace falta resolver la otra para descartar el sistema."""

    def __init__(self, reasons: list[str]):
        super().__init__("; ".join(reasons))
        self.reasons = reasons


def _beam_system(
    tie: BeamTie, a: LineSide, b: LineSide, tramo_a: Tramo | None, tramo_b: Tramo | None,
    *, soil: SoilProfile, concrete: MaterialConcrete, entradas: dict | None = None,
) -> tuple[ConnectedFootingLayout, object, dict]:
    """El sistema plano de una viga: (layout, huellas, lo que recibe de cada corrida).

    `entradas` no depende de la zapata concéntrica: la búsqueda las reutiliza en cada tamaño."""
    eje_viga = a.edge[0]

    def peso(side: LineSide) -> float:
        return compute_self_weight(
            B_m=side.layout.B_m, L_m=side.layout.L_m, h_m=side.h_m, Df_m=soil.Df_m,
            concrete_unit_weight_kNm3=concrete.unit_weight_kNm3, soil_unit_weight_kNm3=soil.gamma_kNm3,
        ).W_total_kN

    if entradas is None:
        entradas = {
            "a": None if tramo_a is None else tramo_loads(a.layout, tramo_a, eje_viga, peso(a)),
            "b": None if tramo_b is None else tramo_loads(b.layout, tramo_b, eje_viga, peso(b)),
        }

    def extremo(side: LineSide, nombre: str, tramo: Tramo) -> ConnectedElement:
        return ConnectedElement(
            label=f"{side.label}/{nombre}", column=tramo.column.placement.column,
            loads=entradas["a"] if side is a else entradas["b"],
            anchor=EdgeAnchor(
                edge=side.edge, face_clearance_m=max(_holgura(side.layout, tramo.column, side.edge), 0.0),
            ) if side.anchored else None,
        )

    lejana = tie.far_footing
    if lejana is None:
        exterior, interior = extremo(a, tie.column_a, tramo_a), extremo(b, tie.column_b, tramo_b)
        lado_ext, tramo_ext = a, tramo_a
    else:
        # La corrida es la zapata de lindero, y s nace en su borde.
        lado_ext, nombre, tramo_ext = (a, tie.column_a, tramo_a) if tramo_a is not None else (b, tie.column_b, tramo_b)
        exterior = extremo(lado_ext, nombre, tramo_ext)
        interior = ConnectedElement(label=lejana.label, column=lejana.column, loads=lejana.loads)
    layout = ConnectedFootingLayout(
        analysis_model=AnalysisModel.CUERPO_RIGIDO,
        exterior=exterior,
        interior=interior,
        beam=tie.beam,
        couple_transfer_mode=CoupleTransferMode.EQUILIBRIO_EN_CIMENTACION,
        axis_distance_m=tie.axis_distance_m,
        longitudinal_axis=eje_viga,
    )
    ancho_e = lado_ext.layout.transverse_width_m
    ext_B, ext_L = (ancho_e, tramo_ext.length_m) if eje_viga == "X" else (tramo_ext.length_m, ancho_e)
    if lejana is not None:
        int_B, int_L, int_h = lejana.B_m, lejana.L_m, lejana.h_m
    else:
        ancho_i = b.layout.transverse_width_m
        int_B, int_L = (ancho_i, tramo_b.length_m) if eje_viga == "X" else (tramo_b.length_m, ancho_i)
        int_h = b.h_m
    return layout, layout.footprints(ext_B, ext_L, lado_ext.h_m, int_B, int_L, int_h), entradas


def _despega(layout: ConnectedFootingLayout, huellas, soil: SoilProfile, concrete: MaterialConcrete) -> str | None:
    """La primera combinación cuya recta despega, sin calcular las composiciones. None si ninguna."""
    interior = {k.name: k for k in layout.interior.loads.service + layout.interior.loads.factored}
    for k in layout.exterior.loads.service + layout.exterior.loads.factored:
        d = distribute_couple(layout, huellas, k, interior[k.name], soil, concrete.unit_weight_kNm3)
        if d.uplift:
            return f"«{d.combo_name}»: σ_min = {d.sigma_min_kPa:.2f} kPa"
    return None


def solve_beam_tie(
    tie: BeamTie, a: LineSide, b: LineSide, tramo_a: Tramo | None, tramo_b: Tramo | None,
    *, soil: SoilProfile, concrete: MaterialConcrete, steel: MaterialSteel,
    seismic: SeismicContext | None = None,
    longitudinal_db_mm: float = 25.4, stirrup_diameter_mm: float = 9.525, n_legs: int = 2,
    entradas: dict | None = None,
) -> BeamStatics:
    """El sistema plano de una viga y su diseño, con los motores existentes."""
    layout, huellas, entradas = _beam_system(tie, a, b, tramo_a, tramo_b, soil=soil, concrete=concrete, entradas=entradas)
    eje_viga = a.edge[0]
    corregidas = correct_loads(layout, huellas, soil, concrete.unit_weight_kNm3)
    estatica = [
        solve_connecting_beam(layout, d, huellas)
        for d in corregidas.distributions
        if d.combo_type == LoadCombinationType.FACTORIZADA.value
    ]
    if not estatica:
        raise ValueError("No hay ninguna combinación FACTORIZADA: la viga se diseña con cargas amplificadas.")
    # Se detiene aquí, como la conectada: con parte de la huella levantada la recta no describe nada
    # y las cargas corregidas tampoco.
    despegadas = [
        f"viga {tie.label}, «{d.combo_name}»: σ_min = {d.sigma_min_kPa:.2f} kPa"
        for d in corregidas.distributions if d.uplift
    ]
    if despegadas:
        raise ValueError(
            "DESPEGUE en " + "; ".join(despegadas) + ". La recta de presión de ese eje deja de valer."
        )
    col_a, col_b = layout.exterior.column, layout.interior.column
    lado_a = col_a.bx_m if eje_viga == "X" else col_a.by_m
    lado_b = col_b.bx_m if eje_viga == "X" else col_b.by_m
    gobernante = max(estatica, key=lambda s: s.M_max_negative_kNm)
    diseno = design_connecting_beam(
        b_m=tie.beam.b_m, h_m=tie.beam.h_m, d_m=tie.beam.d_m,
        clear_span_m=tie.axis_distance_m - lado_a / 2.0 - lado_b / 2.0,
        Mu_negative_kNm=gobernante.M_max_negative_kNm,
        Mu_positive_kNm=max(s.M_max_positive_kNm for s in estatica),
        Vu_kN=max(s.V_design_kN for s in estatica),
        fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa,
        longitudinal_db_mm=longitudinal_db_mm,
        sum_Pu_kN=max(
            max(c.P_kN for c in corregidas.exterior.factored),
            max(c.P_kN for c in corregidas.interior.factored),
        ),
        seismic=seismic or SeismicContext(qadm_kPa=soil.qadm_kPa),
        stirrup_diameter_mm=stirrup_diameter_mm, n_legs=n_legs,
    )
    return BeamStatics(
        tie, layout, tramo_a, tramo_b, entradas["a"], entradas["b"], huellas, corregidas, estatica, diseno,
        ends=(a.label if tramo_a is not None else None, b.label if tramo_b is not None else None),
    )


def _search_beam_depth(
    tie: BeamTie, a: LineSide, b: LineSide, tramo_a: Tramo | None, tramo_b: Tramo | None,
    *, soil: SoilProfile, concrete: MaterialConcrete, steel: MaterialSteel,
) -> BeamStatics:
    """V2: el primer peralte desde h₀ = L/7 cuya viga no falla, con d del armado en una capa."""
    busqueda = tie.depth_search
    rec = busqueda.cover_mm / 1000.0
    est = stirrup_m(busqueda)
    probados: list[str] = []
    ultimo: BeamStatics | None = None
    capa = None
    for h in busqueda.depths(tie.axis_distance_m):
        db_mm = 15.9  # punto de partida de la iteración: la barra se corrige con el armado
        capa = None
        r = None
        for _ in range(4):
            d = effective_depth_m(h, rec, est, db_mm)
            prueba = tie.model_copy(update={"beam": tie.beam.model_copy(update={"h_m": h, "d_m": d})})
            r = solve_beam_tie(prueba, a, b, tramo_a, tramo_b, soil=soil, concrete=concrete, steel=steel,
                               longitudinal_db_mm=db_mm, stirrup_diameter_mm=est * 1000.0)
            As = max(r.design.As_negative_m2, r.design.As_positive_m2)
            capa = one_layer(As, tie.beam.b_m, rec, est)
            if capa is None or abs(capa.bar.diameter_mm - db_mm) < 1e-9:
                break
            db_mm = capa.bar.diameter_mm
        ultimo = r
        estado = r.design.status.value
        probados.append(f"h = {h:.2f} m: {estado}" + ("" if capa else ", sin capa"))
        if not r.design.status.discards and capa is not None:
            break
    h0 = initial_depth_m(tie.axis_distance_m)
    encontrado = ultimo is not None and not ultimo.design.status.discards and capa is not None
    entrada = CalculationTraceEntry(
        id="beam_depth",
        description=f"Peralte de la viga {tie.label}: el primero desde h₀ = L/7 que verifica",
        equation_symbolic="h₀ = L/7; d = h − rec − estribo − db/2; capa con libre ≥ máx(db, 25 mm)",
        equation_substituted=(
            f"L = {tie.axis_distance_m:.3f} m → h₀ = {h0:.3f} m | rec = {busqueda.cover_mm:.0f} mm, estribo "
            f"{busqueda.stirrup_designation} | " + "; ".join(probados)
            + (f" | elegido h = {ultimo.design.h_m:.2f} m, d = {ultimo.design.d_m:.3f} m, {capa.label}"
               if encontrado else "")
        ),
        result_value=ultimo.design.h_m if ultimo is not None else 0.0,
        result_unit="m",
        hypotheses=[
            "Regla del proyectista (2026-11-09): h₀ = L/7 con L entre ejes, y crecer si la viga no verifica. "
            "No es norma: la viga se verifica igual.",
            f"Pasos de {busqueda.step_m:.2f} m hasta {busqueda.max_factor:.2f}·h₀: SUPUESTOS de búsqueda, editables.",
            "La barra para d sale del armado en una capa con la distancia libre de E.060 §7.6.1. Es solo para "
            "estimar d: no es el detallado de la viga.",
        ] + ([] if capa is not None else [
            "Ninguna barra del catálogo cabe en una capa: d no queda demostrado.",
        ]),
        code_name="E.060",
        code_reference="§7.6.1; §7.7.1 (recubrimiento declarado)",
        status=(
            CheckStatus.INFO if encontrado
            else CheckStatus.NOT_VERIFIED if capa is None
            else CheckStatus.FAIL
        ),
    )
    return BeamStatics(
        ultimo.tie, ultimo.layout, ultimo.tramo_a, ultimo.tramo_b, ultimo.input_a, ultimo.input_b,
        ultimo.footprints, ultimo.corrected, ultimo.beam_statics, ultimo.design, entrada, ultimo.ends,
    )


def _nodo_de_viga(
    side: LineSide, tie: BeamTie, tramo: Tramo, corregidas: LoadCaseSet, propias: LoadCaseSet, eje_viga: str,
) -> ColumnOnFooting:
    """Lo que la viga le entrega a la corrida: la carga corregida menos la que el eje recibió de ella."""
    def resta(c: LoadCombination, p: LoadCombination) -> LoadCombination:
        comp = None
        if c.composition is not None:
            # Neto por caso: un aporte negado no es una carga que «reste» (E.020 art. 20.1), y la
            # estabilidad lee el signo de cada componente.
            netos: dict[tuple, ComponentAction] = {}
            for grupo, signo in ((c.composition.components, 1.0), (p.composition.components, -1.0)):
                for g in grupo:
                    clave = (g.case_name, g.kind, g.level, g.factor)
                    v = _accion(g, eje_viga, g.P_kN, _momento_t(g, eje_viga), signo).model_copy(update={"origin": None})
                    previo = netos.get(clave)
                    if previo is not None:
                        v = v.model_copy(update={
                            "P_kN": previo.P_kN + v.P_kN, "Mx_kNm": previo.Mx_kNm + v.Mx_kNm,
                            "My_kNm": previo.My_kNm + v.My_kNm,
                        })
                    netos[clave] = v
            comp = LoadComposition(
                components=list(netos.values()), redistributed=True,
                dead_load_factor=c.composition.dead_load_factor,
            )
        campos = {
            "P_kN": c.P_kN - p.P_kN,
            "Mx_kNm": _momento_t(c, eje_viga) - _momento_t(p, eje_viga) if eje_viga == "X" else 0.0,
            "My_kNm": _momento_t(c, eje_viga) - _momento_t(p, eje_viga) if eje_viga == "Y" else 0.0,
            "Hx_kN": 0.0, "Hy_kN": 0.0, "composition": comp,
        }
        return c.model_copy(update=campos)

    pares_s = {k.name: k for k in propias.service}
    pares_f = {k.name: k for k in propias.factored}
    cargas = LoadCaseSet(
        service=[resta(k, pares_s[k.name]) for k in corregidas.service],
        factored=[resta(k, pares_f[k.name]) for k in corregidas.factored],
    )
    col = tramo.column
    return ColumnOnFooting(
        label=f"viga {tie.label}",
        placement=ColumnPlacement(column=BEAM_NODE, offset_x_m=col.offset_x_m, offset_y_m=col.offset_y_m),
        loads=cargas,
        beam_connection=True,
    )


def torsion_threshold_kNm(B_m: float, h_m: float, fc_MPa: float, phi: float) -> float:
    """φ·Tth de una sección maciza no preesforzada, E.060 §11.6.4.1 ec. (11-19), en kN·m.

    `Tth = 0,083·√f'c·(Acp²/Pcp)`, con √f'c ≤ 8,3 MPa (§11.6.2)."""
    raiz = min(math.sqrt(fc_MPa), SQRT_FC_TORSION_LIMIT_MPA)
    acp = B_m * h_m
    pcp = 2.0 * (B_m + h_m)
    return phi * 0.083 * raiz * acp**2 / pcp * 1000.0


def _tramo_y_cargas(bs: BeamStatics, line: str) -> tuple[Tramo, LoadCaseSet, LoadCaseSet] | None:
    """(tramo, lo que recibe, lo que el eje tomó de la línea) en la línea `line`. None si la viga no llega.

    El extremo con ancla es el exterior de la conectada; con una zapata concéntrica, la línea es el exterior
    aunque vaya en la segunda posición."""
    if hasattr(bs, "lines"):  # eje de tres huellas (V3-f)
        if line not in bs.lines:
            return None
        return bs.tramos[line], bs.corrected[line], bs.inputs[line]
    if bs.ends[0] == line and bs.tramo_a is not None:
        return bs.tramo_a, bs.corrected.exterior, bs.input_a
    if bs.ends[1] == line and bs.tramo_b is not None:
        grupo = bs.corrected.exterior if bs.tie.far_footing is not None else bs.corrected.interior
        return bs.tramo_b, grupo, bs.input_b
    return None

def strip_torsion_entry(
    side: LineSide, ties: list[BeamStatics], concrete: MaterialConcrete, phi_shear: float,
) -> CalculationTraceEntry:
    """Tu de la corrida frente a φ·Tth, L3 A. Solo las factorizadas."""
    layout = side.layout
    eje_viga = side.edge[0]
    peor = (0.0, None, None)
    for bs in ties:
        par = _tramo_y_cargas(bs, side.label)
        if par is None:
            continue
        tramo, grupo, _ = par
        pos_col = layout.longitudinal_position_m(tramo.column)
        for k in grupo.factored:
            total = _momento_t(k, eje_viga) + k.P_kN * _offset_t(layout, tramo.column)
            # El momento de la reacción sobre el eje de la corrida es el de la carga corregida.
            for rotulo, longitud, lado in (
                ("hacia el inicio", pos_col - tramo.start_m,
                 [c for c in tramo.members if layout.longitudinal_position_m(c) < pos_col - 1e-9]),
                ("hacia el final", tramo.end_m - pos_col,
                 [c for c in tramo.members if layout.longitudinal_position_m(c) > pos_col + 1e-9]),
            ):
                cargas = sum(
                    tramo.share_of(c)
                    * (_momento_t(_combo(c, k.name), eje_viga) + _combo(c, k.name).P_kN * _offset_t(layout, c))
                    for c in lado
                )
                T = abs(cargas - longitud / tramo.length_m * total)
                if T > peor[0]:
                    peor = (T, k.name, f"{tramo.column.label}, {rotulo}")
    B = layout.transverse_width_m
    umbral = torsion_threshold_kNm(B, side.h_m, concrete.fc_MPa, phi_shear)
    supera = not peor[0] < umbral
    return CalculationTraceEntry(
        id=f"strip_torsion_{side.label}",
        description=f"Torsión de la corrida {side.label} entre vigas frente al umbral",
        equation_symbolic="Tu < φ·Tth, Tth = 0,083·√f'c·Acp²/Pcp",
        equation_substituted=(
            f"Tu = {peor[0]:.2f} kN·m ({peor[1]}; {peor[2]}) | Acp = {B:.3f}·{side.h_m:.3f} m | "
            f"Pcp = 2·({B:.3f} + {side.h_m:.3f}) m | φ = {phi_shear:.2f} | φ·Tth = {umbral:.2f} kN·m"
        ),
        result_value=peor[0],
        result_unit="kN·m",
        governing_combo=peor[1],
        hypotheses=[TORSION_NOTE, EJE_POR_EJE_NOTE] + (
            ["Supera el umbral: el motor no tiene diseño a torsión en zapatas (L3 A). No es un "
             "incumplimiento demostrado; queda pendiente el diseño según E.060 §11.6."] if supera else []
        ),
        code_name="E.060",
        code_reference="§11.6.4.1, ec. (11-19), y §11.6.2",
        status=CheckStatus.NOT_VERIFIED if supera else CheckStatus.PASS,
        open_tbd=TBD_TORSION if supera else None,
    )


def beam_crossing_entry(tie: BeamTie) -> CalculationTraceEntry:
    """L8 (decisión del proyectista): cruces de la viga con elementos interiores. No cambia la estática.

    Solo mira la planta, entre los ejes de las dos columnas. Un cruce queda NO VERIFICADO sin `open_tbd`:
    es un dato de proyecto cómo se resuelve en obra, no un hueco de la norma."""
    cruces = [
        c for c in tie.crossings
        if -c.size_along_m / 2.0 < c.s_m < tie.axis_distance_m + c.size_along_m / 2.0
        and abs(c.t_m) < (tie.beam.b_m + c.size_across_m) / 2.0 - 1e-9
    ]
    return CalculationTraceEntry(
        id="beam_crossing",
        description=f"Cruces de la viga {tie.label} con elementos interiores",
        equation_symbolic="|t| < (b + lado)/2 y s dentro del tramo entre ejes",
        equation_substituted=(
            f"{len(tie.crossings)} elementos revisados; cruzan: "
            + (", ".join(f"{c.label} (s = {c.s_m:.3f} m, t = {c.t_m:.3f} m)" for c in cruces) or "ninguno")
        ),
        result_value=float(len(cruces)),
        result_unit="cruces",
        hypotheses=[
            "L8 (decisión del proyectista): se revisa y se avisa. La viga no recibe la carga de esos "
            "elementos, y cómo se resuelve el paso en obra lo decide el proyectista.",
        ] + ([] if tie.crossings else ["La petición no declara ningún elemento interior que revisar."]),
        code_name="N/A (geometría)",
        code_reference="Sin artículo: comprobación geométrica de la planta",
        status=CheckStatus.NOT_VERIFIED if cruces else CheckStatus.INFO,
    )


def evaluate_far_footing(
    f: FarFooting, cargas: LoadCaseSet, *, soil: SoilProfile, concrete: MaterialConcrete, steel: MaterialSteel,
    code: IConcreteCode, contact_model: ContactPressureModel,
) -> FootingCandidate:
    """La zapata concéntrica con las cargas corregidas, con el motor de la aislada."""
    return evaluate_candidate(
        B_m=f.B_m, L_m=f.L_m, h_m=f.h_m, column=f.column, soil=soil, concrete=concrete, steel=steel,
        load_case_set=cargas, code=code, contact_model=contact_model,
        depth_params=DepthSearchParameters(
            h_min_m=f.h_m, h_max_m=f.h_m, h_step_m=0.05,
            hook_type_x=f.hook_type_x, hook_type_y=f.hook_type_y,
            top_hook_type_x=f.top_hook_type_x, top_hook_type_y=f.top_hook_type_y,
        ),
    )


# V3 (decisión del proyectista, 2026-11-10): la combinada interior se alarga por su extremo LEJANO solo lo que
# falte para que la cara inferior desarrolle la barra más allá de la última columna. Nunca hacia el lindero.
# El paso es constructivo (SUPUESTO editable en código), como el redondeo del ancho de la viga (V1).
FAR_LINE_LENGTH_STEP_M = 0.05


def extended_far_end(layout: CombinedFootingLayout, extension_m: float) -> CombinedFootingLayout:
    """La misma combinada con el extremo +L/2 corrido `extension_m`; las columnas no se mueven en planta.

    `far_line_options` construye la combinada con el lindero en −L/2 (`build_layout`): el extremo +L/2 es el
    lejano. Al crecer el largo, el centro avanza extension/2 y los desplazamientos de las columnas retroceden
    lo mismo."""
    d = layout.longitudinal_direction
    columnas = []
    for c in layout.columns:
        p = c.placement
        mov = {"offset_x_m": p.offset_x_m - extension_m / 2.0} if d == "X" else {
            "offset_y_m": p.offset_y_m - extension_m / 2.0}
        columnas.append(c.model_copy(update={"placement": p.model_copy(update=mov)}))
    return CombinedFootingLayout(
        B_m=layout.B_m + (extension_m if d == "X" else 0.0),
        L_m=layout.L_m + (extension_m if d == "Y" else 0.0),
        columns=columnas,
    )


def far_end_extension_m(layout: CombinedFootingLayout, result: CombinedFootingResult) -> float | None:
    """Cuánto alargar la combinada interior, o None si alargar no la resuelve.

    Solo cuando el ÚNICO descarte es el desarrollo de la cara inferior longitudinal y el lado corto de la barra
    es el extremo lejano (+L/2). Si el lado corto es el del lindero, alargar no sirve y no se alarga."""
    registros = result.discard_records
    if not registros or any(
        not (r.check_id == "flexure_bottom" and r.aspect == "longitud_desarrollo") for r in registros
    ):
        return None
    cara = result.bottom_face
    rb = cara.rebar
    if rb is None or cara.x_m <= layout.longitudinal_length_m / 2.0:
        return None
    falta = rb.ld_required_m - rb.ld_available_m
    if falta <= 0.0:
        return None
    return math.ceil(falta / FAR_LINE_LENGTH_STEP_M - 1e-9) * FAR_LINE_LENGTH_STEP_M


def far_line_length_entry(nombre: str, inicial_m: float, final_m: float) -> CalculationTraceEntry:
    return CalculationTraceEntry(
        id="far_line_length",
        description=f"Largo de la combinada interior {nombre}",
        equation_symbolic="L = L_centrado + Δ,  Δ = ⌈(ld − ld_disp)/paso⌉·paso hasta que la cara inferior desarrolle",
        equation_substituted=(
            f"L_centrado = {inicial_m:.4f} m, Δ = {final_m - inicial_m:.4f} m (paso {FAR_LINE_LENGTH_STEP_M:g} m)"
            f" -> L = {final_m:.4f} m"
        ),
        result_value=final_m,
        result_unit="m",
        status=CheckStatus.INFO,
        code_name="E.060",
        code_reference="§15.6.2 y §15.6.3 (desarrollo a cada lado de la sección crítica); el alargamiento es criterio del programa",
        hypotheses=[
            "El largo de partida centra la resultante de la combinación permanente contra el lindero (ayuda de "
            "predimensionamiento de la combinada).",
            "Decisión del proyectista (V3, 2026-11-10): se alarga por el extremo lejano, nunca hacia el lindero, "
            "solo lo que falte para desarrollar la barra inferior longitudinal con el gancho declarado. La "
            "resultante deja de estar centrada y la presión se verifica como siempre.",
            "El paso de alargamiento es constructivo y es un supuesto del programa, no de la norma.",
            "Las opciones se recorren en el orden de volumen del largo centrado; con el alargamiento, la elegida "
            "puede no ser la de menor volumen final.",
        ],
    )


def tributary_trace_entry(side: LineSide, tramos: list[Tramo]) -> CalculationTraceEntry:
    largos = [t.length_m for t in tramos]
    return CalculationTraceEntry(
        id=f"strip_tributary_{side.label}",
        description=f"Tramos tributarios de la corrida {side.label}",
        equation_symbolic="ℓ_i entre los puntos medios de las vigas; los extremos, a la viga más cercana",
        equation_substituted=(
            " + ".join(f"{t.column.label}: {t.length_m:.3f}" for t in tramos)
            + f" = {sum(largos):.3f} m | L = {side.layout.longitudinal_length_m:.3f} m"
        ),
        result_value=sum(largos),
        result_unit="m",
        hypotheses=[EJE_POR_EJE_NOTE, REACTION_NOTE],
        code_name="N/A (criterio de modelación)",
        code_reference="Sin artículo: hipótesis de modelación aceptada por el proyectista (D13-4 A)",
        status=CheckStatus.INFO,
    )


class DoubleEdgeResult(BaseModel):
    """Un candidato completo: las dos corridas, las vigas y la torsión."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    line_a: CombinedFootingResult
    line_b: CombinedFootingResult
    beams: list[ConnectingBeamResult]
    beam_labels: list[str]
    beam_clear_spans_m: list[float] = Field(default_factory=list, description="Vano libre entre zapatas [m]")
    far_footings: dict[str, FootingCandidate] = Field(
        default_factory=dict, description="Las zapatas concéntricas de los extremos que no son corrida.",
    )
    far_footings_searched: list[str] = Field(
        default_factory=list, description="Las que el programa buscó; las demás se declararon.",
    )
    far_lines: dict[str, CombinedFootingResult] = Field(
        default_factory=dict, description="V3 A: las combinadas interiores del extremo de las vigas.",
    )
    far_line_sides: dict[str, LineSide] = Field(
        default_factory=dict, description="Su geometría elegida, para la planta y la memoria.",
    )
    beam_ends: list[tuple[str | None, str | None]] = Field(
        default_factory=list, description="Las dos líneas que une cada viga, en el orden de `beams`.",
    )
    trace: CalculationTrace
    overall_status: CheckStatus
    discard_reasons: list[str] = Field(default_factory=list)


def solve_double_edge(
    a: LineSide, b: LineSide, ties: list[BeamTie],
    *, soil: SoilProfile, concrete: MaterialConcrete, steel: MaterialSteel, code: IConcreteCode,
    contact_model: ContactPressureModel, top_cover: TopCoverDeclaration,
    self_weight_dead_load_factor: float | None = None,
    far_search: FarFootingSearch | None = None,
    far_cache: dict | None = None,
    stop_on_line_fail: bool = False,
    far_lines: dict[str, list[LineSide]] | None = None,
) -> DoubleEdgeResult:
    """Resuelve un candidato. Lanza ValueError si la geometría no permite plantear el sistema.

    `far_lines` (V3 A): para cada combinada interior, sus geometrías posibles de menor a mayor volumen; se
    toma la primera cuyas vigas no despegan y que no falla. Con una sola, es la declarada.

    `far_cache`: las zapatas buscadas solo dependen de la corrida de su viga (ancho y peralte), de modo
    que el barrido las guarda en vez de repetirlas para cada geometría de la otra línea."""
    if a.edge[0] != b.edge[0] or a.edge == b.edge:
        raise ValueError("Las dos corridas deben estar en linderos opuestos, sobre el eje de las vigas.")
    eje_viga = a.edge[0]
    if not ties:
        raise ValueError("Doble lindero sin vigas: no hay nada que restituya el momento de las corridas.")
    def tramos_de(side: LineSide, nombres: list[str]) -> dict[str, Tramo]:
        if not nombres:
            raise ValueError(f"Ninguna viga llega a la corrida {side.label}: nada restituye su momento.")
        return {t.column.label: t for t in tributary_tramos(side.layout, nombres)}

    tramos_a = tramos_de(a, [v.column_a for v in ties if v.column_a is not None])
    tramos_b = tramos_de(b, [v.column_b for v in ties if v.column_b is not None])
    far_lines = far_lines or {}
    for v in ties:
        if v.far_line is not None and v.far_line not in far_lines:
            raise ValueError(f"Viga {v.label}: la combinada «{v.far_line}» no está en el sistema.")
    etiquetas = [a.label, b.label] + list(far_lines)
    if len(set(etiquetas)) != len(etiquetas):
        raise ValueError("Las líneas del sistema deben tener etiquetas distintas.")

    def con_dimensiones(v: BeamTie) -> BeamTie:
        """La viga con su zapata concéntrica dimensionada: la declarada o la menor viable."""
        f = v.far_footing
        if f is None or f.B_m is not None:
            return v
        if far_search is None:
            raise ValueError(f"Viga {v.label}: la zapata {f.label} no tiene dimensiones y no hay rango de búsqueda.")
        lado = a if v.column_a is not None else b
        clave = (v.label, lado.layout.transverse_width_m, lado.h_m)
        if far_cache is not None and clave in far_cache:
            guardada = far_cache[clave]
            if isinstance(guardada, str):
                raise ValueError(guardada)
            s, h = guardada
            return v.model_copy(update={"far_footing": f.model_copy(update={"B_m": s, "L_m": s, "h_m": h})})
        motivo = "ninguna del rango"
        entradas = None
        for s, h in far_search.candidates():
            prueba = v.model_copy(update={"far_footing": f.model_copy(update={"B_m": s, "L_m": s, "h_m": h})})
            try:
                layout, huellas, entradas = _beam_system(
                    prueba, a, b, tramos_a.get(v.column_a), tramos_b.get(v.column_b),
                    soil=soil, concrete=concrete, entradas=entradas,
                )
            except ValueError as exc:
                motivo = str(exc)
                continue
            despegue = _despega(layout, huellas, soil, concrete)
            if despegue is not None:
                motivo = f"DESPEGUE con {s:.2f} m en {despegue}"
                continue
            # Para elegir la zapata bastan sus cargas: el diseño de la viga no decide aquí.
            corregidas = correct_loads(layout, huellas, soil, concrete.unit_weight_kNm3)
            z = evaluate_far_footing(
                prueba.far_footing, corregidas.interior, soil=soil, concrete=concrete, steel=steel, code=code,
                contact_model=contact_model,
            )
            if z.overall_status.discards:
                motivo = f"la zapata {f.label} de {s:.2f} m no cumple"
                continue
            if far_cache is not None:
                far_cache[clave] = (s, h)
            return prueba
        mensaje = f"DESPEGUE o FAIL en todas las zapatas {f.label} del rango (viga {v.label}): {motivo}"
        if far_cache is not None:
            far_cache[clave] = mensaje
        raise ValueError(mensaje)

    def una_viga(v: BeamTie, lejana: LineSide | None = None, tramos_l: dict[str, Tramo] | None = None) -> BeamStatics:
        if lejana is not None:
            # La corrida es el exterior y la combinada, el interior concéntrico.
            corrida_v = a if v.column_a is not None else b
            tramo_c = (tramos_a if v.column_a is not None else tramos_b)[v.column_a or v.column_b]
            plano = v.model_copy(update={
                "column_a": v.column_a or v.column_b, "column_b": v.far_column, "far_line": None, "far_column": None,
            })
            args = (plano, corrida_v, lejana, tramo_c, tramos_l[v.far_column])
        else:
            args = (v, a, b, tramos_a.get(v.column_a), tramos_b.get(v.column_b))
        if v.depth_search is None:
            return solve_beam_tie(*args, soil=soil, concrete=concrete, steel=steel)
        return _search_beam_depth(*args, soil=soil, concrete=concrete, steel=steel)

    def resuelta(v: BeamTie) -> BeamStatics:
        """Una viga hasta una zapata concéntrica solo depende de su corrida: en el barrido se guarda."""
        lado = a if v.column_a is not None else b
        clave = (
            ("viga", v.label, lado.layout.transverse_width_m, lado.h_m, v.far_footing.B_m, v.far_footing.h_m)
            if v.far_footing is not None and far_cache is not None else None
        )
        if clave is not None and clave in far_cache:
            return far_cache[clave]
        r = una_viga(v)
        if clave is not None:
            far_cache[clave] = r
        return r

    buscadas = [v.far_footing.label for v in ties if v.far_footing is not None and v.far_footing.B_m is None]
    ties = [con_dimensiones(v) for v in ties]
    resueltas = [resuelta(v) for v in ties if v.far_line is None and v.via_line is None]

    def combinada(side: LineSide, nodos: list[ColumnOnFooting], filas=None) -> CombinedFootingResult:
        return solve_combined_footing(
            side.layout.model_copy(update={"columns": list(side.layout.columns) + nodos}),
            side.h_m, soil=soil, concrete=concrete, steel=steel, code=code,
            contact_model=contact_model, top_cover=top_cover,
            self_weight_dead_load_factor=self_weight_dead_load_factor, bottom_hooks=side.bottom_hooks,
            axis_rows=filas,
        )

    # Lo que una línea entrega a su tramo solo depende de su geometría: en el barrido se guarda.
    cache_tramos: dict = far_cache if far_cache is not None else {}

    def un_eje_via(v: BeamTie, via: LineSide, tramos_l: dict[str, Tramo]):
        from engine.foundation.via_axis import solve_via_tie

        t = tramos_l[v.via_columns[0]]
        segunda = next((c for c in via.layout.columns if c.label == v.via_columns[1]), None)
        if segunda is None or not any(m.label == segunda.label for m in t.members):
            raise ValueError(f"Viga {v.label}: {v.via_columns[1]} no está en el tramo de {v.via_columns[0]} en {via.label}.")
        if abs(via.layout.longitudinal_position_m(segunda) - via.layout.longitudinal_position_m(t.column)) > 1e-6:
            raise ValueError(f"Viga {v.label}: {v.via_columns[0]} y {v.via_columns[1]} no están sobre el mismo eje.")
        return solve_via_tie(
            v, a, b, via, tramos_a[v.column_a], tramos_b[v.column_b], t, soil=soil, concrete=concrete, steel=steel,
            tramo_cache=cache_tramos,
        )

    def filas_de(rs, via: LineSide):
        from engine.foundation.via_axis import AxisRow, row_demand

        filas = []
        por = {c.label: c for c in via.layout.columns}
        for r in rs:
            if not hasattr(r, "lines"):
                continue
            cols = (por[r.tie.via_columns[0]], por[r.tie.via_columns[1]])
            filas.append(AxisRow(
                label=f"eje {r.tie.label}", columns=tuple(c.label for c in cols),
                tramo=(r.tramos[via.label].start_m, r.tramos[via.label].end_m),
                s_center_m=r.footprints[via.label].centroid_m,
                demand=row_demand(r, via.label, cols, eje_viga),
            ))
        return filas or None

    lineas_lejanas: dict[str, LineSide] = {}
    resultados_lejanos: dict[str, CombinedFootingResult] = {}
    for nombre, opciones in far_lines.items():
        suyas = [v for v in ties if v.far_line == nombre or v.via_line == nombre]
        if not suyas:
            raise ValueError(f"Ninguna viga llega a la combinada «{nombre}».")
        motivo = "ninguna geometría del rango"
        usa_a = any(v.column_a is not None for v in suyas)
        usa_b = any(v.column_b is not None for v in suyas)
        clave = ("linea", nombre) + tuple(
            (s.layout.transverse_width_m, s.h_m) for s, usa in ((a, usa_a), (b, usa_b)) if usa
        )
        if far_cache is not None and clave in far_cache:
            guardada = far_cache[clave]
            if isinstance(guardada, str):
                raise ValueError(guardada)
            opciones = [opciones[guardada]]
        for indice, opcion in enumerate(opciones):
            largo_inicial = opcion.layout.longitudinal_length_m
            for _ in range(4):
                tramos_l = {t.column.label: t for t in tributary_tramos(
                    opcion.layout, [v.far_column if v.via_line is None else v.via_columns[0] for v in suyas])}
                try:
                    rs = [una_viga(v, opcion, tramos_l) if v.via_line is None else un_eje_via(v, opcion, tramos_l)
                          for v in suyas]
                except ValueError as exc:
                    motivo, rs = str(exc), None
                    break
                nodos_l = [
                    _nodo_de_viga(opcion, r.tie, *_tramo_y_cargas(r, opcion.label), eje_viga) for r in rs
                ]
                res = combinada(opcion, nodos_l, filas_de(rs, opcion))
                alargue = far_end_extension_m(opcion.layout, res) if res.overall_status.discards else None
                if alargue is None:
                    break
                opcion = opcion.model_copy(update={"layout": extended_far_end(opcion.layout, alargue)})
            if rs is None:
                continue
            res.trace.add(far_line_length_entry(nombre, largo_inicial, opcion.layout.longitudinal_length_m))
            if res.overall_status.discards and len(opciones) > 1:
                motivo = f"la combinada {nombre} de {opcion.layout.transverse_width_m:.2f} m no cumple"
                continue
            lineas_lejanas[nombre], resultados_lejanos[nombre] = opcion, res
            resueltas += rs
            if far_cache is not None and clave not in far_cache:
                far_cache[clave] = indice
            break
        else:
            mensaje = f"DESPEGUE o FAIL en todas las combinadas {nombre} del rango: {motivo}"
            if far_cache is not None:
                far_cache[clave] = mensaje
            raise ValueError(mensaje)

    def nodos(side: LineSide, which: str) -> list[ColumnOnFooting]:
        salida = []
        for r in resueltas:
            par = _tramo_y_cargas(r, side.label)
            if par is not None:
                salida.append(_nodo_de_viga(side, r.tie, *par, eje_viga))
        return salida

    nodos_a, nodos_b = nodos(a, "a"), nodos(b, "b")

    def zapata_lejana(r: BeamStatics) -> FootingCandidate:
        return evaluate_far_footing(
            r.tie.far_footing, r.corrected.interior, soil=soil, concrete=concrete, steel=steel, code=code,
            contact_model=contact_model,
        )

    lejanas = {r.tie.far_footing.label: zapata_lejana(r) for r in resueltas if r.tie.far_footing is not None}

    def corrida(side: LineSide, nodos: list[ColumnOnFooting]) -> CombinedFootingResult:
        return solve_combined_footing(
            side.layout.model_copy(update={"columns": list(side.layout.columns) + nodos}),
            side.h_m, soil=soil, concrete=concrete, steel=steel, code=code,
            contact_model=contact_model, top_cover=top_cover,
            self_weight_dead_load_factor=self_weight_dead_load_factor, strip=side.strip,
        )

    r_a = corrida(a, nodos_a)
    if stop_on_line_fail and r_a.overall_status.discards:
        raise LineDiscarded([f"[{a.label}] {m}" for m in r_a.discard_reasons])
    r_b = corrida(b, nodos_b)

    traza = CalculationTrace()
    phi = code.phi_factors().cortante
    lineas = [a, b] + list(lineas_lejanas.values())
    for side in lineas:
        tramos = [p[0] for p in (_tramo_y_cargas(r, side.label) for r in resueltas) if p is not None]
        traza.add(tributary_trace_entry(side, tramos))
        traza.add(strip_torsion_entry(side, resueltas, concrete, phi))
    motivos = [f"[{a.label}] {m}" for m in r_a.discard_reasons] + [f"[{b.label}] {m}" for m in r_b.discard_reasons]
    for nombre, res in resultados_lejanos.items():
        for e in res.trace.entries:
            traza.add(e.model_copy(update={"scope": f"combinada_{nombre}"}))
        motivos += [f"[{nombre}] {m}" for m in res.discard_reasons]
    for r in resueltas:
        if hasattr(r, "lines"):
            from engine.foundation.via_axis import via_system_entries

            for e in via_system_entries(r):
                traza.add(e.model_copy(update={"scope": f"eje_{r.tie.label}"}))
            for vano in r.spans:
                for e in build_beam_trace(vano.design).entries:
                    traza.add(e.model_copy(update={"scope": f"viga_{vano.label}"}))
                if vano.design.status is CheckStatus.FAIL:
                    motivos += [f"[viga {vano.label}] {m}" for m in vano.design.messages if m]
            traza.add(beam_crossing_entry(r.tie).model_copy(update={"scope": f"viga_{r.tie.label}"}))
            continue
        # La traza de sistema de cada eje es la de la conectada: rigidez declarada (TBD-C1), peso de
        # la viga y la recta de presión. En un sistema de varios componentes la clave es (scope, id).
        sistema, m_sistema = _system_trace(r.layout, r.corrected, r.beam_statics, soil)
        for e in sistema.entries:
            traza.add(e.model_copy(update={"scope": f"eje_{r.tie.label}"}))
        for e in build_beam_trace(r.design).entries:
            traza.add(e.model_copy(update={"scope": f"viga_{r.tie.label}"}))
        if r.depth_entry is not None:
            traza.add(r.depth_entry.model_copy(update={"scope": f"viga_{r.tie.label}"}))
        traza.add(beam_crossing_entry(r.tie).model_copy(update={"scope": f"viga_{r.tie.label}"}))
        motivos += [f"[eje {r.tie.label}] {m}" for m in m_sistema]
        if r.design.status is CheckStatus.FAIL:
            motivos += [f"[viga {r.tie.label}] {m}" for m in r.design.messages if m]
    for nombre, z in lejanas.items():
        for e in z.trace.entries:
            traza.add(e.model_copy(update={"scope": f"zapata_{nombre}"}))
        motivos += [f"[{nombre}] {m}" for m in z.discard_reasons]
    # Un eje de tres huellas aporta sus dos vanos como dos vigas del resultado.
    vigas = []
    for r in resueltas:
        if hasattr(r, "lines"):
            vigas += [(v.label, v.design, v.end_m - v.start_m, ext) for v, ext in
                      zip(r.spans, ((r.lines[0], r.lines[1]), (r.lines[1], r.lines[2])))]
        else:
            vigas.append((r.tie.label, r.design, r.footprints.interior.start_m - r.footprints.exterior.end_m, r.ends))
    estado = CheckStatus.worst(
        [e.status for e in traza.entries] + [r_a.overall_status, r_b.overall_status]
        + [v[1].status for v in vigas] + [z.overall_status for z in lejanas.values()]
        + [res.overall_status for res in resultados_lejanos.values()]
    )
    return DoubleEdgeResult(
        line_a=r_a, line_b=r_b, beams=[v[1] for v in vigas],
        beam_labels=[v[0] for v in vigas],
        beam_clear_spans_m=[v[2] for v in vigas],
        far_footings=lejanas,
        far_footings_searched=buscadas,
        far_lines=resultados_lejanos,
        far_line_sides=lineas_lejanas,
        beam_ends=[v[3] for v in vigas],
        trace=traza, overall_status=estado, discard_reasons=motivos,
    )
