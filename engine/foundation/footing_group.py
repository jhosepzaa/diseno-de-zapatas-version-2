"""Grupo de zapatas conectadas por vigas en X y en Y (Fase 14, E7, 2026-11-14).

Es el eje de zapatas (`footing_axis`) extendido a vigas en las dos direcciones: zapatas de UNA columna cada una, en
cualquier posición, unidas por vigas paralelas a los ejes, incluso formando mallas cerradas. Resuelve el eje 8 del
edificio: sus columnas de esquina son el extremo de los muros en Y y tiran con el sismo en Y, y su excentricidad en Y
(lindero) no la puede tomar la viga en X. Con una viga en Y bajo el muro, hasta la zapata de la otra columna del muro,
el volteo del muro lo resiste el conjunto: la «zapata esquinera con vigas en las dos direcciones» de la práctica.

MODELO (E7, `engine/analysis/footing_grid.py`)
- Zapatas rígidas sobre suelo de módulo uniforme (k_s se cancela); vigas rígidas a flexión en su plano y sin rigidez
  a torsión (E4). En la dirección en que una zapata no tiene viga, resiste sola su excentricidad (E4).
- Cada zapata recibe su carga corregida (P, Mx, My) y se diseña con el motor de la aislada, como en el eje y la
  conectada. Lo horizontal es el de su columna.
- Cada viga se diseña con el momento de la parrilla en su vano libre (lineal: los extremos gobiernan) y su cortante.
- Despegue de cualquier zapata en cualquier combinación: rechazo, como el eje. Columna en tracción: contrapeso (E6).

NO HACE (declarado): zapatas de dos columnas, peso EXPLÍCITO de las vigas, torsión de las vigas (E4), vigas que no
sean paralelas a los ejes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from engine.analysis.connected_statics import (
    ENGINE_FOOTING_WEIGHT_CASE,
    ORIGIN_ENGINE,
    RIGID_BODY_PREMISE,
    STIFFNESS_DECLARED_NOTE,
    STIFFNESS_NOT_DECLARED_NOTE,
)
from engine.analysis.connecting_beam_statics import design_extreme
from engine.analysis.footing_grid import UPLIFT_TOL_KPA, GridBeam, GridFootprint, GridLoad, GridSolution, solve_footing_grid
from engine.beam.beam_trace import build_beam_trace
from engine.beam.beam_detailing import SYSTEM_SECTION, BeamDetail, detail_beam
from engine.beam.connecting_beam import ConnectingBeamResult, SeismicContext, design_connecting_beam
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.connected_layout import BeamSelfWeightMode, ConnectingBeamSpec, StiffnessDeclaration
from engine.domain.loads import ComponentAction, LoadCaseSet, LoadCombination, LoadComposition, component_with
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import SoilProfile
from engine.foundation.connected_solver import _scoped
from engine.foundation.depth_solver import DepthSearchParameters, evaluate_candidate
from engine.foundation.inner_planes import InnerCombo, InnerElement, InnerForce, check_inner_planes
from engine.foundation.self_weight import compute_self_weight
from engine.foundation.tied_footing import BeamDemand, beam_design_demand, demand_for_beam, tie_footing, tied_parameters
from engine.foundation.via_axis import _factor_peso
from engine.results.calculation_trace import CalculationTrace, CalculationTraceEntry
from engine.results.footing_candidate import FootingCandidate
from engine.results.status import CheckStatus
from engine.soil.foundation_depth import check_foundation_depth
from engine.foundation.footing_axis import DEPTH_GOVERNED_IDS
from engine.soil.stability import denoise_moment_kNm

GRID_NOTE = (
    "E7 (2026-11-14, a pedido del proyectista de resolver el eje 8): zapatas rígidas sobre suelo de módulo uniforme, "
    "unidas por vigas rígidas a flexión en su plano y sin rigidez a torsión. El módulo de balasto se cancela, como en "
    "el cuerpo rígido (TBD-C2). Con una sola fila de zapatas es el eje de E2. Es hipótesis de modelación, no norma: "
    "E.060 §15.2.6 pide evaluar la rigidez de las vigas y la responde el proyectista."
)
FREE_DIRECTION_NOTE = (
    "E4: en la dirección en que la zapata no tiene viga resiste sola su excentricidad, con el modelo de presión elegido "
    "por el proyectista; la viga no la lleva a otra zapata porque no tiene rigidez a torsión."
)
FACTORED_UPLIFT_NOTE = (
    "E10 (decisión del proyectista, 2026-11-16), por declaración en cada proyecto: el contacto total se exige en las "
    "combinaciones de SERVICIO. En las FACTORIZADAS se "
    "admite el despegue parcial de una zapata: su carga corregida pasa por el campo de diseño unilateral de la aislada "
    "(que la rechaza si la resultante con el peso sale de la huella) y por el acero superior de E.060 §21.12.2.4. El "
    "reparto de la parrilla se calcula con contacto total; donde la presión lineal es negativa sobrestima lo que el "
    "suelo sujeta: aproximación declarada, y por eso la entrada queda en ADVERTENCIA."
)
CARRIED_LOAD_NOTE = (
    "E13 (decisión del proyectista, 2026-11-16). Un muro o un apoyo que descansa en una viga llega a sus dos zapatas "
    "por la regla de la palanca: zapata, viga y "
    "zapata son un solo cuerpo rígido en el plano de la viga (E7). La viga recibe además la flexión de una viga "
    "simplemente apoyada entre sus uniones, sumada a la de la parrilla (lado seguro). La excentricidad del muro "
    "respecto del eje de la viga no se modela: la viga no tiene rigidez a torsión (E4)."
)
BEAM_WEIGHT_NOTE = (
    "Peso propio EXPLÍCITO: el del vano libre de cada viga, repartido a sus dos zapatas por la regla de la palanca y "
    "con su flexión local w·L²/8. Lo que queda sobre las zapatas lo cuentan ya el peso de cada zapata y su relleno; lo "
    "que la viga sobresalga por encima de ellas no se suma (simplificación declarada; en la conectada son ΔW_e y ΔW_i)."
)
BEAM_LOAD_OFFSET_TOL_M = 0.50   # un muro al ras del lindero va descentrado del eje de sus columnas; más allá, no es «sobre la viga»
CORRECTED_NOTE = (
    "Carga corregida de la zapata: la que, con su peso en el centroide, reproduce bajo ella el plano de presión de la "
    "parrilla (P = R − W; Mx = ∫x·p − P·x_col − W·x_c; My igual). Lo horizontal es el de su columna."
)


class GroupFooting(BaseModel):
    """Una zapata del grupo, con su columna en (x, y) de la planta. `edge_x`/`edge_y`: contra un lindero del lado de
    menor (MIN) o mayor (MAX) coordenada; la cara de la columna queda a `clearance` de ese borde (cero = al ras)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    column: Column
    loads: LoadCaseSet
    x_m: float
    y_m: float
    edge_x: Literal["MIN", "MAX"] | None = None
    edge_y: Literal["MIN", "MAX"] | None = None
    clearance_x_m: float = Field(default=0.0, ge=0.0)
    clearance_y_m: float = Field(default=0.0, ge=0.0)
    hook_type_x: Literal["ninguno", "90", "180"] = "ninguno"
    hook_type_y: Literal["ninguno", "90", "180"] = "ninguno"
    top_hook_type_x: Literal["ninguno", "90", "180"] = "ninguno"
    top_hook_type_y: Literal["ninguno", "90", "180"] = "ninguno"
    # E8 vale para la zapata de UNA columna. Bajo un muro con sus columnas (zapata bajo muro, D13-1) la flexión en las
    # dos direcciones es de la zapata: una viga que llega a un extremo no puede tomarla.
    beam_takes_flexure: bool = True
    # TBD-C18 (2026-11-18): los elementos DENTRO de la zapata (en el núcleo, cada muro con sus columnas). Con ellos se
    # verifican los planos entre ellos (E.060 §15.4.1) y el punzonamiento de cada uno (`inner_planes`). `column` sigue
    # siendo la sección con la que se diseña la zapata hacia afuera.
    inner_elements: list["GroupInnerElement"] = Field(default_factory=list)


class GroupInnerElement(BaseModel):
    """Un elemento dentro de la zapata, en (x, y) de la planta, con su sección y su tipo (para la sección crítica)."""

    label: str = Field(..., min_length=1)
    x_m: float
    y_m: float
    bx_m: float = Field(..., gt=0)
    by_m: float = Field(..., gt=0)
    element_type: Literal["COLUMNA", "PLACA", "MURO_ALBANILERIA"] = "COLUMNA"


class GroupBeam(BaseModel):
    """Viga entre dos zapatas. Sin `joint`, se une al eje de la columna de cada zapata; con él, en ese punto de la
    planta (el extremo de un muro, por ejemplo)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    a: str
    b: str
    spec: ConnectingBeamSpec
    joint_a: tuple[float, float] | None = None
    joint_b: tuple[float, float] | None = None
    # False: viga que solo CARGA (un muro, un apoyo, su peso) entre dos zapatas. Trabaja simplemente apoyada: lleva
    # su carga a las dos zapatas por la regla de la palanca y no las ata (no entra en la parrilla ni toma la flexión
    # de las zapatas, E8). True: viga de conexión, rígida a flexión en su plano (E7).
    rigid: bool = True


class GroupExtraLoad(BaseModel):
    """Carga que no llega por la columna de una zapata.

    Con `footing`: otra columna o un muro sobre la misma zapata, en (x, y). Con `beam`: un muro (UNIFORME, repartido
    entre las dos uniones) o un apoyo (PUNTUAL) que descansa en la viga; llega a las dos zapatas por la regla de la
    palanca —zapata, viga y zapata son un solo cuerpo rígido en el plano de la viga— y la viga recibe además su flexión
    de viga simplemente apoyada."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    loads: LoadCaseSet
    x_m: float
    y_m: float
    footing: str | None = None
    beam: str | None = None
    kind: Literal["PUNTUAL", "UNIFORME"] = "PUNTUAL"

    @model_validator(mode="after")
    def _destino(self) -> "GroupExtraLoad":
        if (self.footing is None) == (self.beam is None):
            raise ValueError(f"Carga {self.label}: indique la zapata o la viga que la recibe, una de las dos.")
        return self


class FootingGroupLayout(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    footings: list[GroupFooting] = Field(..., min_length=2)
    beams: list[GroupBeam] = Field(..., min_length=1)
    extra_loads: list[GroupExtraLoad] = Field(default_factory=list)
    # (x_min, x_max, y_min, y_max) del lote: una huella fuera de la caja es un conflicto de geometría.
    site_limits: tuple[float, float, float, float] | None = None
    # Qué combinaciones rechazan el grupo por despegue de una zapata en la parrilla (lineal, sin tracción admitida).
    # TODAS (por defecto, como el eje y la conectada). SERVICIO: declaración del proyectista; en las FACTORIZADAS el
    # despegue parcial lo resuelve cada zapata con su campo de diseño unilateral y su acero superior, como la aislada,
    # y el reparto de la parrilla con contacto total queda como aproximación declarada.
    uplift_rejection: Literal["TODAS", "SERVICIO"] = "TODAS"
    # Fase 15 (AC-3): sistema sismorresistente por dirección («X», «Y»), para §21.12.3.3. Una dirección que no figura
    # no está declarada: el detallado de sus vigas rígidas queda NO VERIFICADO.
    lateral_systems: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def _coherente(self) -> "FootingGroupLayout":
        etiquetas = [f.label for f in self.footings]
        if len(set(etiquetas)) != len(etiquetas):
            raise ValueError(f"Grupo {self.label}: etiquetas de zapata repetidas.")
        por = {f.label: f for f in self.footings}
        if len({v.label for v in self.beams}) != len(self.beams):
            raise ValueError(f"Grupo {self.label}: etiquetas de viga repetidas.")
        for eje, sistema in self.lateral_systems.items():
            if eje not in ("X", "Y") or sistema not in SYSTEM_SECTION:
                raise ValueError(f"Grupo {self.label}: sistema sismorresistente «{sistema}» en «{eje}» no reconocido; "
                                 f"use X o Y con {', '.join(SYSTEM_SECTION)}.")
        pares = set()
        for v in self.beams:
            if v.a not in por or v.b not in por or v.a == v.b:
                raise ValueError(f"Viga {v.label}: debe unir dos zapatas distintas del grupo.")
            par = frozenset((v.a, v.b))
            if par in pares:
                raise ValueError(f"Viga {v.label}: ya hay otra viga entre {v.a} y {v.b}.")
            pares.add(par)
            GridBeam(v.label, v.a, v.b, *_puntos(self, v)).axis  # noqa: B018 — alineación
        nombres = [sorted(c.name for c in f.loads.service) + ["|"] + sorted(c.name for c in f.loads.factored)
                   for f in [*self.footings, *self.extra_loads]]
        if any(n != nombres[0] for n in nombres[1:]):
            raise ValueError(f"Grupo {self.label}: todas las columnas y cargas deben traer las mismas combinaciones.")
        vigas = {v.label: v for v in self.beams}
        if len({e.label for e in self.extra_loads}) != len(self.extra_loads):
            raise ValueError(f"Grupo {self.label}: etiquetas de carga adicional repetidas.")
        for e in self.extra_loads:
            if e.footing is not None and e.footing not in por:
                raise ValueError(f"Carga {e.label}: la zapata {e.footing} no es del grupo.")
            if e.beam is not None:
                if e.beam not in vigas:
                    raise ValueError(f"Carga {e.label}: la viga {e.beam} no es del grupo.")
                t, fuera = _sobre_la_viga(self, vigas[e.beam], e)
                if not -1e-6 <= t <= 1.0 + 1e-6 or fuera > BEAM_LOAD_OFFSET_TOL_M:
                    raise ValueError(f"Carga {e.label}: no está sobre la viga {e.beam} (a {fuera:.2f} m de su eje, "
                                     f"fracción {t:.2f} de su largo).")
        if not self.footings[0].loads.factored:
            raise ValueError(f"Grupo {self.label}: no hay combinaciones FACTORIZADAS.")
        return self

    def beams_of(self, label: str) -> list[GroupBeam]:
        """Las vigas de CONEXIÓN (rígidas) de una zapata: las que la atan a otras."""
        return [v for v in self.beams if v.rigid and label in (v.a, v.b)]


class GroupFootingGeometry(BaseModel):
    B_m: float = Field(..., gt=0, description="A lo largo de X")
    L_m: float = Field(..., gt=0, description="A lo largo de Y")
    h_m: float = Field(..., gt=0)


@dataclass(frozen=True)
class GroupBeamDesign:
    label: str
    axis: str
    start_m: float
    end_m: float
    clear_span_m: float
    Mu_negative_kNm: float
    Mu_positive_kNm: float
    Vu_kN: float
    design: ConnectingBeamResult
    detail: BeamDetail | None = None

    @property
    def status(self) -> CheckStatus:
        return CheckStatus.worst([self.design.status] + ([self.detail.status] if self.detail is not None else []))


@dataclass(frozen=True)
class FootingGroupResult:
    layout: FootingGroupLayout
    geometry: dict[str, GroupFootingGeometry]
    footings: dict[str, FootingCandidate]
    placements: dict[str, ColumnPlacement]
    footprints: dict[str, GridFootprint]
    beams: tuple[GroupBeamDesign, ...]
    solutions: dict[str, GridSolution]
    types: dict[str, str]
    corrected: dict[str, LoadCaseSet]
    trace: CalculationTrace
    overall_status: CheckStatus
    discard_reasons: list[str]
    concrete_volume_m3: float
    extra: dict = field(default_factory=dict)


class GroupUplift(ValueError):
    """`detail`: por zapata que despega, (combinación, presión en el centro, caída por el giro en X, caída por el giro
    en Y) de su peor combinación: dice si lo que falta es carga (centro bajo) o lo que sobra es giro."""

    def __init__(self, message: str, labels: list[str], detail: dict | None = None):
        super().__init__(message)
        self.labels = labels
        self.detail = detail or {}


def placement_in_group(f: GroupFooting, g: GroupFootingGeometry) -> ColumnPlacement:
    c = f.column
    hx = f.clearance_x_m if f.edge_x else 0.0
    hy = f.clearance_y_m if f.edge_y else 0.0
    if g.B_m < c.bx_m + 2 * hx - 1e-9 or g.L_m < c.by_m + 2 * hy - 1e-9:
        raise ValueError(f"{f.label}: la columna no cabe en la zapata {g.B_m:.2f} × {g.L_m:.2f} m con su holgura.")
    ox = {"MIN": -1.0, "MAX": 1.0}.get(f.edge_x or "", 0.0) * ((g.B_m - c.bx_m) / 2.0 - hx)
    oy = {"MIN": -1.0, "MAX": 1.0}.get(f.edge_y or "", 0.0) * ((g.L_m - c.by_m) / 2.0 - hy)
    return ColumnPlacement(column=c, offset_x_m=ox, offset_y_m=oy)


def _huellas(layout: FootingGroupLayout, geometry: dict[str, GroupFootingGeometry]):
    colocaciones, huellas = {}, {}
    for f in layout.footings:
        g = geometry[f.label]
        p = placement_in_group(f, g)
        colocaciones[f.label] = p
        huellas[f.label] = GridFootprint(f.label, f.x_m - p.offset_x_m, f.y_m - p.offset_y_m, g.B_m, g.L_m)
    return colocaciones, huellas


def conflicting_pairs(layout: FootingGroupLayout, geometry: dict[str, GroupFootingGeometry]) -> list[tuple[str, str, str]]:
    """(zapata, zapata, motivo) de las que se superponen o salen del lote.

    Dos zapatas unidas por una viga pueden llegar a tocarse: la viga queda embebida en ellas, sin vano libre, y eso no
    es un conflicto (hasta el 2026-11-16 lo era, y bloqueaba la búsqueda de una zapata bajo muro). Superponerse sí."""
    _, h = _huellas(layout, geometry)
    lista = list(h.values())
    malos = []
    for i, a in enumerate(lista):
        for b in lista[i + 1:]:
            if (abs(a.xc_m - b.xc_m) < (a.Bx_m + b.Bx_m) / 2 - 1e-9) and (abs(a.yc_m - b.yc_m) < (a.Ly_m + b.Ly_m) / 2 - 1e-9):
                malos.append((a.label, b.label, f"las zapatas {a.label} y {b.label} se superponen"))
    if layout.site_limits is not None:
        x0, x1, y0, y1 = layout.site_limits
        for a in lista:
            if (a.xc_m - a.Bx_m / 2 < x0 - 1e-6 or a.xc_m + a.Bx_m / 2 > x1 + 1e-6
                    or a.yc_m - a.Ly_m / 2 < y0 - 1e-6 or a.yc_m + a.Ly_m / 2 > y1 + 1e-6):
                malos.append((a.label, a.label, f"la zapata {a.label} sale del lote"))
    return malos


def geometry_conflicts(layout: FootingGroupLayout, geometry: dict[str, GroupFootingGeometry]) -> list[str]:
    """Zapatas que se superponen, y vigas sin vano libre entre sus zapatas."""
    return [m for _, _, m in conflicting_pairs(layout, geometry)]


def _vano_libre(layout, huellas, v: GroupBeam) -> tuple[float, float]:
    """(s0, s1) del vano libre, medidos desde el punto de unión con `v.a` a lo largo de la viga."""
    xa, ya, xb, yb = _puntos(layout, v)
    ha, hb = huellas[v.a], huellas[v.b]
    if GridBeam(v.label, v.a, v.b, xa, ya, xb, yb).axis == "X":
        sentido = 1.0 if xb > xa else -1.0
        borde_a = ha.xc_m + sentido * ha.Bx_m / 2
        borde_b = hb.xc_m - sentido * hb.Bx_m / 2
        return sentido * (borde_a - xa), sentido * (borde_b - xa)
    sentido = 1.0 if yb > ya else -1.0
    borde_a = ha.yc_m + sentido * ha.Ly_m / 2
    borde_b = hb.yc_m - sentido * hb.Ly_m / 2
    return sentido * (borde_a - ya), sentido * (borde_b - ya)


def _luz_libre(layout, v: GroupBeam) -> float:
    """Luz entre las caras de los dos elementos soportados, a lo largo de la viga (§21.12.3.2)."""
    por = {f.label: f for f in layout.footings}
    xa, ya, xb, yb = _puntos(layout, v)
    eje = GridBeam(v.label, v.a, v.b, xa, ya, xb, yb).axis
    total = abs(xb - xa) if eje == "X" else abs(yb - ya)
    for k, (jx, jy), hacia in ((v.a, (xa, ya), (xb, yb)), (v.b, (xb, yb), (xa, ya))):
        f = por[k]
        c0, cj, otro, medio = ((f.x_m, jx, hacia[0], f.column.bx_m / 2) if eje == "X"
                               else (f.y_m, jy, hacia[1], f.column.by_m / 2))
        sentido = 1.0 if otro > cj else -1.0
        total -= max(medio + sentido * (c0 - cj), 0.0)     # de la unión a la cara del elemento, hacia la otra zapata
    return total


def _sobre_la_viga(layout, v: GroupBeam, e: GroupExtraLoad) -> tuple[float, float]:
    """(fracción del largo desde la unión a, distancia al eje de la viga) de una carga adicional."""
    xa, ya, xb, yb = _puntos(layout, v)
    if GridBeam(v.label, v.a, v.b, xa, ya, xb, yb).axis == "X":
        return (e.x_m - xa) / (xb - xa), abs(e.y_m - ya)
    return (e.y_m - ya) / (yb - ya), abs(e.x_m - xa)


def _aportes(layout) -> dict:
    """Por zapata, lo que cada carga adicional le entrega, como función (P, Mx, My) → (P, Mx, My) en el eje de su
    columna. El traslado es el de E.050 art. 28.1: una P a dx del punto equivale a P y Mx = P·dx."""
    por = {f.label: f for f in layout.footings}
    vigas = {v.label: v for v in layout.beams}
    salida = {f.label: [] for f in layout.footings}
    for e in layout.extra_loads:
        if e.footing is not None:
            f = por[e.footing]
            dx, dy = e.x_m - f.x_m, e.y_m - f.y_m
            salida[f.label].append((e, lambda P, Mx, My, dx=dx, dy=dy: (P, Mx + P * dx, My + P * dy)))
            continue
        v = vigas[e.beam]
        xa, ya, xb, yb = _puntos(layout, v)
        eje = GridBeam(v.label, v.a, v.b, xa, ya, xb, yb).axis
        L = (xb - xa) if eje == "X" else (yb - ya)
        t, _ = _sobre_la_viga(layout, v, e)
        for k, (jx, jy), cP, cM in ((v.a, (xa, ya), 1.0 - t, -1.0 / L), (v.b, (xb, yb), t, 1.0 / L)):
            f = por[k]
            dx, dy = jx - f.x_m, jy - f.y_m

            def fn(P, Mx, My, cP=cP, cM=cM, dx=dx, dy=dy, eje=eje):
                # El momento en el plano de la viga corre la resultante a lo largo de ella; el otro va por mitades.
                en_plano, fuera = (Mx, My) if eje == "X" else (My, Mx)
                Ps = cP * P + cM * en_plano
                mx, my = (0.0, fuera / 2.0) if eje == "X" else (fuera / 2.0, 0.0)
                return Ps, mx + Ps * dx, my + Ps * dy

            salida[k].append((e, fn))
    return salida


def effective_loads(layout: FootingGroupLayout) -> dict[str, LoadCaseSet]:
    """Las cargas de cada zapata en el eje de su columna: las de la columna más las adicionales que recibe."""
    aportes = _aportes(layout)
    salida = {}
    for f in layout.footings:
        if not aportes[f.label]:
            salida[f.label] = f.loads
            continue
        nuevo = {}
        for grupo in ("service", "factored"):
            lista = []
            for c in getattr(f.loads, grupo):
                P, Mx, My = c.P_kN, c.Mx_kNm, c.My_kNm
                comps = list(c.composition.components) if c.composition is not None else None
                for e, fn in aportes[f.label]:
                    ce = next(x for x in getattr(e.loads, grupo) if x.name == c.name)
                    dP, dMx, dMy = fn(ce.P_kN, ce.Mx_kNm, ce.My_kNm)
                    P, Mx, My = P + dP, Mx + dMx, My + dMy
                    if comps is not None:
                        if ce.composition is None:
                            comps = None
                        else:
                            for g in ce.composition.components:
                                a = fn(g.P_kN, g.Mx_kNm, g.My_kNm)
                                comps.append(component_with(g, P_kN=a[0], Mx_kNm=a[1], My_kNm=a[2],
                                                            Hx_kN=0.0, Hy_kN=0.0))
                comp = None if comps is None else c.composition.model_copy(update={"components": comps})
                lista.append(c.model_copy(update={"P_kN": P, "Mx_kNm": Mx, "My_kNm": My, "composition": comp}))
            nuevo[grupo] = lista
        salida[f.label] = LoadCaseSet(service=nuevo["service"], factored=nuevo["factored"])
    return salida


def _beam_weights(layout, huellas, concrete) -> dict:
    """Peso propio EXPLÍCITO de cada viga: el de su vano libre (lo que queda sobre las zapatas ya lo cuenta el peso de
    cada zapata y su relleno; lo que sobresalga por encima de ellas no se suma: hipótesis declarada).
    Devuelve etiqueta → (W, fracción del centro del vano desde la unión a)."""
    salida = {}
    for v in layout.beams:
        if v.spec.self_weight_mode is not BeamSelfWeightMode.EXPLICITO:
            continue
        s0, s1 = _vano_libre(layout, huellas, v)
        xa, ya, xb, yb = _puntos(layout, v)
        L = abs(xb - xa) + abs(yb - ya)
        gamma = v.spec.concrete_unit_weight_kNm3 if v.spec.concrete_unit_weight_kNm3 is not None else concrete.unit_weight_kNm3
        salida[v.label] = (gamma * v.spec.b_m * v.spec.h_m * max(s1 - s0, 0.0), (s0 + s1) / 2.0 / L)
    return salida


def group_statics(layout: FootingGroupLayout, geometry: dict[str, GroupFootingGeometry], *, soil: SoilProfile,
                  concrete: MaterialConcrete):
    faltan = [f.label for f in layout.footings if f.label not in geometry]
    if faltan:
        raise ValueError(f"Grupo {layout.label}: faltan las dimensiones de {faltan}.")
    conflictos = geometry_conflicts(layout, geometry)
    if conflictos:
        raise ValueError(f"Grupo {layout.label}: " + "; ".join(conflictos) + ".")
    colocaciones, huellas = _huellas(layout, geometry)
    por = {f.label: f for f in layout.footings}
    vigas = [GridBeam(v.label, v.a, v.b, *_puntos(layout, v)) for v in layout.beams]
    rigidas = [gv for v, gv in zip(layout.beams, vigas) if v.rigid]
    lista = list(huellas.values())
    efectivas = effective_loads(layout)
    pesos_viga = _beam_weights(layout, huellas, concrete)

    def cargas_de_vigas(factor_de):
        salida = []
        for v, gv in zip(layout.beams, vigas):
            if v.label in pesos_viga:
                W, t = pesos_viga[v.label]
                f = factor_de(v)
                salida += [GridLoad(v.a, gv.xa_m, gv.ya_m, f * W * (1.0 - t)), GridLoad(v.b, gv.xb_m, gv.yb_m, f * W * t)]
        return salida
    pesos = {k: compute_self_weight(B_m=g.B_m, L_m=g.L_m, h_m=g.h_m, Df_m=soil.Df_m,
                                    concrete_unit_weight_kNm3=concrete.unit_weight_kNm3,
                                    soil_unit_weight_kNm3=soil.gamma_kNm3).W_total_kN for k, g in geometry.items()}
    z = layout.footings
    soluciones, tipos, datos, despegues, con_traccion, detalle, admitidos = {}, {}, [], [], set(), {}, []
    for grupo in ("service", "factored"):
        for base in getattr(z[0].loads, grupo):
            combos = {f.label: next(c for c in getattr(efectivas[f.label], grupo) if c.name == base.name) for f in z}
            f_w = _factor_peso(list(combos.values()))
            directo = all(c.composition is None for c in combos.values())

            def factor_viga(v, f_w=f_w, directo=directo, grupo=grupo):
                # TBD-C13: por casos, el factor de CM de la combinación; en modo directo, el declarado en la viga y
                # solo en las factorizadas (sin declararlo, 1,0 y la entrada queda NO VERIFICADA).
                if directo and grupo == "factored" and v.spec.self_weight_dead_load_factor is not None:
                    return v.spec.self_weight_dead_load_factor
                return f_w

            cargas = [GridLoad(k, por[k].x_m, por[k].y_m, c.P_kN, c.Mx_kNm, c.My_kNm) for k, c in combos.items()]
            cargas += cargas_de_vigas(factor_viga)
            sol = solve_footing_grid(lista, cargas, rigidas, {k: f_w * w for k, w in pesos.items()})
            soluciones[base.name], tipos[base.name] = sol, base.type.value
            datos.append((grupo, base, combos, f_w, sol))
            arriba = sol.uplift_labels()
            if arriba and grupo == "factored" and layout.uplift_rejection == "SERVICIO":
                admitidos.append(f"«{base.name}» en {', '.join(arriba)}")
                arriba = []
            if arriba:
                despegues.append(f"«{base.name}» en {', '.join(arriba)}")
                con_traccion.update(huellas if sol.total_load_kN <= 0.0 else arriba)
                for k in arriba:
                    w, a, b = sol.planes[k]
                    minimo = sol.min_pressure_kPa(k)
                    if k not in detalle or minimo < detalle[k][0]:
                        detalle[k] = (minimo, base.name, w, abs(a) * huellas[k].Bx_m / 2, abs(b) * huellas[k].Ly_m / 2)
    if despegues:
        raise GroupUplift(f"DESPEGUE en el grupo {layout.label}: " + "; ".join(despegues)
                          + ". Hace falta más área o más peso (contrapeso, E6).",
                          [f.label for f in z if f.label in con_traccion], detalle)

    escala = max(max(h.xc_m for h in lista) - min(h.xc_m for h in lista),
                 max(h.yc_m for h in lista) - min(h.yc_m for h in lista), 1.0)

    def respuesta(cargas, w):
        # Ruido de cancelación (CLAUDE.md §10): un residuo de 1e-13 no es momento. Sin filtrarlo, una zapata sin viga
        # en una dirección recibiría un momento espurio y la estabilidad lo trataría como demanda.
        parcial = solve_footing_grid(lista, cargas, rigidas, w)
        carga = max(abs(parcial.total_load_kN), 1.0)
        return {k: tuple(denoise_moment_kNm(x, carga * escala) for x in parcial.corrected(k, por[k].x_m, por[k].y_m))
                for k in por}

    uni = {k: (respuesta([GridLoad(k, por[k].x_m, por[k].y_m, 1.0)], {}),
               respuesta([GridLoad(k, por[k].x_m, por[k].y_m, 0.0, 1.0, 0.0)], {}),
               respuesta([GridLoad(k, por[k].x_m, por[k].y_m, 0.0, 0.0, 1.0)], {})) for k in por}
    uni_W = respuesta(cargas_de_vigas(lambda v: 1.0), pesos)
    corregidas = {k: {"service": [], "factored": []} for k in por}
    for grupo, base, combos, f_w, sol in datos:
        comps = None
        if all(c.composition is not None for c in combos.values()):
            comps = {k: [] for k in por}
            # Sumas en el mismo orden en que se agregan las componentes: el mismo resultado que sumarlas después
            # (optimización del 2026-11-23; la comprobación de abajo no vuelve a recorrer las listas).
            sumas = {k: [0, 0, 0] for k in por}
            for k_o in por:
                uP, uMx, uMy = uni[k_o]
                for g in combos[k_o].composition.components:
                    gP, gMx, gMy = g.P_kN, g.Mx_kNm, g.My_kNm
                    for k in por:
                        a, b, c = uP[k], uMx[k], uMy[k]
                        # Las mismas tres expresiones de antes, en el mismo orden (optimización del 2026-11-23).
                        v0 = gP * a[0] + gMx * b[0] + gMy * c[0]
                        v1 = gP * a[1] + gMx * b[1] + gMy * c[1]
                        v2 = gP * a[2] + gMx * b[2] + gMy * c[2]
                        suma = sumas[k]
                        suma[0] += v0
                        suma[1] += v1
                        suma[2] += v2
                        if k == k_o:
                            comps[k].append(component_with(g, P_kN=v0, Mx_kNm=v1, My_kNm=v2, Hx_kN=g.Hx_kN,
                                                           Hy_kN=g.Hy_kN, origin=g.origin))
                        else:
                            comps[k].append(component_with(g, P_kN=v0, Mx_kNm=v1, My_kNm=v2, Hx_kN=0.0,
                                                           Hy_kN=0.0, origin=None))
            if f_w != 0.0:
                for k in por:
                    P, Mx, My = (f_w * x for x in uni_W[k])
                    suma = sumas[k]
                    suma[0] += P
                    suma[1] += Mx
                    suma[2] += My
                    comps[k].append(ComponentAction(case_name=ENGINE_FOOTING_WEIGHT_CASE, kind="CM", level=None,
                                                    factor=f_w, origin=ORIGIN_ENGINE, P_kN=P, Mx_kNm=Mx, My_kNm=My,
                                                    Hx_kN=0.0, Hy_kN=0.0))
        for k in por:
            ruido = max(abs(sol.total_load_kN), 1.0) * escala
            P, Mx, My = (denoise_moment_kNm(x, ruido) for x in sol.corrected(k, por[k].x_m, por[k].y_m))
            comp = None
            if comps is not None:
                tol = 1e-7 * max(abs(sol.total_load_kN), 1.0) * escala
                for total_c, valor in zip(sumas[k], (P, Mx, My)):
                    if abs(total_c - valor) > tol:
                        raise ValueError(f"Grupo {layout.label}, «{base.name}»: las componentes no suman la carga corregida.")
                comp = LoadComposition(components=comps[k], dead_load_factor=combos[k].composition.dead_load_factor,
                                       redistributed=True)
            corregidas[k][grupo].append(combos[k].model_copy(update={
                "P_kN": P, "Mx_kNm": Mx, "My_kNm": My, "composition": comp,
                "description": (combos[k].description + " [carga corregida por la parrilla del grupo]").strip(),
            }))
    corregidas_set = {k: LoadCaseSet(service=v["service"], factored=v["factored"]) for k, v in corregidas.items()}
    return colocaciones, huellas, vigas, soluciones, tipos, corregidas_set


def solve_footing_group(layout: FootingGroupLayout, geometry: dict[str, GroupFootingGeometry], *, soil: SoilProfile,
                        concrete: MaterialConcrete, steel: MaterialSteel, code, contact_model,
                        depth_params: DepthSearchParameters, seismic: SeismicContext | None = None,
                        longitudinal_db_mm: float = 25.4, stirrup_diameter_mm: float = 9.525,
                        n_legs: int = 2) -> FootingGroupResult:
    colocaciones, huellas, vigas, soluciones, tipos, corregidas = group_statics(layout, geometry, soil=soil,
                                                                               concrete=concrete)
    zapatas, completas = {}, {}
    efectivas = effective_loads(layout)
    for f in layout.footings:
        g = geometry[f.label]
        completas[f.label] = evaluate_candidate(
            B_m=g.B_m, L_m=g.L_m, h_m=g.h_m, column=f.column, soil=soil, concrete=concrete, steel=steel,
            load_case_set=corregidas[f.label], code=code, contact_model=contact_model,
            depth_params=depth_params.model_copy(update={
                "hook_type_x": f.hook_type_x, "hook_type_y": f.hook_type_y,
                "top_hook_type_x": f.top_hook_type_x, "top_hook_type_y": f.top_hook_type_y,
                **tied_parameters(efectivas[f.label],
                                  {_eje_de(layout, v).lower() for v in layout.beams_of(f.label)}, f.beam_takes_flexure)}),
            placement=colocaciones[f.label],
        )
        # E8 y E9: lo que toma la viga en cada dirección con viga, y la estabilidad que restringe el suelo.
        direcciones = ({_eje_de(layout, v).lower() for v in layout.beams_of(f.label)} if f.beam_takes_flexure else set())
        zapatas[f.label] = tie_footing(completas[f.label], direcciones)
    por = {f.label: f for f in layout.footings}
    barras_interiores: dict[str, list] = {}
    for f in layout.footings:
        if f.inner_elements:
            barras_interiores[f.label] = []
            zapatas[f.label] = _inner_planes(layout, f, geometry[f.label], huellas[f.label], zapatas[f.label],
                                             soluciones, tipos, corregidas, vigas, concrete, steel, code, depth_params,
                                             bars_out=barras_interiores[f.label])
    demandas = []
    pesos_viga = _beam_weights(layout, huellas, concrete)
    con_composicion = all(c.composition is not None for f in layout.footings for c in f.loads.factored)
    factorizadas = [s for k, s in soluciones.items() if tipos[k] == "FACTORIZADA"]
    disenos = []
    for v, gv in zip(layout.beams, vigas):
        s0, s1 = _vano_libre(layout, huellas, v)
        luz = _luz_libre(layout, v)
        M_pos = M_neg = V_max = 0.0
        for sol in (factorizadas if v.rigid else ()):
            tol = 1e-9 * max(abs(sol.total_load_kN), 1.0) * max(gv.length_m, 1.0)
            Ms = [sol.beam_moment(gv, s) for s in (s0, s1)]
            M_pos = max(M_pos, design_extreme(max(Ms), tol))
            M_neg = max(M_neg, design_extreme(-min(Ms), tol))
            V_max = max(V_max, abs(sol.beam_shear(gv)))
        M_neg, M_pos, V_max, entrada = beam_design_demand(
            v.label, BeamDemand(M_pos, M_neg, V_max),
            {k: demand_for_beam(completas[k], gv.axis.lower()) for k in (v.a, v.b)
             if v.rigid and por[k].beam_takes_flexure})
        demandas.append(entrada)
        # Lo que descansa en la viga (muros, apoyos, su peso propio): flexión de viga simplemente apoyada entre sus
        # uniones, sumada a la de la parrilla. Sumar los máximos de cada una es la lectura del lado seguro.
        local = _local_demand(layout, v, gv, pesos_viga.get(v.label), con_composicion)
        if local is not None:
            M_pos, M_neg, V_max = M_pos + local[0], M_neg + local[1], V_max + local[2]
            demandas.append(CalculationTraceEntry(
                id="beam_carried_loads", scope=f"viga {v.label}",
                description=f"Cargas que descansan en la viga {v.label}: flexión local de viga simplemente apoyada",
                equation_symbolic="repartida: M = W·L/8, V = W/2; puntual: M = P·a·b/L, V = P·máx(a, b)/L",
                equation_substituted=local[3] + f" → diseño: M+ = {M_pos:.2f}, M− = {M_neg:.2f} kN·m, V = {V_max:.2f} kN",
                result_value=local[0], result_unit="kN·m",
                hypotheses=[CARRIED_LOAD_NOTE], code_name="N/A (hipótesis de modelación)",
                code_reference="Estática de la viga entre sus uniones", status=CheckStatus.INFO,
            ))
        d = design_connecting_beam(
            b_m=v.spec.b_m, h_m=v.spec.h_m, d_m=v.spec.d_m, clear_span_m=luz, Mu_negative_kNm=M_neg,
            Mu_positive_kNm=M_pos, Vu_kN=V_max, fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa,
            longitudinal_db_mm=longitudinal_db_mm,
            sum_Pu_kN=max(max(c.P_kN for c in corregidas[k].factored) for k in (v.a, v.b)),
            seismic=seismic or SeismicContext(qadm_kPa=soil.qadm_kPa),
            stirrup_diameter_mm=stirrup_diameter_mm, n_legs=n_legs,
        )
        detalle = _detail(layout, v, gv, huellas, d, M_neg, M_pos, V_max, s1 - s0, pesos_viga.get(v.label), concrete,
                          steel, code, depth_params)
        disenos.append(GroupBeamDesign(v.label, gv.axis, s0, s1, luz, M_neg, M_pos, V_max, d, detalle))

    traza = CalculationTrace()
    for e in group_system_entries(layout, geometry, huellas, soluciones):
        traza.add(e)
    fd = check_foundation_depth(soil.Df_m, soil.founded_on_rock)
    traza.add(CalculationTraceEntry(
        id="foundation_depth", description=f"Profundidad mínima de cimentación, común al grupo {layout.label}",
        equation_symbolic="Df >= 0,80 m (salvo cimentación sobre roca)", equation_substituted=fd.equation_substituted,
        result_value=fd.Df_m, result_unit="m", hypotheses=fd.hypotheses, code_name="E.050",
        code_reference=fd.code_reference, status=fd.status,
    ))
    for f in layout.footings:
        _scoped(traza, zapatas[f.label].trace, f.label)
    explicitas = [v for v in layout.beams if v.spec.self_weight_mode is BeamSelfWeightMode.EXPLICITO]
    if explicitas:
        sin_factor = not con_composicion and any(v.spec.self_weight_dead_load_factor is None for v in explicitas)
        traza.add(CalculationTraceEntry(
            id="beam_self_weight_mode", description=f"Peso propio de las vigas del grupo {layout.label} (EXPLÍCITO)",
            equation_symbolic="W = γ·b·h·(vano libre), a las dos zapatas por la regla de la palanca",
            equation_substituted="; ".join(f"{k}: {W:.2f} kN" for k, (W, _) in pesos_viga.items()),
            result_value=sum(W for W, _ in pesos_viga.values()), result_unit="kN",
            hypotheses=[BEAM_WEIGHT_NOTE] + ([
                "Modo directo sin `self_weight_dead_load_factor`: en las factorizadas el peso entra sin factor y la "
                "entrada queda NO VERIFICADA (TBD-C13: el motor no supone un factor)."] if sin_factor else []),
            code_name="N/A (hipótesis de modelación)", code_reference="TBD-C5 y TBD-C13, cerrados por declaración",
            status=CheckStatus.NOT_VERIFIED if sin_factor else CheckStatus.INFO,
        ))
    por_viga = {}
    for e in demandas:
        por_viga.setdefault(e.scope, []).append(e)
    for b in disenos:
        for e in por_viga.get(f"viga {b.label}", []):
            traza.add(e)
        _scoped(traza, build_beam_trace(b.design), f"viga {b.label}")
        for e in (b.detail.entries if b.detail is not None else []):
            traza.add(e)
    motivos = [fd.message] if fd.status is CheckStatus.FAIL else []
    motivos += [f"[{k}] {m}" for k, c in zapatas.items() for m in c.discard_reasons if m != fd.message]
    motivos += [f"[viga {b.label}] {m}" for b in disenos if b.design.status is CheckStatus.FAIL for m in b.design.messages if m]
    motivos += [f"[viga {b.label}] {e.description}: {e.equation_substituted[:240]}" for b in disenos if b.detail is not None
                for e in b.detail.entries if e.status is CheckStatus.FAIL]
    estado = CheckStatus.worst([e.status for e in traza.entries] + [c.overall_status for c in zapatas.values()]
                               + [b.status for b in disenos])
    volumen = sum(g.B_m * g.L_m * g.h_m for g in geometry.values()) + sum(
        v.spec.b_m * v.spec.h_m * max(b.end_m - b.start_m, 0.0) for v, b in zip(layout.beams, disenos))
    return FootingGroupResult(
        layout=layout, geometry=dict(geometry), footings=zapatas, placements=colocaciones, footprints=huellas,
        beams=tuple(disenos), solutions=soluciones, types=tipos, corrected=corregidas, trace=traza,
        overall_status=estado, discard_reasons=motivos, concrete_volume_m3=volumen,
        extra={"inner_top_bars": barras_interiores},
    )


def _fuerzas_en_zapata(layout, f, sol, n_zapatas, vigas, nombre) -> list[InnerForce]:
    """Las fuerzas sobre la zapata `f` en la combinación `nombre`, cada una en su posición real (ver `inner_planes`)."""
    fuerzas = []
    combo = next(c for c in f.loads.factored if c.name == nombre)
    fuerzas.append(InnerForce(f.x_m, f.y_m, combo.P_kN, combo.Mx_kNm, combo.My_kNm))
    por_v = {v.label: v for v in layout.beams}
    for e, fn in _aportes(layout)[f.label]:
        c = next(x for x in e.loads.factored if x.name == nombre)
        if e.footing is not None:
            fuerzas.append(InnerForce(e.x_m, e.y_m, c.P_kN, c.Mx_kNm, c.My_kNm))
            continue
        v = por_v[e.beam]
        xa, ya, xb, yb = _puntos(layout, v)
        jx, jy = (xa, ya) if v.a == f.label else (xb, yb)
        P, Mx, My = fn(c.P_kN, c.Mx_kNm, c.My_kNm)
        # La palanca la entrega en el punto de unión; `fn` la trasladó al eje de la zapata (Mx + P·dx).
        fuerzas.append(InnerForce(jx, jy, P, Mx - P * (jx - f.x_m), My - P * (jy - f.y_m)))
    for g in sol.loads[n_zapatas:]:                  # peso de las vigas, en sus puntos de unión
        if g.footprint == f.label:
            fuerzas.append(InnerForce(g.x_m, g.y_m, g.P_kN, g.Mx_kNm, g.My_kNm))
    for gv in vigas:
        if gv.label not in sol.multipliers or f.label not in (gv.a, gv.b):
            continue
        m1, l2 = sol.multipliers[gv.label]
        sentido = 1.0 if ((gv.xb_m - gv.xa_m) if gv.axis == "X" else (gv.yb_m - gv.ya_m)) > 0 else -1.0
        l1 = m1 * sentido                            # el multiplicador tal como sale del sistema KKT
        delta = (gv.xb_m - gv.xa_m) if gv.axis == "X" else (gv.yb_m - gv.ya_m)
        # Fuerza generalizada sobre cada zapata: −λ·∂g/∂u (ver `footing_grid`). Como carga puntual en su punto de unión:
        # en a, P = λ₂ y el momento de su pendiente λ₂·Δ − λ₁; en b, P = −λ₂ y λ₁.
        if gv.a == f.label:
            P, M, (x, y) = l2, l2 * delta - l1, (gv.xa_m, gv.ya_m)
        else:
            P, M, (x, y) = -l2, l1, (gv.xb_m, gv.yb_m)
        fuerzas.append(InnerForce(x, y, P, M if gv.axis == "X" else 0.0, M if gv.axis == "Y" else 0.0, beam_axis=gv.axis))
    return fuerzas


def _inner_planes(layout, f, g, huella, cand, soluciones, tipos, corregidas, vigas, concrete, steel, code, depth_params,
                  bars_out=None):
    """TBD-C18: los planos entre los elementos interiores de la zapata y el punzonamiento de cada uno."""
    combos = []
    for nombre, sol in soluciones.items():
        if tipos[nombre] != "FACTORIZADA":
            continue
        corr = next(c for c in corregidas[f.label].factored if c.name == nombre)
        own = next(c for c in f.loads.factored if c.name == nombre)
        f_cm = (own.composition.dead_load_factor if own.composition is not None
                else depth_params.self_weight_dead_load_factor)
        combos.append(InnerCombo(nombre, tuple(_fuerzas_en_zapata(layout, f, sol, len(layout.footings), vigas, nombre)),
                                 f_cm, corrected=(corr.P_kN, corr.Mx_kNm, corr.My_kNm), ref=(f.x_m, f.y_m)))
    cubierta = depth_params.top_cover.resolve_mm()[0] if depth_params.top_cover is not None else None
    entradas, motivos = check_inner_planes(
        bars_out=bars_out,
        label=f.label, B_m=g.B_m, L_m=g.L_m, h_m=g.h_m, d_m=cand.d_m, xc_m=huella.xc_m, yc_m=huella.yc_m,
        elements=[InnerElement(e.label, e.x_m, e.y_m, e.bx_m, e.by_m, e.element_type) for e in f.inner_elements],
        combos=combos, W_total_kN=cand.self_weight.W_total_kN, fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa,
        bar_type=steel.bar_type, code=code, As_bottom_x_m2=cand.rebar_x.As_provided_m2,
        As_bottom_y_m2=cand.rebar_y.As_provided_m2, bottom_db_mm=cand.rebar_x.diameter_mm or 15.9,
        top_cover_mm=cubierta, tension_declared=f.column.tension_punching_declared,
        rho_min_fy_MPa=steel.rho_min_fy_MPa)
    for e in entradas:
        cand.trace.add(e.model_copy(update={"scope": None}))
    return cand.model_copy(update={
        "overall_status": CheckStatus.worst([cand.overall_status] + [e.status for e in entradas]),
        "discard_reasons": cand.discard_reasons + [m for m in motivos if m not in cand.discard_reasons]})


def group_system_entries(layout, geometry, huellas, soluciones) -> list[CalculationTraceEntry]:
    declaradas = all(v.spec.stiffness_declaration is StiffnessDeclaration.DECLARADA_POR_PROYECTISTA
                     for v in layout.beams if v.rigid)
    salida = [CalculationTraceEntry(
        id="rigid_body_premise",
        description=(f"Premisa de vigas rígidas a flexión en el grupo {layout.label} "
                     f"({sum(v.rigid for v in layout.beams)} vigas de conexión; las {sum(not v.rigid for v in layout.beams)} "
                     "que solo cargan trabajan simplemente apoyadas)"),
        equation_symbolic="E.060 §15.2.6 exige evaluar la rigidez; no prescribe criterio con que hacerlo",
        equation_substituted=("Declarada por el proyectista en todas las vigas." if declaradas
                              else "Falta la declaración del proyectista en alguna viga."),
        result_value=0.0, result_unit="—",
        hypotheses=[RIGID_BODY_PREMISE, GRID_NOTE, STIFFNESS_DECLARED_NOTE if declaradas else STIFFNESS_NOT_DECLARED_NOTE],
        code_name="N/A (hipótesis de modelación)",
        code_reference="E.060 §15.2.6 (manda evaluar la rigidez de las vigas de conexión, sin prescribir método)",
        status=CheckStatus.INFO if declaradas else CheckStatus.NOT_VERIFIED,
        open_tbd=None if declaradas else "TBD-C1",
    )]
    nombre, sol = min(soluciones.items(), key=lambda kv: min(kv[1].min_pressure_kPa(k) for k in huellas))
    minimos = {k: sol.min_pressure_kPa(k) for k in huellas}
    salida.append(CalculationTraceEntry(
        id="grid_pressure", description=f"Planos de presión de la parrilla del grupo {layout.label}",
        equation_symbolic="p = w + a·(x − xc) + b·(y − yc) en cada zapata; KKT con las vigas (E7)",
        equation_substituted=(f"Combinación con la menor presión «{nombre}»: "
                              + ", ".join(f"{k}: σ_min = {v:.2f} kPa" for k, v in minimos.items())),
        result_value=min(minimos.values()), result_unit="kPa",
        hypotheses=[GRID_NOTE, CORRECTED_NOTE,
                    ("Ninguna combinación despega: con despegue el grupo se rechaza." if layout.uplift_rejection == "TODAS"
                     else FACTORED_UPLIFT_NOTE)],
        governing_combo=nombre, code_name="N/A (hipótesis de modelación)",
        code_reference="Equilibrio de zapatas rígidas unidas por vigas (E7)",
        status=CheckStatus.INFO if min(minimos.values()) >= -UPLIFT_TOL_KPA else CheckStatus.WARNING,
    ))
    for f in layout.footings:
        ejes = {GridBeam(v.label, v.a, v.b, *_puntos(layout, v)).axis for v in layout.beams_of(f.label)}
        libres = [d for d in ("X", "Y") if d not in ejes]
        salida.append(CalculationTraceEntry(
            id="group_footing_ties", scope=f.label,
            description=f"{f.label}: vigas en {', '.join(sorted(ejes)) or 'ninguna dirección'}",
            equation_symbolic="Dirección con viga: la excentricidad la equilibra la parrilla; sin viga: la zapata sola",
            equation_substituted=("Resiste sola en " + ", ".join(libres)) if libres else "Unida en X y en Y.",
            result_value=float(len(ejes)), result_unit="direcciones con viga",
            hypotheses=[GRID_NOTE] + ([FREE_DIRECTION_NOTE] if libres else []),
            code_name="N/A (hipótesis de modelación)", code_reference="E7 y E4 del proyectista", status=CheckStatus.INFO,
        ))
    return salida


SEISMIC_KIND = "CS"
GRAVITY_KINDS = frozenset({"CM", "CV"})


def _gravity_shear(layout, v, peso) -> float | None:
    """Cortante isostático de gravedad amplificado de la viga (Vg de §21.4.3.1 y §21.5.4.1): lo que descansa en ella y
    su peso, con la parte de gravedad (CM + CV) de las combinaciones FACTORIZADAS con sismo (9-4 de §9.2.3). None sin
    composición (modo directo): no se puede separar la gravedad."""
    sismicas = [c for f in layout.footings for c in f.loads.factored
                if c.composition is not None and any(k.kind == SEISMIC_KIND for k in c.composition.components)]
    if not sismicas:
        return None
    V = 0.0
    for e in layout.extra_loads:
        if e.beam != v.label:
            continue
        combos = [c for c in e.loads.factored if c.composition is not None
                  and any(k.kind == SEISMIC_KIND for k in c.composition.components)]
        if any(c.composition is None for c in e.loads.factored) or not combos:
            return None
        Pg = max(c.composition.total("P_kN", kinds=set(GRAVITY_KINDS)) for c in combos)
        if e.kind == "UNIFORME":
            V += abs(Pg) / 2.0
        else:
            t = min(max(_sobre_la_viga(layout, v, e)[0], 0.0), 1.0)
            V += abs(Pg) * max(t, 1.0 - t)
    if peso is not None:
        f = max((c.composition.dead_load_factor or 0.0) for c in sismicas)
        V += f * peso[0] / 2.0
    return V


def _anchor_ends(layout, v, huellas, cover_m) -> dict[str, float | None]:
    """Por extremo: el largo para anclar en su zapata (su largo en la dirección de la viga menos el recubrimiento), o
    None si otra viga de la misma dirección sale de esa zapata por el lado opuesto (barras continuas, §21.12.3.1)."""
    xa, ya, xb, yb = _puntos(layout, v)
    eje = _eje_de(layout, v)
    salida = {}
    for k, (px, py), (qx, qy) in ((v.a, (xa, ya), (xb, yb)), (v.b, (xb, yb), (xa, ya))):
        hacia = (qx - px) if eje == "X" else (qy - py)
        continua = False
        for w in layout.beams_of(k):
            if w.label == v.label or _eje_de(layout, w) != eje:
                continue
            wa = _puntos(layout, w)
            (mx, my), (ox, oy) = ((wa[0], wa[1]), (wa[2], wa[3])) if w.a == k else ((wa[2], wa[3]), (wa[0], wa[1]))
            otra = (ox - mx) if eje == "X" else (oy - my)
            if otra * hacia < 0:
                continua = True
        h = huellas[k]
        largo = h.Bx_m if eje == "X" else h.Ly_m
        salida[k] = None if continua else max(largo - cover_m, 0.0)
    return salida


def _detail(layout, v, gv, huellas, d, M_neg, M_pos, V_max, vano, peso, concrete, steel, code, depth_params):
    """Fase 15: barras, cortante por capacidad, estribos por zonas y anclaje de la viga (`beam_detailing`)."""
    eje = gv.axis
    cubierta = (depth_params.cover_override_mm if depth_params.cover_override_mm is not None
                else code.cover_footing_mm()[0]) / 1000.0
    recubrimiento = max(v.spec.h_m - v.spec.d_m - 0.0095 - 0.0159 / 2.0, 0.040)
    return detail_beam(
        label=v.label, b_m=v.spec.b_m, h_m=v.spec.h_m, cover_m=recubrimiento, clear_span_m=max(vano, 1e-3),
        Mu_negative_kNm=M_neg, Mu_positive_kNm=M_pos, Vu_analysis_kN=V_max, fc_MPa=concrete.fc_MPa,
        fy_MPa=steel.fy_MPa, fyt_MPa=min(steel.fy_MPa, 420.0), rigid=v.rigid,
        system=layout.lateral_systems.get(eje), system_declared=eje in layout.lateral_systems,
        Vu_gravity_kN=_gravity_shear(layout, v, peso) if v.rigid else None, Vu_seismic_x25_kN=None,
        ends=_anchor_ends(layout, v, huellas, cubierta))


def _eje_de(layout, v) -> str:
    return GridBeam(v.label, v.a, v.b, *_puntos(layout, v)).axis


def _puntos(layout, v):
    """Los dos puntos de unión de la viga: los declarados o, sin ellos, el eje de la columna de cada zapata."""
    por = {f.label: f for f in layout.footings}
    xa, ya = v.joint_a if v.joint_a is not None else (por[v.a].x_m, por[v.a].y_m)
    xb, yb = v.joint_b if v.joint_b is not None else (por[v.b].x_m, por[v.b].y_m)
    return xa, ya, xb, yb


def _local_demand(layout, v, gv, peso, con_composicion):
    """(M+, M−, V, texto) de lo que descansa en la viga, o None. Solo combinaciones FACTORIZADAS."""
    L = gv.length_m
    M_pos = M_neg = V = 0.0
    partes = []
    for e in layout.extra_loads:
        if e.beam != v.label:
            continue
        t, _ = _sobre_la_viga(layout, v, e)
        t = min(max(t, 0.0), 1.0)
        peor_pos = peor_neg = peor_v = 0.0
        for c in e.loads.factored:
            if e.kind == "UNIFORME":
                M, cortante = c.P_kN * L / 8.0, abs(c.P_kN) / 2.0
            else:
                M, cortante = c.P_kN * t * (1.0 - t) * L, abs(c.P_kN) * max(t, 1.0 - t)
            peor_pos, peor_neg, peor_v = max(peor_pos, M), max(peor_neg, -M), max(peor_v, cortante)
        M_pos, M_neg, V = M_pos + peor_pos, M_neg + peor_neg, V + peor_v
        partes.append(f"{e.label} ({e.kind.lower()}): M+ = {peor_pos:.2f}, M− = {peor_neg:.2f} kN·m, V = {peor_v:.2f} kN")
    if peso is not None:
        W = peso[0]
        if con_composicion:
            f = max((c.composition.dead_load_factor or 0.0) for z in layout.footings for c in z.loads.factored)
        else:
            f = v.spec.self_weight_dead_load_factor if v.spec.self_weight_dead_load_factor is not None else 1.0
        M_pos, V = M_pos + f * W * L / 8.0, V + f * W / 2.0
        partes.append(f"peso propio ({f:g}·{W:.2f} kN): M+ = {f * W * L / 8.0:.2f} kN·m, V = {f * W / 2.0:.2f} kN")
    if not partes:
        return None
    return M_pos, M_neg, V, f"L = {L:.2f} m entre uniones. " + "; ".join(partes)


# ------------------------------------------------------------------ búsqueda

# El desarrollo de la parrilla inferior con la columna contra un borde no mejora al crecer: la barra solo dispone del
# ancho de la columna hacia el lindero (E.060 §15.6.2, «a cada lado»), y una zapata mayor pide barras mayores. Se
# resuelve con gancho, barra menor o columna mayor: datos del proyectista, no geometría que la búsqueda pueda elegir.
MAX_CESIONES = 12   # veces que una zapata puede hacer ceder sitio a la misma vecina (evita la oscilación)
DEVELOPMENT_IDS = frozenset({"development_x", "development_y", "rebar_options_development_x",
                             "rebar_options_development_y"})
SEARCH_NOTE = (
    "Dimensionamiento iterativo (HEURÍSTICA DE BÚSQUEDA, declarada), como el del eje: cada zapata parte de un cuadrado "
    "de área P_servicio/q_adm; con despegue crecen las zapatas con tracción bajo ellas (todas si el grupo entero tira), "
    "en planta y luego en peralte, y cuando ya no pueden, las demás; si los cuadrados de partida chocan, se encogen "
    "hasta caber, y una zapata que no puede crecer en las dos direcciones crece en la que tiene sitio; cada zapata que falla crece en peralte si lo que falla depende del peralte y en planta en lo demás, sin chocar con "
    "sus vecinas ni dejar una viga sin vano; el desarrollo de la barra con la columna contra un borde no se persigue "
    "creciendo, porque no mejora. El resultado es la primera geometría que no falla en ese recorrido."
)


class FootingGroupSearch(BaseModel):
    side_min_m: float = Field(default=0.80, gt=0)
    side_max_m: float = Field(default=4.00, gt=0)
    side_step_m: float = Field(default=0.10, gt=0)
    h_min_m: float = Field(default=0.50, gt=0)
    h_max_m: float = Field(default=1.20, gt=0)
    h_step_m: float = Field(default=0.10, gt=0)
    max_iterations: int = Field(default=120, gt=0)
    # Sección de las vigas: dato del proyectista por defecto. Con `grow_beams`, una viga que falla crece en peralte
    # (y en ancho si lo que falla es la dimensión mínima de §21.12.3.2) hasta estos topes. Heurística de búsqueda.
    grow_beams: bool = False
    beam_h_step_m: float = Field(default=0.10, gt=0)
    beam_h_max_m: float = Field(default=1.20, gt=0)
    beam_h_min_m: float = Field(default=0.40, gt=0, description="Piso del peralte de viga en la poda")
    beam_b_step_m: float = Field(default=0.05, gt=0)
    beam_b_max_m: float = Field(default=0.60, gt=0)
    # Poda: hallada una geometría que no falla, se reduce cada zapata (y cada viga, con `grow_beams`) paso a paso
    # mientras el sistema siga sin fallar ni despegar. Quita lo que el recorrido de la búsqueda infló de más.
    prune: bool = False
    prune_max_solves: int = Field(default=400, gt=0)


@dataclass(frozen=True)
class FootingGroupSearchResult:
    result: FootingGroupResult | None
    iterations: int
    history: list
    note: str
    stopped_because: str


def minimum_sides(f: GroupFooting, search) -> tuple[float, float]:
    """(B, L) mínimos de la zapata: su elemento con la holgura declarada, y no menos que el mínimo de la búsqueda.

    Redondeados hacia arriba al paso. Un elemento largo (una placa, una zapata bajo muro) puede pasar del tope de la
    búsqueda: el tope no puede dejar al elemento fuera de su propia zapata."""
    redondear = lambda v: round(math.ceil(v / search.side_step_m - 1e-9) * search.side_step_m, 9)  # noqa: E731
    hx = f.clearance_x_m if f.edge_x else 0.0
    hy = f.clearance_y_m if f.edge_y else 0.0
    return (max(search.side_min_m, redondear(f.column.bx_m + 2 * hx)),
            max(search.side_min_m, redondear(f.column.by_m + 2 * hy)))


def maximum_sides(f: GroupFooting, search) -> tuple[float, float]:
    b, l = minimum_sides(f, search)
    return max(search.side_max_m, b), max(search.side_max_m, l)


def initial_group_geometry(layout: FootingGroupLayout, search: FootingGroupSearch, soil: SoilProfile):
    """Área de servicio sobre q_adm. Cuadrada si el elemento cabe; si es alargado, a lo largo del elemento y con el
    ancho que complete el área."""
    salida = {}
    for f in layout.footings:
        P = max((c.P_kN for c in f.loads.service), default=0.0)
        area = max(P, 0.0) / soil.qadm_kPa if soil.qadm_kPa > 0 else 0.0
        b_min, l_min = minimum_sides(f, search)
        b_max, l_max = maximum_sides(f, search)
        redondear = lambda v: round(math.ceil(v / search.side_step_m - 1e-9) * search.side_step_m, 9)  # noqa: E731
        lado = math.sqrt(area)
        B, L = max(lado, b_min), max(lado, l_min)
        if L > lado and B * L > area:        # alargado en Y: el largo lo pone el elemento
            B = max(b_min, area / L)
        elif B > lado and B * L > area:      # alargado en X
            L = max(l_min, area / B)
        salida[f.label] = GroupFootingGeometry(B_m=min(redondear(B), b_max), L_m=min(redondear(L), l_max),
                                               h_m=search.h_min_m)
    return salida


def _fit_initial_geometry(layout: FootingGroupLayout, search: FootingGroupSearch, geo: dict,
                          soil: SoilProfile | None = None) -> None:
    """Si las zapatas de partida chocan (columnas cercanas), encoge, de cada par, la que tiene más área de sobra
    respecto de la que pide su carga de servicio (P/q_adm), paso a paso y sin bajar del mínimo ni de su elemento con la
    holgura, hasta que quepan. Así una zapata bajo muro, que pide mucha área, no cede su sitio a una columna liviana.
    La presión la corrige después la búsqueda."""
    por = {f.label: f for f in layout.footings}

    def pedida(k):
        if soil is None or soil.qadm_kPa <= 0:
            return 1.0
        return max(max((c.P_kN for c in por[k].loads.service), default=0.0) / soil.qadm_kPa, 1e-6)

    def minimo(k, lado):
        return minimum_sides(por[k], search)[0 if lado == "B_m" else 1]

    for _ in range(2000):
        pares = conflicting_pairs(layout, geo)
        if not pares:
            return
        cambio = False
        for a, b, _ in pares:
            for k in sorted((a, b), key=lambda k: -geo[k].B_m * geo[k].L_m / pedida(k)):
                g = geo[k]
                nuevo = {lado: max(round(getattr(g, lado) - search.side_step_m, 9), minimo(k, lado)) for lado in ("B_m", "L_m")}
                if nuevo["B_m"] < g.B_m - 1e-9 or nuevo["L_m"] < g.L_m - 1e-9:
                    geo[k] = g.model_copy(update=nuevo)
                    cambio = True
                    break
        if not cambio:
            return


def _clave_resolucion(layout: FootingGroupLayout, geometry: dict) -> tuple:
    """Lo que cambia entre las resoluciones de UNA poda: las secciones de las vigas y la geometría de las zapatas. Las
    cargas, el suelo, los materiales y la disposición son los mismos en toda la poda."""
    return (tuple((b.label, b.a, b.b, b.rigid, b.spec.model_dump_json()) for b in layout.beams),
            tuple(sorted((k, g.model_dump_json()) for k, g in geometry.items())))


def _prune(layout, geo: dict, r, search, kw):
    """Reduce la geometría hallada sin dejar de cumplir. Devuelve (resultado, layout, reducciones aceptadas).

    Cada intento es una resolución completa del grupo: se acepta si nada despega, ninguna zapata falla, ninguna viga
    falla y el estado global no empeora. Recorre las zapatas de mayor a menor, primero en planta y luego en peralte, y
    después las vigas; repite hasta que una vuelta entera no acepta nada o se agota el tope de resoluciones."""
    por = {f.label: f for f in layout.footings}
    estado0 = r.overall_status
    resueltas = aceptadas = 0
    # Optimización del 2026-11-23: la poda vuelve a probar geometrías que ya rechazó (la resolución es determinista y
    # el estado de referencia no cambia en toda la poda). Se recuerdan solo las claves rechazadas, que pesan poco; el
    # contador de resoluciones avanza igual que antes, porque limita la poda (`prune_max_solves`).
    rechazadas: set = set()

    def cumple(lay, g):
        nonlocal resueltas
        resueltas += 1
        clave = _clave_resolucion(lay, g)
        if clave in rechazadas:
            return None
        x = _cumple(lay, g)
        if x is None:
            rechazadas.add(clave)
        return x

    def _cumple(lay, g):
        if geometry_conflicts(lay, g):
            return None
        try:
            x = solve_footing_group(lay, dict(g), **kw)
        except ValueError:
            return None
        if any(c.overall_status is CheckStatus.FAIL for c in x.footings.values()):
            return None
        if search.grow_beams and any(b.status is CheckStatus.FAIL for b in x.beams):
            return None
        return x if x.overall_status.severity <= estado0.severity else None

    def minimo(k, lado):
        f = por[k]
        c, hol = (f.column.bx_m, f.clearance_x_m if f.edge_x else 0.0) if lado == "B_m" else (
            f.column.by_m, f.clearance_y_m if f.edge_y else 0.0)
        return max(search.side_min_m, c + 2 * hol)

    for _ in range(40):
        cambio = False
        for k in sorted(geo, key=lambda k: -geo[k].B_m * geo[k].L_m):
            g = geo[k]
            for campos in (("B_m", "L_m"), ("B_m",), ("L_m",), ("h_m",)):
                nuevo = {}
                for c in campos:
                    piso = search.h_min_m if c == "h_m" else minimo(k, c)
                    paso = search.h_step_m if c == "h_m" else search.side_step_m
                    nuevo[c] = max(round(getattr(g, c) - paso, 9), piso)
                if all(abs(nuevo[c] - getattr(g, c)) < 1e-9 for c in campos) or resueltas >= search.prune_max_solves:
                    continue
                x = cumple(layout, dict(geo, **{k: g.model_copy(update=nuevo)}))
                if x is not None:
                    geo[k], r, cambio, aceptadas = g.model_copy(update=nuevo), x, True, aceptadas + 1
                    break
        if search.grow_beams:
            for v in list(layout.beams):
                sp = v.spec
                h = round(sp.h_m - search.beam_h_step_m, 9)
                if h < search.beam_h_min_m - 1e-9 or resueltas >= search.prune_max_solves:
                    continue
                nuevo = sp.model_copy(update={"h_m": h, "d_m": round(sp.d_m + h - sp.h_m, 9)})
                lay = layout.model_copy(update={"beams": [x.model_copy(update={"spec": nuevo}) if x.label == v.label else x
                                                          for x in layout.beams]})
                x = cumple(lay, geo)
                if x is not None:
                    layout, r, cambio, aceptadas = lay, x, True, aceptadas + 1
        if not cambio or resueltas >= search.prune_max_solves:
            break
    return r, layout, aceptadas


def size_footing_group(layout: FootingGroupLayout, search: FootingGroupSearch, **kw) -> FootingGroupSearchResult:
    geo = initial_group_geometry(layout, search, kw["soil"])
    _fit_initial_geometry(layout, search, geo, kw["soil"])
    historia = []
    encogidas: set[str] = set()
    angostas: dict[str, str] = {}

    def encoger_planta(k) -> bool:
        """Lo que depende del peralte y ya no puede crecer en peralte: en un grupo rígido una zapata mayor atrae más
        carga, de modo que se prueba una menor."""
        g = geo[k]
        f = next(x for x in layout.footings if x.label == k)
        piso_B = max(search.side_min_m, f.column.bx_m + 2 * (f.clearance_x_m if f.edge_x else 0.0))
        piso_L = max(search.side_min_m, f.column.by_m + 2 * (f.clearance_y_m if f.edge_y else 0.0))
        nueva = g.model_copy(update={"B_m": max(round(g.B_m - search.side_step_m, 9), piso_B),
                                     "L_m": max(round(g.L_m - search.side_step_m, 9), piso_L)})
        if (nueva.B_m, nueva.L_m) == (g.B_m, g.L_m):
            return False
        geo[k] = nueva
        encogidas.add(k)
        return True

    def crecer_viga(diseno) -> bool:
        nonlocal layout
        v = next(x for x in layout.beams if x.label == diseno.label)
        sp = v.spec
        if not diseno.design.dimensional.ok and sp.b_m < search.beam_b_max_m - 1e-9:
            nuevo = sp.model_copy(update={"b_m": min(round(sp.b_m + search.beam_b_step_m, 9), search.beam_b_max_m)})
        elif sp.h_m < search.beam_h_max_m - 1e-9:
            h = min(round(sp.h_m + search.beam_h_step_m, 9), search.beam_h_max_m)
            nuevo = sp.model_copy(update={"h_m": h, "d_m": round(sp.d_m + h - sp.h_m, 9)})
        elif sp.b_m < search.beam_b_max_m - 1e-9:
            nuevo = sp.model_copy(update={"b_m": min(round(sp.b_m + search.beam_b_step_m, 9), search.beam_b_max_m)})
        else:
            return False
        layout = layout.model_copy(update={"beams": [x.model_copy(update={"spec": nuevo}) if x.label == v.label else x
                                                     for x in layout.beams]})
        return True

    cesiones: dict[tuple[str, str], int] = {}
    protegidas: set[str] = set()

    def ceder(k, cambio) -> bool:
        """`k` quiere crecer con `cambio` y choca: las vecinas con las que choca, si no fallan, se achican un paso en la
        misma dirección. Se acepta solo si así desaparece todo choque de `k`."""
        g = geo[k]
        nueva = g.model_copy(update=cambio)
        prueba = dict(geo, **{k: nueva})
        otras = {b if a == k else a for a, b, m in conflicting_pairs(layout, prueba) if k in (a, b) and a != b}
        if not otras or any(j in protegidas or cesiones.get((k, j), 0) >= MAX_CESIONES for j in otras):
            return False
        for j in otras:
            gj = prueba[j]
            fj = next(x for x in layout.footings if x.label == j)
            pisos = dict(zip(("B_m", "L_m"), minimum_sides(fj, search)))
            menos = {lado: max(round(getattr(gj, lado) - search.side_step_m, 9), pisos[lado]) for lado in cambio}
            if all(abs(menos[lado] - getattr(gj, lado)) < 1e-9 for lado in menos):
                return False
            prueba[j] = gj.model_copy(update=menos)
        if any(k in (a, b) for a, b, _ in conflicting_pairs(layout, prueba)):
            return False
        for j in otras:
            geo[j] = prueba[j]
            cesiones[(k, j)] = cesiones.get((k, j), 0) + 1
        geo[k] = nueva
        return True

    def crecer_planta(k, solo=None, ceder_sitio=False):
        # Primero las dos dimensiones; si choca con una vecina, solo la que quepa (zapata rectangular). Una dimensión
        # que el despegue pidió no agrandar (`angostas`) no crece. `solo`: crecer únicamente esa dimensión.
        g = geo[k]
        tope = dict(zip(("B_m", "L_m"), maximum_sides(next(x for x in layout.footings if x.label == k), search)))
        mas = lambda v, lado: min(round(v + search.side_step_m, 9), tope[lado])  # noqa: E731
        opciones = ({"B_m": mas(g.B_m, "B_m"), "L_m": mas(g.L_m, "L_m")}, {"B_m": mas(g.B_m, "B_m")},
                    {"L_m": mas(g.L_m, "L_m")})
        if solo is not None:
            opciones = ({solo: mas(getattr(g, solo), solo)},)
        posibles = []
        for cambio in opciones:
            if solo is None and angostas.get(k) in cambio:
                continue
            nueva = g.model_copy(update=cambio)
            if (nueva.B_m, nueva.L_m) == (g.B_m, g.L_m):
                continue
            if geometry_conflicts(layout, dict(geo, **{k: nueva})):
                posibles.append(cambio)
                continue
            geo[k] = nueva
            return True
        # Bloqueada: que cedan sitio las vecinas que no fallan. Solo para una zapata que falla una verificación; en la
        # corrección del despegue no, porque las vecinas se empujarían unas a otras sin fin.
        return ceder_sitio and any(ceder(k, cambio) for cambio in posibles if len(cambio) == 1)

    def en_linea(k, eje) -> list[str]:
        """Las demás zapatas unidas a k por una cadena de vigas en esa dirección: giran con ella."""
        vistos, cola = {k}, [k]
        while cola:
            actual = cola.pop()
            for v in layout.beams_of(actual):
                if _eje_de(layout, v) != eje:
                    continue
                for o in (v.a, v.b):
                    if o not in vistos:
                        vistos.add(o)
                        cola.append(o)
        return sorted(vistos - {k})

    def corregir_giro(k, detalle) -> bool:
        """Despegue por giro, según su dirección dominante.

        Sin viga en esa dirección la zapata resiste sola (E4): crece en esa dirección, que es la que le da inercia; si no
        cabe, gana peso con el peralte. Con viga, el giro es el de toda la línea: crecen las demás zapatas de la línea
        (más rigidez al giro) y la que despega gana peso con el peralte. Agrandarla en planta solo le alarga el brazo."""
        _, _, _, caida_x, caida_y = detalle
        eje, dim = ("X", "B_m") if caida_x >= caida_y else ("Y", "L_m")
        if not any(_eje_de(layout, v) == eje for v in layout.beams_of(k)):
            return crecer_planta(k, solo=dim) or crecer_peralte(k)
        cambio = any([crecer_planta(o) for o in en_linea(k, eje) if o not in encogidas])
        return crecer_peralte(k) or cambio

    def crecer_peralte(k):
        g = geo[k]
        if g.h_m >= search.h_max_m - 1e-9:
            return False
        geo[k] = g.model_copy(update={"h_m": min(round(g.h_m + search.h_step_m, 9), search.h_max_m)})
        return True

    for i in range(1, search.max_iterations + 1):
        foto = {k: (g.B_m, g.L_m, g.h_m) for k, g in geo.items()}
        try:
            r = solve_footing_group(layout, dict(geo), **kw)
        except GroupUplift as exc:
            historia.append((foto, str(exc)[:300]))
            # Cada zapata que despega se corrige según la dirección de su giro (`corregir_giro`). Si ninguna puede,
            # crecen sus vecinas por viga, luego las demás (más rigidez y más peso del conjunto) y al final el peralte.
            cambio = any([corregir_giro(k, exc.detail[k]) for k in exc.labels if k in exc.detail and k not in encogidas])
            if not cambio:
                vecinas = sorted({o for k in exc.labels for v in layout.beams_of(k) for o in (v.a, v.b)}
                                 - set(exc.labels) - encogidas)
                otras = [f.label for f in layout.footings
                         if f.label not in exc.labels and f.label not in vecinas and f.label not in encogidas]
                for crecer, etiquetas in ((crecer_planta, vecinas), (crecer_planta, otras),
                                          (crecer_peralte, list(exc.labels)), (crecer_peralte, vecinas + otras)):
                    cambio = any([crecer(k) for k in etiquetas])
                    if cambio:
                        break
            if not cambio:
                return FootingGroupSearchResult(None, i, historia, SEARCH_NOTE, str(exc))
            continue
        except ValueError as exc:
            historia.append((foto, str(exc)[:300]))
            return FootingGroupSearchResult(None, i, historia, SEARCH_NOTE, str(exc))
        fallan = {k: c for k, c in r.footings.items() if c.overall_status is CheckStatus.FAIL}
        vigas_fallan = [b for b in r.beams if b.status is CheckStatus.FAIL] if search.grow_beams else []
        if not fallan and not vigas_fallan:
            historia.append((foto, r.overall_status.value))
            if search.prune:
                r, layout, podas = _prune(layout, geo, r, search, kw)
                historia.append(({k: (g.B_m, g.L_m, g.h_m) for k, g in geo.items()}, f"poda: {podas} reducciones aceptadas"))
            return FootingGroupSearchResult(r, i, historia, SEARCH_NOTE, "")
        historia.append((foto, "; ".join(
            [f"{k}: {', '.join(sorted({e.id for e in c.trace.entries if e.status is CheckStatus.FAIL}))}"
             for k, c in fallan.items()] + [f"viga {b.label}" for b in vigas_fallan])))
        protegidas.clear()
        protegidas.update(fallan)
        cambio = any([crecer_viga(b) for b in vigas_fallan])
        solo_desarrollo = []
        for k, c in fallan.items():
            todas = {e.id for e in c.trace.entries if e.status is CheckStatus.FAIL}
            ids = todas - DEVELOPMENT_IDS
            # El desarrollo sí mejora al crecer en una dirección SIN borde (la columna centrada en ella): el voladizo
            # da largo a la barra. Contra un borde no mejora (E.060 §15.6.2), y entonces se informa.
            fk = next(x for x in layout.footings if x.label == k)
            libres = [lado for d, lado, borde in (("x", "B_m", fk.edge_x), ("y", "L_m", fk.edge_y))
                      if borde is None and ({f"development_{d}", f"rebar_options_development_{d}"} & todas)]
            if libres and any([crecer_planta(k, solo=lado, ceder_sitio=True) for lado in libres]):
                cambio = True
                if not ids:
                    continue
            if not ids:
                solo_desarrollo.append(k)
            elif any("no cabe en la zapata" in m for m in c.discard_reasons):
                # La sección crítica de punzonamiento no cabe (d/2 mayor que el voladizo): hace falta planta, no peralte.
                encogidas.discard(k)
                cambio = crecer_planta(k, ceder_sitio=True) or cambio
            elif ids <= DEPTH_GOVERNED_IDS:
                cambio = crecer_peralte(k) or encoger_planta(k) or cambio
            else:
                cambio = crecer_planta(k, ceder_sitio=True) or crecer_peralte(k) or cambio
        if not cambio:
            motivo = "Topes de planta y de peralte alcanzados."
            if vigas_fallan and not fallan:
                motivo = ("Las vigas " + ", ".join(b.label for b in vigas_fallan) + " no cumplen ni con la sección "
                          "máxima de la búsqueda.")
            if solo_desarrollo:
                motivo = (f"El desarrollo de la parrilla inferior no alcanza en {', '.join(solo_desarrollo)} y no se "
                          "resuelve creciendo (columna contra el borde, E.060 §15.6.2): declare gancho, limite el "
                          "diámetro o revise la sección de la columna.")
            return FootingGroupSearchResult(r, i, historia, SEARCH_NOTE, motivo)
    return FootingGroupSearchResult(None, search.max_iterations, historia, SEARCH_NOTE,
                                    f"Tope de {search.max_iterations} iteraciones alcanzado.")


GroupFooting.model_rebuild()
