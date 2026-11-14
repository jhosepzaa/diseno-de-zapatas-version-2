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
from engine.analysis.footing_grid import GridBeam, GridFootprint, GridLoad, GridSolution, solve_footing_grid
from engine.beam.beam_trace import build_beam_trace
from engine.beam.connecting_beam import ConnectingBeamResult, SeismicContext, design_connecting_beam
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.connected_layout import BeamSelfWeightMode, ConnectingBeamSpec, StiffnessDeclaration
from engine.domain.loads import ComponentAction, LoadCaseSet, LoadCombination, LoadComposition
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import SoilProfile
from engine.foundation.connected_solver import _scoped
from engine.foundation.depth_solver import DepthSearchParameters, evaluate_candidate
from engine.foundation.self_weight import compute_self_weight
from engine.foundation.tied_footing import BeamDemand, beam_design_demand, demand_for_beam, tie_footing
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


class GroupBeam(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    a: str
    b: str
    spec: ConnectingBeamSpec


class FootingGroupLayout(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    footings: list[GroupFooting] = Field(..., min_length=2)
    beams: list[GroupBeam] = Field(..., min_length=1)

    @model_validator(mode="after")
    def _coherente(self) -> "FootingGroupLayout":
        etiquetas = [f.label for f in self.footings]
        if len(set(etiquetas)) != len(etiquetas):
            raise ValueError(f"Grupo {self.label}: etiquetas de zapata repetidas.")
        por = {f.label: f for f in self.footings}
        if len({v.label for v in self.beams}) != len(self.beams):
            raise ValueError(f"Grupo {self.label}: etiquetas de viga repetidas.")
        pares = set()
        for v in self.beams:
            if v.a not in por or v.b not in por or v.a == v.b:
                raise ValueError(f"Viga {v.label}: debe unir dos zapatas distintas del grupo.")
            par = frozenset((v.a, v.b))
            if par in pares:
                raise ValueError(f"Viga {v.label}: ya hay otra viga entre {v.a} y {v.b}.")
            pares.add(par)
            fa, fb = por[v.a], por[v.b]
            GridBeam(v.label, v.a, v.b, fa.x_m, fa.y_m, fb.x_m, fb.y_m).axis  # noqa: B018 — alineación
            if v.spec.self_weight_mode is BeamSelfWeightMode.EXPLICITO:
                raise ValueError(f"Viga {v.label}: el peso propio EXPLÍCITO no está implementado en el grupo de zapatas. "
                                 "Declárelo en las cargas de columna o despréciselo.")
        nombres = [sorted(c.name for c in f.loads.service) + ["|"] + sorted(c.name for c in f.loads.factored)
                   for f in self.footings]
        if any(n != nombres[0] for n in nombres[1:]):
            raise ValueError(f"Grupo {self.label}: todas las columnas deben traer las mismas combinaciones.")
        if not self.footings[0].loads.factored:
            raise ValueError(f"Grupo {self.label}: no hay combinaciones FACTORIZADAS.")
        return self

    def beams_of(self, label: str) -> list[GroupBeam]:
        return [v for v in self.beams if label in (v.a, v.b)]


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
    def __init__(self, message: str, labels: list[str]):
        super().__init__(message)
        self.labels = labels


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


def geometry_conflicts(layout: FootingGroupLayout, geometry: dict[str, GroupFootingGeometry]) -> list[str]:
    """Zapatas que se superponen, y vigas sin vano libre entre sus zapatas."""
    _, h = _huellas(layout, geometry)
    lista = list(h.values())
    malos = []
    for i, a in enumerate(lista):
        for b in lista[i + 1:]:
            if (abs(a.xc_m - b.xc_m) < (a.Bx_m + b.Bx_m) / 2 - 1e-9) and (abs(a.yc_m - b.yc_m) < (a.Ly_m + b.Ly_m) / 2 - 1e-9):
                malos.append(f"las zapatas {a.label} y {b.label} se superponen")
    for v in layout.beams:
        s0, s1 = _vano_libre(layout, h, v)
        if s1 <= s0 + 1e-9:
            malos.append(f"la viga {v.label} no tiene vano libre")
    return malos


def _vano_libre(layout, huellas, v: GroupBeam) -> tuple[float, float]:
    """(s0, s1) del vano libre, medidos desde el punto de unión con `v.a` a lo largo de la viga."""
    por = {f.label: f for f in layout.footings}
    fa, fb = por[v.a], por[v.b]
    ha, hb = huellas[v.a], huellas[v.b]
    if GridBeam(v.label, v.a, v.b, fa.x_m, fa.y_m, fb.x_m, fb.y_m).axis == "X":
        sentido = 1.0 if fb.x_m > fa.x_m else -1.0
        borde_a = ha.xc_m + sentido * ha.Bx_m / 2
        borde_b = hb.xc_m - sentido * hb.Bx_m / 2
        return sentido * (borde_a - fa.x_m), sentido * (borde_b - fa.x_m)
    sentido = 1.0 if fb.y_m > fa.y_m else -1.0
    borde_a = ha.yc_m + sentido * ha.Ly_m / 2
    borde_b = hb.yc_m - sentido * hb.Ly_m / 2
    return sentido * (borde_a - fa.y_m), sentido * (borde_b - fa.y_m)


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
    vigas = [GridBeam(v.label, v.a, v.b, por[v.a].x_m, por[v.a].y_m, por[v.b].x_m, por[v.b].y_m) for v in layout.beams]
    lista = list(huellas.values())
    pesos = {k: compute_self_weight(B_m=g.B_m, L_m=g.L_m, h_m=g.h_m, Df_m=soil.Df_m,
                                    concrete_unit_weight_kNm3=concrete.unit_weight_kNm3,
                                    soil_unit_weight_kNm3=soil.gamma_kNm3).W_total_kN for k, g in geometry.items()}
    z = layout.footings
    soluciones, tipos, datos, despegues, con_traccion = {}, {}, [], [], set()
    for grupo in ("service", "factored"):
        for base in getattr(z[0].loads, grupo):
            combos = {f.label: next(c for c in getattr(f.loads, grupo) if c.name == base.name) for f in z}
            f_w = _factor_peso(list(combos.values()))
            cargas = [GridLoad(k, por[k].x_m, por[k].y_m, c.P_kN, c.Mx_kNm, c.My_kNm) for k, c in combos.items()]
            sol = solve_footing_grid(lista, cargas, vigas, {k: f_w * w for k, w in pesos.items()})
            soluciones[base.name], tipos[base.name] = sol, base.type.value
            datos.append((grupo, base, combos, f_w, sol))
            arriba = sol.uplift_labels()
            if arriba:
                despegues.append(f"«{base.name}» en {', '.join(arriba)}")
                con_traccion.update(huellas if sol.total_load_kN <= 0.0 else arriba)
    if despegues:
        raise GroupUplift(f"DESPEGUE en el grupo {layout.label}: " + "; ".join(despegues)
                          + ". Hace falta más área o más peso (contrapeso, E6).",
                          [f.label for f in z if f.label in con_traccion])

    escala = max(max(h.xc_m for h in lista) - min(h.xc_m for h in lista),
                 max(h.yc_m for h in lista) - min(h.yc_m for h in lista), 1.0)

    def respuesta(cargas, w):
        # Ruido de cancelación (CLAUDE.md §10): un residuo de 1e-13 no es momento. Sin filtrarlo, una zapata sin viga
        # en una dirección recibiría un momento espurio y la estabilidad lo trataría como demanda.
        parcial = solve_footing_grid(lista, cargas, vigas, w)
        carga = max(abs(parcial.total_load_kN), 1.0)
        return {k: tuple(denoise_moment_kNm(x, carga * escala) for x in parcial.corrected(k, por[k].x_m, por[k].y_m))
                for k in por}

    uni = {k: (respuesta([GridLoad(k, por[k].x_m, por[k].y_m, 1.0)], {}),
               respuesta([GridLoad(k, por[k].x_m, por[k].y_m, 0.0, 1.0, 0.0)], {}),
               respuesta([GridLoad(k, por[k].x_m, por[k].y_m, 0.0, 0.0, 1.0)], {})) for k in por}
    uni_W = respuesta([], pesos)
    corregidas = {k: {"service": [], "factored": []} for k in por}
    for grupo, base, combos, f_w, sol in datos:
        comps = None
        if all(c.composition is not None for c in combos.values()):
            comps = {k: [] for k in por}
            for k_o in por:
                uP, uMx, uMy = uni[k_o]
                for g in combos[k_o].composition.components:
                    for k in por:
                        v = [g.P_kN * uP[k][i] + g.Mx_kNm * uMx[k][i] + g.My_kNm * uMy[k][i] for i in range(3)]
                        propia = k == k_o
                        comps[k].append(g.model_copy(update={
                            "P_kN": v[0], "Mx_kNm": v[1], "My_kNm": v[2],
                            "Hx_kN": g.Hx_kN if propia else 0.0, "Hy_kN": g.Hy_kN if propia else 0.0,
                            "origin": g.origin if propia else None,
                        }))
            if f_w != 0.0:
                for k in por:
                    P, Mx, My = (f_w * x for x in uni_W[k])
                    comps[k].append(ComponentAction(case_name=ENGINE_FOOTING_WEIGHT_CASE, kind="CM", level=None,
                                                    factor=f_w, origin=ORIGIN_ENGINE, P_kN=P, Mx_kNm=Mx, My_kNm=My,
                                                    Hx_kN=0.0, Hy_kN=0.0))
        for k in por:
            ruido = max(abs(sol.total_load_kN), 1.0) * escala
            P, Mx, My = (denoise_moment_kNm(x, ruido) for x in sol.corrected(k, por[k].x_m, por[k].y_m))
            comp = None
            if comps is not None:
                tol = 1e-7 * max(abs(sol.total_load_kN), 1.0) * escala
                for campo, valor in (("P_kN", P), ("Mx_kNm", Mx), ("My_kNm", My)):
                    if abs(sum(getattr(c, campo) for c in comps[k]) - valor) > tol:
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
    for f in layout.footings:
        g = geometry[f.label]
        completas[f.label] = evaluate_candidate(
            B_m=g.B_m, L_m=g.L_m, h_m=g.h_m, column=f.column, soil=soil, concrete=concrete, steel=steel,
            load_case_set=corregidas[f.label], code=code, contact_model=contact_model,
            depth_params=depth_params.model_copy(update={
                "hook_type_x": f.hook_type_x, "hook_type_y": f.hook_type_y,
                "top_hook_type_x": f.top_hook_type_x, "top_hook_type_y": f.top_hook_type_y}),
            placement=colocaciones[f.label],
        )
        # E8 y E9: lo que toma la viga en cada dirección con viga, y la estabilidad que restringe el suelo.
        direcciones = {_eje_de(layout, v).lower() for v in layout.beams_of(f.label)}
        zapatas[f.label] = tie_footing(completas[f.label], direcciones)
    por = {f.label: f for f in layout.footings}
    demandas = []
    factorizadas = [s for k, s in soluciones.items() if tipos[k] == "FACTORIZADA"]
    disenos = []
    for v, gv in zip(layout.beams, vigas):
        s0, s1 = _vano_libre(layout, huellas, v)
        lado = (lambda c: c.bx_m) if gv.axis == "X" else (lambda c: c.by_m)
        luz = gv.length_m - lado(por[v.a].column) / 2 - lado(por[v.b].column) / 2
        M_pos = M_neg = V_max = 0.0
        for sol in factorizadas:
            tol = 1e-9 * max(abs(sol.total_load_kN), 1.0) * max(gv.length_m, 1.0)
            Ms = [sol.beam_moment(gv, s) for s in (s0, s1)]
            M_pos = max(M_pos, design_extreme(max(Ms), tol))
            M_neg = max(M_neg, design_extreme(-min(Ms), tol))
            V_max = max(V_max, abs(sol.beam_shear(gv)))
        M_neg, M_pos, V_max, entrada = beam_design_demand(
            v.label, BeamDemand(M_pos, M_neg, V_max),
            {k: demand_for_beam(completas[k], gv.axis.lower()) for k in (v.a, v.b)})
        demandas.append(entrada)
        d = design_connecting_beam(
            b_m=v.spec.b_m, h_m=v.spec.h_m, d_m=v.spec.d_m, clear_span_m=luz, Mu_negative_kNm=M_neg,
            Mu_positive_kNm=M_pos, Vu_kN=V_max, fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa,
            longitudinal_db_mm=longitudinal_db_mm,
            sum_Pu_kN=max(max(c.P_kN for c in corregidas[k].factored) for k in (v.a, v.b)),
            seismic=seismic or SeismicContext(qadm_kPa=soil.qadm_kPa),
            stirrup_diameter_mm=stirrup_diameter_mm, n_legs=n_legs,
        )
        disenos.append(GroupBeamDesign(v.label, gv.axis, s0, s1, luz, M_neg, M_pos, V_max, d))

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
    for b, entrada in zip(disenos, demandas):
        traza.add(entrada)
        _scoped(traza, build_beam_trace(b.design), f"viga {b.label}")
    motivos = [fd.message] if fd.status is CheckStatus.FAIL else []
    motivos += [f"[{k}] {m}" for k, c in zapatas.items() for m in c.discard_reasons if m != fd.message]
    motivos += [f"[viga {b.label}] {m}" for b in disenos if b.design.status is CheckStatus.FAIL for m in b.design.messages if m]
    estado = CheckStatus.worst([e.status for e in traza.entries] + [c.overall_status for c in zapatas.values()]
                               + [b.design.status for b in disenos])
    volumen = sum(g.B_m * g.L_m * g.h_m for g in geometry.values()) + sum(
        v.spec.b_m * v.spec.h_m * (b.end_m - b.start_m) for v, b in zip(layout.beams, disenos))
    return FootingGroupResult(
        layout=layout, geometry=dict(geometry), footings=zapatas, placements=colocaciones, footprints=huellas,
        beams=tuple(disenos), solutions=soluciones, types=tipos, corrected=corregidas, trace=traza,
        overall_status=estado, discard_reasons=motivos, concrete_volume_m3=volumen,
    )


def group_system_entries(layout, geometry, huellas, soluciones) -> list[CalculationTraceEntry]:
    declaradas = all(v.spec.stiffness_declaration is StiffnessDeclaration.DECLARADA_POR_PROYECTISTA for v in layout.beams)
    salida = [CalculationTraceEntry(
        id="rigid_body_premise",
        description=f"Premisa de vigas rígidas a flexión en el grupo {layout.label} ({len(layout.beams)} vigas)",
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
        hypotheses=[GRID_NOTE, CORRECTED_NOTE, "Ninguna combinación despega: con despegue el grupo se rechaza."],
        governing_combo=nombre, code_name="N/A (hipótesis de modelación)",
        code_reference="Equilibrio de zapatas rígidas unidas por vigas (E7)", status=CheckStatus.INFO,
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


def _eje_de(layout, v) -> str:
    return GridBeam(v.label, v.a, v.b, *_puntos(layout, v)).axis


def _puntos(layout, v):
    por = {f.label: f for f in layout.footings}
    return por[v.a].x_m, por[v.a].y_m, por[v.b].x_m, por[v.b].y_m


# ------------------------------------------------------------------ búsqueda

# El desarrollo de la parrilla inferior con la columna contra un borde no mejora al crecer: la barra solo dispone del
# ancho de la columna hacia el lindero (E.060 §15.6.2, «a cada lado»), y una zapata mayor pide barras mayores. Se
# resuelve con gancho, barra menor o columna mayor: datos del proyectista, no geometría que la búsqueda pueda elegir.
DEVELOPMENT_IDS = frozenset({"development_x", "development_y", "rebar_options_development_x",
                             "rebar_options_development_y"})
SEARCH_NOTE = (
    "Dimensionamiento iterativo (HEURÍSTICA DE BÚSQUEDA, declarada), como el del eje: cada zapata parte de un cuadrado "
    "de área P_servicio/q_adm; con despegue crecen las zapatas con tracción bajo ellas (todas si el grupo entero tira), "
    "en planta y luego en peralte, y cuando ya no pueden, las demás; cada zapata que falla crece en peralte si lo que falla depende del peralte y en planta en lo demás, sin chocar con "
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


@dataclass(frozen=True)
class FootingGroupSearchResult:
    result: FootingGroupResult | None
    iterations: int
    history: list
    note: str
    stopped_because: str


def initial_group_geometry(layout: FootingGroupLayout, search: FootingGroupSearch, soil: SoilProfile):
    salida = {}
    for f in layout.footings:
        P = max((c.P_kN for c in f.loads.service), default=0.0)
        lado = math.sqrt(max(P, 0.0) / soil.qadm_kPa) if soil.qadm_kPa > 0 else search.side_min_m
        lado = max(lado, search.side_min_m, f.column.bx_m, f.column.by_m)
        lado = min(round(math.ceil(lado / search.side_step_m - 1e-9) * search.side_step_m, 9), search.side_max_m)
        salida[f.label] = GroupFootingGeometry(B_m=lado, L_m=lado, h_m=search.h_min_m)
    return salida


def size_footing_group(layout: FootingGroupLayout, search: FootingGroupSearch, **kw) -> FootingGroupSearchResult:
    geo = initial_group_geometry(layout, search, kw["soil"])
    historia = []

    def crecer_planta(k):
        g = geo[k]
        if g.B_m >= search.side_max_m - 1e-9 and g.L_m >= search.side_max_m - 1e-9:
            return False
        nueva = g.model_copy(update={"B_m": min(round(g.B_m + search.side_step_m, 9), search.side_max_m),
                                     "L_m": min(round(g.L_m + search.side_step_m, 9), search.side_max_m)})
        if geometry_conflicts(layout, dict(geo, **{k: nueva})):
            return False
        geo[k] = nueva
        return True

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
            # Primero las que despegan (más área, luego más peso); si ya no pueden crecer, las demás: en un grupo
            # rígido el despegue es un volteo del conjunto, y lo corrige también llevar el centroide de las huellas
            # hacia la resultante o sumar peso del otro lado.
            otras = [f.label for f in layout.footings if f.label not in exc.labels]
            cambio = False
            for crecer, etiquetas in ((crecer_planta, exc.labels), (crecer_peralte, exc.labels),
                                      (crecer_planta, otras), (crecer_peralte, otras)):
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
        if not fallan:
            historia.append((foto, r.overall_status.value))
            return FootingGroupSearchResult(r, i, historia, SEARCH_NOTE, "")
        historia.append((foto, "; ".join(f"{k}: {', '.join(sorted({e.id for e in c.trace.entries if e.status is CheckStatus.FAIL}))}"
                                         for k, c in fallan.items())))
        cambio = False
        solo_desarrollo = []
        for k, c in fallan.items():
            ids = {e.id for e in c.trace.entries if e.status is CheckStatus.FAIL} - DEVELOPMENT_IDS
            if not ids:
                solo_desarrollo.append(k)
            elif ids <= DEPTH_GOVERNED_IDS:
                cambio = crecer_peralte(k) or crecer_planta(k) or cambio
            else:
                cambio = crecer_planta(k) or crecer_peralte(k) or cambio
        if not cambio:
            motivo = "Topes de planta y de peralte alcanzados."
            if solo_desarrollo:
                motivo = (f"El desarrollo de la parrilla inferior no alcanza en {', '.join(solo_desarrollo)} y no se "
                          "resuelve creciendo (columna contra el borde, E.060 §15.6.2): declare gancho, limite el "
                          "diámetro o revise la sección de la columna.")
            return FootingGroupSearchResult(r, i, historia, SEARCH_NOTE, motivo)
    return FootingGroupSearchResult(None, search.max_iterations, historia, SEARCH_NOTE,
                                    f"Tope de {search.max_iterations} iteraciones alcanzado.")
