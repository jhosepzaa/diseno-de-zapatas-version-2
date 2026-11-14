"""Eje de zapatas conectadas (Fase 14, decisiones E1, E2 y E4 del proyectista, 2026-11-13).

Una fila de zapatas de UNA columna cada una, alineadas a lo largo de un eje y unidas por vigas de cimentación:
zapata de lindero al ras en un extremo (o en los dos), zapatas interiores y vigas entre zapatas consecutivas. Es
la solución del PDF de la sesión 17 para los ejes 4, 5, 6 y 8 del edificio (`docs/fase14_cimentacion_como_sesion17.md`).

MODELO
======
- E2 A: el eje es UN cuerpo rígido con una recta de presión a lo largo de la viga sobre TODAS sus huellas
  (`engine.analysis.rigid_axis`, el mismo de V3-f). Isostático: dos incógnitas y dos ecuaciones; k_s se cancela
  (TBD-C2). Es L1 A y V3-f A extendidos a N zapatas. Hipótesis de modelación, no exigencia normativa: E.060
  §15.2.6 pide evaluar la rigidez de la viga y la responde el proyectista (TBD-C1, decisión 4).
- Cada zapata recibe su carga CORREGIDA —la que reproduce bajo ella la recta del eje— y se diseña con el motor
  de la aislada (`evaluate_candidate`), como las dos zapatas de la conectada. Su presión, su punzonamiento, su
  cortante, su flexión, su estabilidad y lo demás son los de siempre.
- E4 A: en la dirección PERPENDICULAR al eje, cada zapata resiste sola su excentricidad. Una zapata contra un
  lindero perpendicular al eje (`transverse_edge`) queda con la columna al ras de ese borde y se verifica como una
  aislada de lindero en esa dirección, con el modelo de presión que eligió el proyectista. La viga se supone SIN
  rigidez a torsión: no lleva ese momento a otras zapatas.
- Cada viga entre zapatas consecutivas se diseña con el diagrama del cuerpo rígido en su vano libre, con el
  diseño de viga de siempre (`design_connecting_beam`).
- Con despegue en alguna combinación (presión negativa en algún punto del eje), el eje se rechaza, como la
  conectada y V3-f: la recta deja de valer.
- E6 (2026-11-13): una zapata cuya carga corregida factorizada es ≤ 0 —la columna la levanta— se diseña como
  zapata de CONTRAPESO (`design_field`): con la recta sin despegue su reacción R = P + f_CM·W es ≥ 0, y la losa
  trabaja con la cara superior en tracción. Antes del 2026-11-13 se rechazaba (CARGA_NETA_ASCENDENTE).

LO QUE NO HACE (declarado)
==========================
- Zapatas de dos columnas dentro del eje (las combinadas de los ejes 1 y 2 del PDF): fuera de este módulo.
- Peso propio EXPLÍCITO de la viga: se rechaza, como en el eje vía. La viga va EN_CARGAS_DE_COLUMNA o DESPRECIADO.
- Torsión de la viga (E4): no se calcula.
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
from engine.analysis.connecting_beam_statics import _SAMPLES, design_extreme
from engine.analysis.rigid_axis import AxisFootprint, AxisLoad, RigidAxisSolution, solve_rigid_axis
from engine.beam.beam_trace import build_beam_trace
from engine.beam.connecting_beam import SeismicContext, design_connecting_beam
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.connected_layout import BeamSelfWeightMode, ConnectingBeamSpec, StiffnessDeclaration
from engine.domain.loads import ComponentAction, LoadCaseSet, LoadCombination, LoadComposition, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import SoilProfile
from engine.foundation.connected_solver import _scoped
from engine.foundation.depth_solver import DepthSearchParameters, evaluate_candidate
from engine.foundation.self_weight import compute_self_weight
from engine.soil.foundation_depth import check_foundation_depth
from engine.foundation.tied_footing import BeamDemand, beam_design_demand, demand_for_beam, tie_footing
from engine.foundation.via_axis import SpanDesign, _factor_peso
from engine.results.calculation_trace import CalculationTrace, CalculationTraceEntry
from engine.results.footing_candidate import FootingCandidate
from engine.results.status import CheckStatus

# Columnas «alineadas»: sus ejes no se separan más que esto en la dirección perpendicular a la viga. Más allá la viga
# llegaría excéntrica a una columna y trabajaría a torsión, que el modelo no tiene (E4). Tolerancia de dibujo.
ALIGNMENT_TOLERANCE_M = 0.001

FOOTING_AXIS_NOTE = (
    "E2 A (decisión del proyectista, 2026-11-13): el eje de zapatas unidas por vigas es UN cuerpo rígido con una "
    "recta de presión a lo largo de la viga sobre todas sus huellas (L1 A y V3-f A extendidos a N zapatas). Es "
    "isostático y el módulo de balasto se cancela. Hipótesis de modelación, no exigencia de la norma: E.060 §15.2.6 "
    "pide evaluar la rigidez y la responde el proyectista."
)
TRANSVERSE_EDGE_NOTE = (
    "E4 A (decisión del proyectista, 2026-11-13): en la dirección perpendicular al eje la zapata resiste sola su "
    "excentricidad, como una aislada de lindero, con el modelo de presión elegido por el proyectista. La viga se "
    "supone sin rigidez a torsión y no lleva ese momento a otras zapatas. Hipótesis de modelación, no norma."
)
CORRECTED_LOAD_NOTE = (
    "Carga corregida de la zapata: la que, con su propio peso en el centroide, reproduce bajo su huella la recta "
    "de presión del eje (P = R − W; M = ∫s·p dA − P·s_col − W·c). El momento perpendicular al eje y las fuerzas "
    "horizontales son los de su propia columna (E4)."
)


class AxisFooting(BaseModel):
    """Una zapata del eje, con su columna en su posición de la planta (m, SI).

    `edge`: zapata contra el lindero del INICIO (menor coordenada del eje) o del FIN; la cara de la columna queda al
    ras de ese borde de la zapata. `transverse_edge`: E4, lindero perpendicular al eje del lado de menor (MIN) o mayor
    (MAX) coordenada."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    column: Column
    loads: LoadCaseSet
    along_m: float
    across_m: float
    edge: Literal["INICIO", "FIN"] | None = None
    transverse_edge: Literal["MIN", "MAX"] | None = None
    # Holgura de la cara de la columna al borde de lindero de la zapata; cero = al ras (como `EdgeAnchor`).
    edge_clearance_m: float = Field(default=0.0, ge=0.0)
    transverse_clearance_m: float = Field(default=0.0, ge=0.0)
    hook_type_x: Literal["ninguno", "90", "180"] = "ninguno"
    hook_type_y: Literal["ninguno", "90", "180"] = "ninguno"
    top_hook_type_x: Literal["ninguno", "90", "180"] = "ninguno"
    top_hook_type_y: Literal["ninguno", "90", "180"] = "ninguno"


class FootingAxisLayout(BaseModel):
    """El eje completo: sus zapatas en orden y la sección de sus vigas (una sola, declarada)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    axis: Literal["X", "Y"]
    footings: list[AxisFooting] = Field(..., min_length=2)
    beam: ConnectingBeamSpec

    @model_validator(mode="after")
    def _coherente(self) -> "FootingAxisLayout":
        z = self.footings
        etiquetas = [f.label for f in z]
        if len(set(etiquetas)) != len(etiquetas):
            raise ValueError(f"Eje {self.label}: etiquetas de zapata repetidas: {etiquetas}.")
        if any(b.along_m <= a.along_m for a, b in zip(z, z[1:])):
            raise ValueError(f"Eje {self.label}: las zapatas deben ir en orden creciente a lo largo del eje {self.axis}.")
        if max(f.across_m for f in z) - min(f.across_m for f in z) > ALIGNMENT_TOLERANCE_M:
            raise ValueError(
                f"Eje {self.label}: las columnas no están alineadas (sus coordenadas perpendiculares difieren más de "
                f"{ALIGNMENT_TOLERANCE_M * 1000:.0f} mm). La viga llegaría excéntrica y trabajaría a torsión, que este "
                "modelo no tiene (E4)."
            )
        if any(f.edge == "INICIO" for f in z[1:]) or any(f.edge == "FIN" for f in z[:-1]):
            raise ValueError(f"Eje {self.label}: solo la primera zapata va contra el lindero del INICIO y solo la última "
                             "contra el del FIN.")
        if self.beam.self_weight_mode is BeamSelfWeightMode.EXPLICITO:
            raise ValueError(
                f"Eje {self.label}: el peso propio EXPLÍCITO de la viga no está implementado en un eje de N zapatas. "
                "Declárelo en las cargas de columna o despréciselo."
            )
        nombres = [sorted(c.name for c in f.loads.service) + ["|"] + sorted(c.name for c in f.loads.factored) for f in z]
        if any(n != nombres[0] for n in nombres[1:]):
            raise ValueError(f"Eje {self.label}: todas las columnas deben traer las mismas combinaciones.")
        if not z[0].loads.factored:
            raise ValueError(f"Eje {self.label}: no hay combinaciones FACTORIZADAS; la viga se diseña con cargas amplificadas.")
        return self


class AxisFootingGeometry(BaseModel):
    B_m: float = Field(..., gt=0, description="A lo largo de X")
    L_m: float = Field(..., gt=0, description="A lo largo de Y")
    h_m: float = Field(..., gt=0)


class AxisUplift(ValueError):
    """DESPEGUE de la recta del eje. `labels`: las zapatas con presión negativa en algún borde (todas si la carga
    total del eje es de tracción). Lo usa la búsqueda para saber cuáles agrandar."""

    def __init__(self, message: str, labels: list[str]):
        super().__init__(message)
        self.labels = labels


@dataclass(frozen=True)
class FootingAxisResult:
    layout: FootingAxisLayout
    geometry: dict[str, AxisFootingGeometry]
    footings: dict[str, FootingCandidate]
    placements: dict[str, ColumnPlacement]
    centers: dict[str, tuple[float, float]]
    footprints: dict[str, AxisFootprint]
    spans: tuple[SpanDesign, ...]
    solutions: dict[str, RigidAxisSolution]
    types: dict[str, str]
    corrected: dict[str, LoadCaseSet]
    trace: CalculationTrace
    overall_status: CheckStatus
    discard_reasons: list[str]
    concrete_volume_m3: float
    extra: dict = field(default_factory=dict)


# ------------------------------------------------------------------ geometría


def _a_lo_largo(axis: str, c: Column) -> tuple[float, float]:
    """(lado de la columna a lo largo del eje, lado perpendicular)."""
    return (c.bx_m, c.by_m) if axis == "X" else (c.by_m, c.bx_m)


def _dims(axis: str, g: AxisFootingGeometry) -> tuple[float, float]:
    """(largo de la zapata a lo largo del eje, ancho perpendicular)."""
    return (g.B_m, g.L_m) if axis == "X" else (g.L_m, g.B_m)


def placement_of(axis: str, f: AxisFooting, g: AxisFootingGeometry) -> ColumnPlacement:
    """Dónde va la columna sobre su zapata: al ras del borde de lindero, o centrada."""
    c_lar, c_tr = _a_lo_largo(axis, f.column)
    d_lar, d_tr = _dims(axis, g)
    h_lar = f.edge_clearance_m if f.edge else 0.0
    h_tr = f.transverse_clearance_m if f.transverse_edge else 0.0
    if d_lar < c_lar + 2.0 * h_lar - 1e-9 or d_tr < c_tr + 2.0 * h_tr - 1e-9:
        raise ValueError(f"{f.label}: la columna no cabe en la zapata {g.B_m:.2f} × {g.L_m:.2f} m con su holgura al lindero.")
    o_lar = {"INICIO": -1.0, "FIN": 1.0}.get(f.edge or "", 0.0) * ((d_lar - c_lar) / 2.0 - h_lar)
    o_tr = {"MIN": -1.0, "MAX": 1.0}.get(f.transverse_edge or "", 0.0) * ((d_tr - c_tr) / 2.0 - h_tr)
    ox, oy = (o_lar, o_tr) if axis == "X" else (o_tr, o_lar)
    return ColumnPlacement(column=f.column, offset_x_m=ox, offset_y_m=oy)


def center_of(axis: str, f: AxisFooting, p: ColumnPlacement) -> tuple[float, float]:
    """Centro de la zapata en la planta (x, y)."""
    x_col, y_col = (f.along_m, f.across_m) if axis == "X" else (f.across_m, f.along_m)
    return x_col - p.offset_x_m, y_col - p.offset_y_m


def _M(c, axis: str) -> float:
    """Momento que desplaza la resultante A LO LARGO del eje (E.050 art. 28.1)."""
    return c.Mx_kNm if axis == "X" else c.My_kNm


def _corregida(base: LoadCombination, axis: str, P: float, M: float, comp: LoadComposition | None) -> LoadCombination:
    """La combinación de la columna con P y el momento del eje corregidos; lo perpendicular, intacto (E4)."""
    campos = {"P_kN": P, "composition": comp,
              "description": (base.description + " [carga corregida por el cuerpo rígido del eje]").strip()}
    campos["Mx_kNm" if axis == "X" else "My_kNm"] = M
    return base.model_copy(update=campos)


# ------------------------------------------------------------------ estática


def axis_statics(layout: FootingAxisLayout, geometry: dict[str, AxisFootingGeometry], *, soil: SoilProfile,
                 concrete: MaterialConcrete):
    """La recta de cada combinación y las cargas corregidas de cada zapata, con su composición.

    Devuelve (huellas, colocaciones, centros, soluciones, tipos, corregidas). Lanza ValueError con DESPEGUE."""
    eje = layout.axis
    z = layout.footings
    faltan = [f.label for f in z if f.label not in geometry]
    if faltan:
        raise ValueError(f"Eje {layout.label}: faltan las dimensiones de {faltan}.")
    colocaciones = {f.label: placement_of(eje, f, geometry[f.label]) for f in z}
    centros = {f.label: center_of(eje, f, colocaciones[f.label]) for f in z}
    huellas = {}
    for f in z:
        lar, tr = _dims(eje, geometry[f.label])
        c = centros[f.label][0] if eje == "X" else centros[f.label][1]
        huellas[f.label] = AxisFootprint(f.label, c - lar / 2.0, c + lar / 2.0, tr)
    orden = list(huellas.values())
    for a, b in zip(orden, orden[1:]):
        if b.start_m < a.end_m - 1e-9:
            raise ValueError(f"Eje {layout.label}: las zapatas {a.label} y {b.label} se superponen.")
    pesos = {
        f.label: compute_self_weight(
            B_m=geometry[f.label].B_m, L_m=geometry[f.label].L_m, h_m=geometry[f.label].h_m, Df_m=soil.Df_m,
            concrete_unit_weight_kNm3=concrete.unit_weight_kNm3, soil_unit_weight_kNm3=soil.gamma_kNm3,
        ).W_total_kN
        for f in z
    }
    refs = {f.label: f.along_m for f in z}

    soluciones: dict[str, RigidAxisSolution] = {}
    tipos: dict[str, str] = {}
    datos: list[tuple] = []
    despegues: list[str] = []
    con_traccion: set[str] = set()
    for grupo in ("service", "factored"):
        for base in getattr(z[0].loads, grupo):
            combos = {f.label: next(c for c in getattr(f.loads, grupo) if c.name == base.name) for f in z}
            f_w = _factor_peso(list(combos.values()))
            cargas = [AxisLoad(k, refs[k], c.P_kN, _M(c, eje)) for k, c in combos.items()]
            sol = solve_rigid_axis(orden, cargas, {k: f_w * w for k, w in pesos.items()})
            soluciones[base.name] = sol
            tipos[base.name] = base.type.value
            datos.append((grupo, base, combos, f_w, sol))
            if sol.uplift():
                despegues.append(f"«{base.name}»: σ_min = {sol.sigma_extremes_kPa()[0]:.2f} kPa")
                if sol.P_total_kN <= 0.0:
                    con_traccion.update(huellas)
                else:
                    con_traccion.update(k for k, h in huellas.items()
                                        if min(sol.pressure_kPa(h.start_m), sol.pressure_kPa(h.end_m)) < 0.0)
    if despegues:
        raise AxisUplift(f"DESPEGUE en el eje {layout.label}: " + "; ".join(despegues)
                         + ". La recta de presión del eje deja de valer: hace falta más área o más peso (contrapeso, E6).",
                         [f.label for f in z if f.label in con_traccion])

    # Composición por superposición: la recta es LINEAL en las cargas.
    def respuesta(cargas, w) -> dict[str, tuple[float, float]]:
        parcial = solve_rigid_axis(orden, cargas, w)
        return {k: parcial.corrected(k, refs[k]) for k in refs}

    uni_P = {k: respuesta([AxisLoad(k, refs[k], 1.0, 0.0)], {}) for k in refs}
    uni_M = {k: respuesta([AxisLoad(k, refs[k], 0.0, 1.0)], {}) for k in refs}
    uni_W = respuesta([], pesos)

    corregidas: dict[str, dict[str, list[LoadCombination]]] = {k: {"service": [], "factored": []} for k in refs}
    escala_s = max(h.end_m for h in orden) - min(h.start_m for h in orden)
    for grupo, base, combos, f_w, sol in datos:
        comps: dict[str, list[ComponentAction]] | None = None
        if all(c.composition is not None for c in combos.values()):
            comps = {k: [] for k in refs}
            for k_o in refs:
                for g in combos[k_o].composition.components:
                    m_g = _M(g, eje)
                    for k in refs:
                        P = g.P_kN * uni_P[k_o][k][0] + m_g * uni_M[k_o][k][0]
                        M = g.P_kN * uni_P[k_o][k][1] + m_g * uni_M[k_o][k][1]
                        propia = k == k_o
                        m_tr = (g.My_kNm if eje == "X" else g.Mx_kNm) if propia else 0.0
                        comps[k].append(g.model_copy(update={
                            "P_kN": P,
                            "Mx_kNm": M if eje == "X" else m_tr,
                            "My_kNm": m_tr if eje == "X" else M,
                            "Hx_kN": g.Hx_kN if propia else 0.0,
                            "Hy_kN": g.Hy_kN if propia else 0.0,
                            "origin": g.origin if propia else None,
                        }))
            if f_w != 0.0:
                for k in refs:
                    P, M = f_w * uni_W[k][0], f_w * uni_W[k][1]
                    comps[k].append(ComponentAction(
                        case_name=ENGINE_FOOTING_WEIGHT_CASE, kind="CM", level=None, factor=f_w, origin=ORIGIN_ENGINE,
                        P_kN=P, Mx_kNm=M if eje == "X" else 0.0, My_kNm=M if eje == "Y" else 0.0, Hx_kN=0.0, Hy_kN=0.0,
                    ))
        for k in refs:
            P, M = sol.corrected(k, refs[k])
            comp = None
            if comps is not None:
                escala = max(abs(sol.P_total_kN), 1.0) * max(escala_s, 1.0)
                if (abs(sum(c.P_kN for c in comps[k]) - P) > 1e-7 * escala
                        or abs(sum(_M(c, eje) for c in comps[k]) - M) > 1e-7 * escala):
                    raise ValueError(f"Eje {layout.label}, «{base.name}»: las componentes no suman la carga corregida.")
                comp = LoadComposition(components=comps[k], dead_load_factor=combos[k].composition.dead_load_factor,
                                       redistributed=True)
            corregidas[k][grupo].append(_corregida(combos[k], eje, P, M, comp))
    corregidas_set = {k: LoadCaseSet(service=v["service"], factored=v["factored"]) for k, v in corregidas.items()}
    return huellas, colocaciones, centros, soluciones, tipos, corregidas_set


# ------------------------------------------------------------------ solver


def solve_footing_axis(
    layout: FootingAxisLayout,
    geometry: dict[str, AxisFootingGeometry],
    *,
    soil: SoilProfile,
    concrete: MaterialConcrete,
    steel: MaterialSteel,
    code,
    contact_model,
    depth_params: DepthSearchParameters,
    seismic: SeismicContext | None = None,
    longitudinal_db_mm: float = 25.4,
    stirrup_diameter_mm: float = 9.525,
    n_legs: int = 2,
) -> FootingAxisResult:
    """Resuelve el eje para UNA geometría de sus zapatas (ver el encabezado)."""
    eje = layout.axis
    huellas, colocaciones, centros, soluciones, tipos, corregidas = axis_statics(
        layout, geometry, soil=soil, concrete=concrete)

    # --- Las zapatas, con el motor de la aislada ----------------------------------------------------------
    zapatas: dict[str, FootingCandidate] = {}
    completas: dict[str, FootingCandidate] = {}
    for f in layout.footings:
        g = geometry[f.label]
        completas[f.label] = evaluate_candidate(
            B_m=g.B_m, L_m=g.L_m, h_m=g.h_m, column=f.column, soil=soil, concrete=concrete, steel=steel,
            load_case_set=corregidas[f.label], code=code, contact_model=contact_model,
            depth_params=depth_params.model_copy(update={
                "hook_type_x": f.hook_type_x, "hook_type_y": f.hook_type_y,
                "top_hook_type_x": f.top_hook_type_x, "top_hook_type_y": f.top_hook_type_y,
            }),
            placement=colocaciones[f.label],
        )
        # E8 (la viga toma la flexión a lo largo del eje) y E9 (el suelo restringe el movimiento lateral).
        zapatas[f.label] = tie_footing(completas[f.label], {eje.lower()})

    # --- Las vigas: una por vano, con el diagrama del eje y las caras de sus zapatas (E8) -------------------
    demandas = []
    factorizadas = [s for k, s in soluciones.items() if tipos[k] == "FACTORIZADA"]
    vanos: list[SpanDesign] = []
    for a, b in zip(layout.footings, layout.footings[1:]):
        s0, s1 = huellas[a.label].end_m, huellas[b.label].start_m
        if s1 <= s0 + 1e-9:
            raise ValueError(f"Eje {layout.label}: las zapatas {a.label} y {b.label} se tocan; no queda vano para la viga.")
        luz = b.along_m - a.along_m - _a_lo_largo(eje, a.column)[0] / 2.0 - _a_lo_largo(eje, b.column)[0] / 2.0
        muestras = [s0 + (s1 - s0) * i / _SAMPLES for i in range(_SAMPLES + 1)]
        M_pos = M_neg = V_max = 0.0
        for sol in factorizadas:
            tol = 1e-9 * max(sol.P_total_kN, 1.0) * max(sol.s_end_m - sol.s_start_m, 1.0)
            Ms = [sol.M(s) for s in muestras]
            M_pos = max(M_pos, design_extreme(max(Ms), tol))
            M_neg = max(M_neg, design_extreme(-min(Ms), tol))
            V_max = max(V_max, max(abs(sol.V(s)) for s in muestras))
        M_neg, M_pos, V_max, entrada = beam_design_demand(
            f"{a.label}-{b.label}", BeamDemand(M_pos, M_neg, V_max),
            {k: demand_for_beam(completas[k], eje.lower()) for k in (a.label, b.label)})
        demandas.append(entrada)
        diseno = design_connecting_beam(
            b_m=layout.beam.b_m, h_m=layout.beam.h_m, d_m=layout.beam.d_m, clear_span_m=luz,
            Mu_negative_kNm=M_neg, Mu_positive_kNm=M_pos, Vu_kN=V_max,
            fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, longitudinal_db_mm=longitudinal_db_mm,
            sum_Pu_kN=max(max(c.P_kN for c in corregidas[k].factored) for k in (a.label, b.label)),
            seismic=seismic or SeismicContext(qadm_kPa=soil.qadm_kPa),
            stirrup_diameter_mm=stirrup_diameter_mm, n_legs=n_legs,
        )
        vanos.append(SpanDesign(f"{a.label}-{b.label}", s0, s1, luz, M_neg, M_pos, V_max, diseno))

    # --- Traza ------------------------------------------------------------------------------------------
    trace = CalculationTrace()
    for e in axis_system_entries(layout, geometry, huellas, soluciones):
        trace.add(e)
    # E.050 art. 26.2, una sola vez para el eje: todas sus zapatas comparten Df (como en la conectada, cuyo
    # `_scoped` lo omite de cada zapata para no repetirlo).
    fd = check_foundation_depth(soil.Df_m, soil.founded_on_rock)
    trace.add(CalculationTraceEntry(
        id="foundation_depth", description=f"Profundidad mínima de cimentación, común a las zapatas del eje {layout.label}",
        equation_symbolic="Df >= 0,80 m (salvo cimentación sobre roca)", equation_substituted=fd.equation_substituted,
        result_value=fd.Df_m, result_unit="m", hypotheses=fd.hypotheses, code_name="E.050",
        code_reference=fd.code_reference, status=fd.status,
    ))
    for f in layout.footings:
        _scoped(trace, zapatas[f.label].trace, f.label)
    for v, entrada in zip(vanos, demandas):
        trace.add(entrada)
        _scoped(trace, build_beam_trace(v.design), f"viga {v.label}")

    motivos = [fd.message] if fd.status is CheckStatus.FAIL else []
    motivos += [f"[{k}] {m}" for k, c in zapatas.items() for m in c.discard_reasons if m != fd.message]
    motivos += [f"[viga {v.label}] {m}" for v in vanos if v.design.status is CheckStatus.FAIL for m in v.design.messages if m]
    estado = CheckStatus.worst([e.status for e in trace.entries] + [c.overall_status for c in zapatas.values()]
                               + [v.design.status for v in vanos])
    volumen = sum(geometry[k].B_m * geometry[k].L_m * geometry[k].h_m for k in geometry) + sum(
        layout.beam.b_m * layout.beam.h_m * (v.end_m - v.start_m) for v in vanos)
    return FootingAxisResult(
        layout=layout, geometry=dict(geometry), footings=zapatas, placements=colocaciones, centers=centros,
        footprints=huellas, spans=tuple(vanos), solutions=soluciones, types=tipos, corrected=corregidas,
        trace=trace, overall_status=estado, discard_reasons=motivos, concrete_volume_m3=volumen,
    )


def axis_system_entries(layout: FootingAxisLayout, geometry, huellas, soluciones) -> list[CalculationTraceEntry]:
    """La premisa del cuerpo rígido (TBD-C1), la recta del eje y la nota E4 de cada zapata contra un lindero lateral."""
    declarada = layout.beam.stiffness_declaration is StiffnessDeclaration.DECLARADA_POR_PROYECTISTA
    salida = [CalculationTraceEntry(
        id="rigid_body_premise",
        description=f"Premisa de que el eje {layout.label} gira como un solo cuerpo rígido con sus {len(huellas)} zapatas.",
        equation_symbolic="E.060 §15.2.6 exige evaluar la rigidez; no prescribe criterio con que hacerlo",
        equation_substituted=("Declaración del proyectista: el modelo adoptado satisface §15.2.6." if declarada
                              else "Sin declaración del proyectista."),
        result_value=0.0, result_unit="—",
        hypotheses=[RIGID_BODY_PREMISE, FOOTING_AXIS_NOTE,
                    STIFFNESS_DECLARED_NOTE if declarada else STIFFNESS_NOT_DECLARED_NOTE],
        code_name="N/A (hipótesis de modelación)",
        code_reference="E.060 §15.2.6 (manda evaluar la rigidez de las vigas de conexión, sin prescribir método)",
        status=CheckStatus.INFO if declarada else CheckStatus.NOT_VERIFIED,
        open_tbd=None if declarada else "TBD-C1",
    )]
    nombre, sol = min(soluciones.items(), key=lambda kv: kv[1].sigma_extremes_kPa()[0])
    s_min, s_max = sol.sigma_extremes_kPa()
    detalle = " | ".join(f"{k}: [{h.start_m:.3f}, {h.end_m:.3f}] × {h.width_m:.3f} m" for k, h in huellas.items())
    salida.append(CalculationTraceEntry(
        id="rigid_axis_pressure",
        description=f"Recta de presión del eje {layout.label} sobre sus {len(huellas)} zapatas",
        equation_symbolic="p(s) = P/A + (M_o − P·x_c)/I · (s − x_c), sobre todas las huellas del eje",
        equation_substituted=(f"{detalle} | combinación con la menor presión «{nombre}»: p₀ = {sol.p0:.3f} kPa, "
                              f"p₁ = {sol.p1:+.4f} kPa/m, x_c = {sol.x_c:.4f} m, σ = [{s_min:.2f}, {s_max:.2f}] kPa"),
        result_value=s_min, result_unit="kPa",
        hypotheses=[FOOTING_AXIS_NOTE, CORRECTED_LOAD_NOTE,
                    "Ninguna combinación despega: con despegue el eje se rechaza, como la conectada."],
        governing_combo=nombre,
        code_name="N/A (hipótesis de modelación)",
        code_reference="Equilibrio de un cuerpo rígido (E2 A; L1 A y V3-f A extendidos)",
        status=CheckStatus.INFO,
    ))
    for f in layout.footings:
        if f.transverse_edge is None:
            continue
        salida.append(CalculationTraceEntry(
            id="transverse_edge_footing",
            scope=f.label,
            description=f"{f.label}: zapata contra un lindero perpendicular al eje ({f.transverse_edge})",
            equation_symbolic="Columna al ras del borde lateral; la excentricidad perpendicular la resiste la zapata sola",
            equation_substituted=(f"B × L = {geometry[f.label].B_m:.3f} × {geometry[f.label].L_m:.3f} m; "
                                  "presión, punzonamiento, cortante y flexión con la columna descentrada"),
            result_value=0.0, result_unit="—",
            hypotheses=[TRANSVERSE_EDGE_NOTE],
            code_name="N/A (hipótesis de modelación)",
            code_reference="E4 A del proyectista; la presión la verifica el modelo de contacto elegido",
            status=CheckStatus.INFO,
        ))
    return salida


# ------------------------------------------------------------------ búsqueda

# Verificaciones que se resuelven con más peralte; las demás, con más planta. Heurística de búsqueda, declarada.
DEPTH_GOVERNED_IDS = frozenset({
    "punching", "min_depth", "shear_x", "shear_y", "shear_oneway_x", "shear_oneway_y", "anchorage",
    "column_anchorage", "supported_element_anchorage", "flexure_x", "flexure_y",
})

SEARCH_NOTE = (
    "Dimensionamiento iterativo (HEURÍSTICA DE BÚSQUEDA, declarada): cada zapata parte de un cuadrado de área "
    "P_servicio/q_adm —la ayuda de predimensionamiento habitual, no un criterio—, redondeado al paso y no menor que "
    "su columna; el peralte parte del mínimo. Se resuelve el eje entero y cada zapata que falla crece: en peralte si "
    "lo que falla depende del peralte (punzonamiento, cortante, flexión, anclaje, peralte mínimo), en planta en lo "
    "demás. Se repite hasta que nada falle o se agoten los topes. Cada geometría se verifica completa; el resultado "
    "es la primera que no falla en ese recorrido, no la menor posible."
)


class FootingAxisSearch(BaseModel):
    side_min_m: float = Field(default=0.80, gt=0)
    side_max_m: float = Field(default=4.00, gt=0)
    side_step_m: float = Field(default=0.10, gt=0)
    h_min_m: float = Field(default=0.50, gt=0)
    h_max_m: float = Field(default=1.20, gt=0)
    h_step_m: float = Field(default=0.10, gt=0)
    max_iterations: int = Field(default=60, gt=0)


@dataclass(frozen=True)
class FootingAxisSearchResult:
    result: FootingAxisResult | None
    iterations: int
    history: list[tuple[dict, str]]
    note: str
    stopped_because: str


def _arriba(v: float, paso: float) -> float:
    return round(math.ceil(v / paso - 1e-9) * paso, 9)


def initial_geometry(layout: FootingAxisLayout, search: FootingAxisSearch, soil: SoilProfile) -> dict[str, AxisFootingGeometry]:
    """El punto de partida de la búsqueda: un cuadrado de área P_servicio,máx / q_adm (ver SEARCH_NOTE)."""
    salida = {}
    for f in layout.footings:
        P = max((c.P_kN for c in f.loads.service), default=0.0)
        lado = math.sqrt(max(P, 0.0) / soil.qadm_kPa) if soil.qadm_kPa > 0 else search.side_min_m
        lado = max(lado, search.side_min_m, f.column.bx_m, f.column.by_m)
        lado = min(_arriba(lado, search.side_step_m), search.side_max_m)
        salida[f.label] = AxisFootingGeometry(B_m=lado, L_m=lado, h_m=search.h_min_m)
    return salida


def size_footing_axis(layout: FootingAxisLayout, search: FootingAxisSearch, **solver_kwargs) -> FootingAxisSearchResult:
    """Dimensiona el eje con la heurística de SEARCH_NOTE. `solver_kwargs` son los de `solve_footing_axis`."""
    soil = solver_kwargs["soil"]
    geo = initial_geometry(layout, search, soil)
    historia: list[tuple[dict, str]] = []

    def crecer_planta(k: str) -> bool:
        g = geo[k]
        if g.B_m >= search.side_max_m - 1e-9 and g.L_m >= search.side_max_m - 1e-9:
            return False
        nueva = g.model_copy(update={"B_m": min(round(g.B_m + search.side_step_m, 9), search.side_max_m),
                                     "L_m": min(round(g.L_m + search.side_step_m, 9), search.side_max_m)})
        # No crece contra una vecina: debe quedar vano para la viga.
        prueba = dict(geo, **{k: nueva})
        tramos = {}
        for f in layout.footings:
            p = placement_of(layout.axis, f, prueba[f.label])
            c = center_of(layout.axis, f, p)[0 if layout.axis == "X" else 1]
            lar = _dims(layout.axis, prueba[f.label])[0]
            tramos[f.label] = (c - lar / 2.0, c + lar / 2.0)
        orden = [tramos[f.label] for f in layout.footings]
        if any(b[0] <= a[1] + 1e-9 for a, b in zip(orden, orden[1:])):
            return False
        geo[k] = nueva
        return True

    def crecer_peralte(k: str) -> bool:
        g = geo[k]
        if g.h_m >= search.h_max_m - 1e-9:
            return False
        geo[k] = g.model_copy(update={"h_m": min(round(g.h_m + search.h_step_m, 9), search.h_max_m)})
        return True

    for i in range(1, search.max_iterations + 1):
        foto = {k: (g.B_m, g.L_m, g.h_m) for k, g in geo.items()}
        try:
            r = solve_footing_axis(layout, dict(geo), **solver_kwargs)
        except ValueError as exc:
            texto = str(exc)
            historia.append((foto, texto[:300]))
            if isinstance(exc, AxisUplift):
                # La recta despega: crecen las zapatas con tracción bajo ellas (todas si el eje entero tira).
                cambio = any([crecer_planta(k) for k in (exc.labels or [layout.footings[0].label, layout.footings[-1].label])])
            else:
                return FootingAxisSearchResult(None, i, historia, SEARCH_NOTE, texto)
            if not cambio:
                return FootingAxisSearchResult(None, i, historia, SEARCH_NOTE, "Topes de planta alcanzados con despegue.")
            continue
        fallan = {k: c for k, c in r.footings.items() if c.overall_status is CheckStatus.FAIL}
        if not fallan:
            historia.append((foto, r.overall_status.value))
            return FootingAxisSearchResult(r, i, historia, SEARCH_NOTE, "")
        historia.append((foto, "; ".join(f"{k}: {', '.join(sorted({e.id for e in c.trace.entries if e.status is CheckStatus.FAIL}))}"
                                         for k, c in fallan.items())))
        cambio = False
        for k, c in fallan.items():
            ids = {e.id for e in c.trace.entries if e.status is CheckStatus.FAIL}
            if ids and ids <= DEPTH_GOVERNED_IDS:
                cambio = crecer_peralte(k) or crecer_planta(k) or cambio
            else:
                cambio = crecer_planta(k) or crecer_peralte(k) or cambio
        if not cambio:
            return FootingAxisSearchResult(r, i, historia, SEARCH_NOTE, "Topes de planta y de peralte alcanzados.")
    return FootingAxisSearchResult(None, search.max_iterations, historia, SEARCH_NOTE,
                                   f"Tope de {search.max_iterations} iteraciones alcanzado.")
