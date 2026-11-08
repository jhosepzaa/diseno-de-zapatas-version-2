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

from pydantic import BaseModel, ConfigDict, Field

from engine.analysis.connected_statics import correct_loads
from engine.analysis.connecting_beam_statics import ConnectingBeamStatics, solve_connecting_beam
from engine.beam.connecting_beam import ConnectingBeamResult, SeismicContext, design_connecting_beam
from engine.codes.base import IConcreteCode
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
from engine.domain.connected_layout import (
    AnalysisModel,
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
from engine.beam.beam_trace import build_beam_trace
from engine.foundation.combined_solver import CombinedFootingResult, solve_combined_footing
from engine.foundation.connected_solver import _system_trace
from engine.foundation.strip_footing import StripDeclaration
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.results.calculation_trace import CalculationTrace, CalculationTraceEntry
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
TORSION_NOTE = (
    "L3 A (decisión del proyectista): Tu en el eje de la viga, sumando los momentos de las cargas del "
    "lado y descontando la parte del momento de la reacción proporcional a la longitud de ese lado. "
    "Supone esa reacción uniforme a lo largo del tramo y no aprovecha la sección crítica a d de la "
    "cara. Las cargas sobre el eje de la viga no entran: van directamente a ella."
)


class LineSide(BaseModel):
    """Una corrida en su lindero, en la geometría del candidato."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    strip: StripDeclaration
    layout: CombinedFootingLayout
    h_m: float = Field(..., gt=0)
    edge: str = Field(..., description="Borde de la corrida junto al lindero: X_MIN | X_MAX | Y_MIN | Y_MAX")


class BeamTie(BaseModel):
    """Una viga entre las dos corridas. Corre transversal a ellas, por el eje de dos columnas."""

    label: str = Field(..., min_length=1)
    column_a: str
    column_b: str
    axis_distance_m: float = Field(..., gt=0)
    beam: ConnectingBeamSpec


@dataclass(frozen=True)
class Tramo:
    """Lo que le toca a una viga en una corrida. Longitudes en m."""

    column: ColumnOnFooting
    start_m: float
    end_m: float
    members: tuple[ColumnOnFooting, ...]

    @property
    def length_m(self) -> float:
        return self.end_m - self.start_m


def tributary_tramos(layout: CombinedFootingLayout, column_labels: list[str]) -> list[Tramo]:
    """Parte la corrida entre sus vigas por los puntos medios, y sus extremos van a la viga más cercana.

    Los elementos se asignan por su posición: una carga justo en el punto medio va al primer tramo."""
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
        miembros = tuple(
            c for c in layout.columns
            if (i == 0 or layout.longitudinal_position_m(c) > ini + 1e-9)
            and (ultimo or layout.longitudinal_position_m(c) <= fin + 1e-9)
        )
        tramos.append(Tramo(column=col, start_m=ini, end_m=fin, members=miembros))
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


def tramo_loads(layout: CombinedFootingLayout, tramo: Tramo, eje_viga: str) -> LoadCaseSet:
    """La carga del tramo, reducida al eje de su columna en la dirección de la viga.

    `M = Σ (M_j + P_j·(t_j − t_col))`: el mismo momento que producen los elementos sobre el centro de
    la corrida, una vez que la conectada le suma `P·offset` de la columna (E.050 28.1)."""
    t_col = _offset_t(layout, tramo.column)

    def una(nombre: str, tipo: LoadCombinationType) -> LoadCombination:
        base = _combo(tramo.column, nombre)
        P = M = 0.0
        comps: list[ComponentAction] = []
        hay_comp = False
        for c in tramo.members:
            k = _combo(c, nombre)
            brazo = _offset_t(layout, c) - t_col
            P += k.P_kN
            M += _momento_t(k, eje_viga) + k.P_kN * brazo
            if k.composition is not None:
                hay_comp = True
                comps += [
                    _accion(g, eje_viga, g.P_kN, _momento_t(g, eje_viga) + g.P_kN * brazo)
                    for g in k.composition.components
                ]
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
    tramo_a: Tramo
    tramo_b: Tramo
    footprints: object
    corrected: object
    beam_statics: list[ConnectingBeamStatics]
    design: ConnectingBeamResult


def solve_beam_tie(
    tie: BeamTie, a: LineSide, b: LineSide, tramo_a: Tramo, tramo_b: Tramo,
    *, soil: SoilProfile, concrete: MaterialConcrete, steel: MaterialSteel,
    seismic: SeismicContext | None = None,
    longitudinal_db_mm: float = 25.4, stirrup_diameter_mm: float = 9.525, n_legs: int = 2,
) -> BeamStatics:
    """El sistema plano de una viga y su diseño, con los motores existentes."""
    eje_viga = a.edge[0]
    layout = ConnectedFootingLayout(
        analysis_model=AnalysisModel.CUERPO_RIGIDO,
        exterior=ConnectedElement(
            label=f"{a.label}/{tie.column_a}", column=tramo_a.column.placement.column,
            loads=tramo_loads(a.layout, tramo_a, eje_viga),
            anchor=EdgeAnchor(edge=a.edge, face_clearance_m=max(_holgura(a.layout, tramo_a.column, a.edge), 0.0)),
        ),
        interior=ConnectedElement(
            label=f"{b.label}/{tie.column_b}", column=tramo_b.column.placement.column,
            loads=tramo_loads(b.layout, tramo_b, eje_viga),
            anchor=EdgeAnchor(edge=b.edge, face_clearance_m=max(_holgura(b.layout, tramo_b.column, b.edge), 0.0)),
        ),
        beam=tie.beam,
        couple_transfer_mode=CoupleTransferMode.EQUILIBRIO_EN_CIMENTACION,
        axis_distance_m=tie.axis_distance_m,
        longitudinal_axis=eje_viga,
    )
    ancho_a = a.layout.transverse_width_m
    ancho_b = b.layout.transverse_width_m
    if eje_viga == "X":
        huellas = layout.footprints(ancho_a, tramo_a.length_m, a.h_m, ancho_b, tramo_b.length_m, b.h_m)
    else:
        huellas = layout.footprints(tramo_a.length_m, ancho_a, a.h_m, tramo_b.length_m, ancho_b, b.h_m)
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
    return BeamStatics(tie, layout, tramo_a, tramo_b, huellas, corregidas, estatica, diseno)


def _nodo_de_viga(
    side: LineSide, tie: BeamTie, tramo: Tramo, corregidas: LoadCaseSet, eje_viga: str
) -> ColumnOnFooting:
    """Lo que la viga le entrega a la corrida: la carga corregida menos la carga propia del tramo."""
    propias = tramo_loads(side.layout, tramo, eje_viga)

    def resta(c: LoadCombination, p: LoadCombination) -> LoadCombination:
        comp = None
        if c.composition is not None:
            negados = [_accion(g, eje_viga, g.P_kN, _momento_t(g, eje_viga), -1.0) for g in p.composition.components]
            comp = LoadComposition(
                components=[_accion(g, eje_viga, g.P_kN, _momento_t(g, eje_viga)) for g in c.composition.components]
                + negados,
                redistributed=True, dead_load_factor=c.composition.dead_load_factor,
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


def strip_torsion_entry(
    side: LineSide, ties: list[BeamStatics], which: str, concrete: MaterialConcrete, phi_shear: float,
) -> CalculationTraceEntry:
    """Tu de la corrida frente a φ·Tth, L3 A. Solo las factorizadas."""
    layout = side.layout
    eje_viga = side.edge[0]
    peor = (0.0, None, None)
    for bs in ties:
        tramo = bs.tramo_a if which == "a" else bs.tramo_b
        grupo = bs.corrected.exterior if which == "a" else bs.corrected.interior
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
                    _momento_t(_combo(c, k.name), eje_viga) + _combo(c, k.name).P_kN * _offset_t(layout, c)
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
        hypotheses=[EJE_POR_EJE_NOTE],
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
    trace: CalculationTrace
    overall_status: CheckStatus
    discard_reasons: list[str] = Field(default_factory=list)


def solve_double_edge(
    a: LineSide, b: LineSide, ties: list[BeamTie],
    *, soil: SoilProfile, concrete: MaterialConcrete, steel: MaterialSteel, code: IConcreteCode,
    contact_model: ContactPressureModel, top_cover: TopCoverDeclaration,
    self_weight_dead_load_factor: float | None = None,
) -> DoubleEdgeResult:
    """Resuelve un candidato. Lanza ValueError si la geometría no permite plantear el sistema."""
    if a.edge[0] != b.edge[0] or a.edge == b.edge:
        raise ValueError("Las dos corridas deben estar en linderos opuestos, sobre el eje de las vigas.")
    eje_viga = a.edge[0]
    if not ties:
        raise ValueError("Doble lindero sin vigas: no hay nada que restituya el momento de las corridas.")
    tramos_a = {t.column.label: t for t in tributary_tramos(a.layout, [v.column_a for v in ties])}
    tramos_b = {t.column.label: t for t in tributary_tramos(b.layout, [v.column_b for v in ties])}

    resueltas = [
        solve_beam_tie(v, a, b, tramos_a[v.column_a], tramos_b[v.column_b], soil=soil, concrete=concrete, steel=steel)
        for v in ties
    ]
    nodos_a = [_nodo_de_viga(a, r.tie, r.tramo_a, r.corrected.exterior, eje_viga) for r in resueltas]
    nodos_b = [_nodo_de_viga(b, r.tie, r.tramo_b, r.corrected.interior, eje_viga) for r in resueltas]

    def corrida(side: LineSide, nodos: list[ColumnOnFooting]) -> CombinedFootingResult:
        return solve_combined_footing(
            side.layout.model_copy(update={"columns": list(side.layout.columns) + nodos}),
            side.h_m, soil=soil, concrete=concrete, steel=steel, code=code,
            contact_model=contact_model, top_cover=top_cover,
            self_weight_dead_load_factor=self_weight_dead_load_factor, strip=side.strip,
        )

    r_a, r_b = corrida(a, nodos_a), corrida(b, nodos_b)

    traza = CalculationTrace()
    phi = code.phi_factors().cortante
    traza.add(tributary_trace_entry(a, [r.tramo_a for r in resueltas]))
    traza.add(tributary_trace_entry(b, [r.tramo_b for r in resueltas]))
    traza.add(strip_torsion_entry(a, resueltas, "a", concrete, phi))
    traza.add(strip_torsion_entry(b, resueltas, "b", concrete, phi))
    motivos = [f"[{a.label}] {m}" for m in r_a.discard_reasons] + [f"[{b.label}] {m}" for m in r_b.discard_reasons]
    for r in resueltas:
        # La traza de sistema de cada eje es la de la conectada: rigidez declarada (TBD-C1), peso de
        # la viga y la recta de presión. En un sistema de varios componentes la clave es (scope, id).
        sistema, m_sistema = _system_trace(r.layout, r.corrected, r.beam_statics, soil)
        for e in sistema.entries:
            traza.add(e.model_copy(update={"scope": f"eje_{r.tie.label}"}))
        for e in build_beam_trace(r.design).entries:
            traza.add(e.model_copy(update={"scope": f"viga_{r.tie.label}"}))
        motivos += [f"[eje {r.tie.label}] {m}" for m in m_sistema]
        if r.design.status is CheckStatus.FAIL:
            motivos += [f"[viga {r.tie.label}] {m}" for m in r.design.messages if m]
    estado = CheckStatus.worst(
        [e.status for e in traza.entries] + [r_a.overall_status, r_b.overall_status]
        + [r.design.status for r in resueltas]
    )
    return DoubleEdgeResult(
        line_a=r_a, line_b=r_b, beams=[r.design for r in resueltas],
        beam_labels=[r.tie.label for r in resueltas],
        beam_clear_spans_m=[r.footprints.interior.start_m - r.footprints.exterior.end_m for r in resueltas],
        trace=traza, overall_status=estado, discard_reasons=motivos,
    )
