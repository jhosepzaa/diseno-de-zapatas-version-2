"""Búsqueda del doble lindero por par de líneas (Fase 13, paso 5, L2 A: un ancho por línea).

El modelo y sus decisiones están en `engine/foundation/double_edge.py`. Aquí solo se barre: cada
sistema se verifica igual, y el orden es el común de las tipologías (`ordering.py`).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from engine.codes.base import IConcreteCode
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.site_limits import SiteLimits
from engine.domain.soil import SoilProfile
from engine.foundation.double_edge import (
    FAR_SEARCH_NOTE,
    BeamTie,
    DoubleEdgeResult,
    FarFootingSearch,
    LineDiscarded,
    LineSide,
    solve_double_edge,
)
from engine.foundation.strip_footing import StripDeclaration, strip_search_ranges
from engine.optimization.combined_generator import ColumnSpec, auto_transverse_shift, build_layout
from engine.optimization.combined_metrics import compute_combined_metrics
from engine.optimization.metrics import STEEL_DENSITY_KGM3, compute_metrics
from engine.optimization.ordering import ORDER_CRITERION_NOTE, order_alternatives
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.soil.contact_pressure import ContactPressureModel


class StripLine(BaseModel):
    """Una línea sin geometría de zapata: sus elementos y su lindero."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    strip: StripDeclaration
    specs: list[ColumnSpec]
    edge: str
    edge_clearance_m: float = Field(default=0.0, ge=0.0, description="Del elemento más cercano al lindero")


class FarLineSpec(BaseModel):
    """Una combinada interior en el extremo de las vigas (V3 A, 2026-11-10), sin geometría.

    El largo y la posición los fija el centrado de la resultante de la combinación permanente, con el
    extremo inicial contra su lindero: la misma ayuda de predimensionamiento de la combinada
    (`length_to_center_resultant`). El ancho y el peralte se buscan (V3-b A)."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    label: str = Field(..., min_length=1)
    specs: list[ColumnSpec] = Field(..., min_length=2)
    longitudinal_direction: str = Field(..., description="Dirección de la combinada: la de las corridas")
    start_clearance_m: float = Field(default=0.0, ge=0.0, description="Cara de la primera columna al lindero")
    width_min_m: float = Field(default=0.4, gt=0)
    width_max_m: float = Field(default=1.6, gt=0)
    width_step_m: float = Field(default=0.1, gt=0)
    h_min_m: float = Field(default=0.5, gt=0)
    h_max_m: float = Field(default=0.9, gt=0)
    h_step_m: float = Field(default=0.1, gt=0)
    hook_type_longitudinal: str = "ninguno"
    hook_type_transverse: str = "ninguno"


FAR_LINE_NOTE = (
    "Combinadas interiores (V3 A): posición y largo de partida por el centrado de la resultante de la "
    "combinación permanente contra su lindero, que es ayuda de predimensionamiento; el largo crece por el "
    "extremo lejano, nunca hacia el lindero, solo lo que falte para desarrollar la barra inferior longitudinal "
    "(decisión del proyectista, 2026-11-10). Ancho y peralte, la de menor volumen de partida cuyas vigas no "
    "despegan y que no falla. Es heurística de búsqueda: cada una se verifica igual."
)


def _rango(lo: float, hi: float, paso: float) -> list[float]:
    salida, x = [], lo
    while x <= hi + 1e-9:
        salida.append(round(x, 9))
        x += paso
    return salida


def far_line_options(spec: FarLineSpec, eje_viga: str) -> list[LineSide]:
    """Las geometrías de la combinada interior, de menor a mayor volumen."""
    from engine.analysis.beam_diagram import length_to_center_resultant
    from engine.optimization.combined_generator import _combinacion_permanente, auto_first_column_edge_distance

    d = spec.longitudinal_direction
    lado = lambda sp: sp.column.by_m if d == "Y" else sp.column.bx_m
    primero = min(spec.specs, key=lambda sp: sp.distance_from_first_m)
    inicio = spec.start_clearance_m + lado(primero) / 2.0
    i = _combinacion_permanente(spec.specs)
    centrado = length_to_center_resultant(
        [sp.distance_from_first_m for sp in spec.specs],
        [sp.loads.service[i].P_kN for sp in spec.specs],
        [(sp.loads.service[i].My_kNm if d == "Y" else sp.loads.service[i].Mx_kNm) for sp in spec.specs],
        start_offset_m=inicio,
    )
    ultimo = max(spec.specs, key=lambda sp: sp.distance_from_first_m)
    largo = max(centrado.length_m, inicio + ultimo.distance_from_first_m + lado(ultimo) / 2.0)
    limites = SiteLimits(start_clearance_m=spec.start_clearance_m)
    borde = auto_first_column_edge_distance(spec.specs, largo, d, limites)
    if borde is None:
        raise ValueError(f"La combinada {spec.label} no cabe contra su lindero.")
    opciones = []
    for ancho in _rango(spec.width_min_m, spec.width_max_m, spec.width_step_m):
        for h in _rango(spec.h_min_m, spec.h_max_m, spec.h_step_m):
            try:
                layout = build_layout(spec.specs, largo, ancho, borde, d)
            except ValueError:
                continue  # una columna no cabe con ese ancho
            opciones.append(LineSide(
                label=spec.label, layout=layout, h_m=h, edge=eje_viga,
                bottom_hooks=(spec.hook_type_longitudinal, spec.hook_type_transverse),
            ))
    return sorted(opciones, key=lambda o: (o.layout.B_m * o.layout.L_m * o.h_m, o.h_m))


class DoubleEdgeSearch(BaseModel):
    width_step_m: float = Field(default=0.10, gt=0)
    h_min_m: float = Field(default=0.50, gt=0)
    h_max_m: float = Field(default=1.00, gt=0)
    h_step_m: float = Field(default=0.10, gt=0)
    max_systems: int = Field(default=1500, gt=0)
    self_weight_dead_load_factor: float | None = None
    far_footing: FarFootingSearch = Field(default_factory=FarFootingSearch)


class DoubleEdgeAlternative(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    id: str
    width_a_m: float
    width_b_m: float
    h_a_m: float
    h_b_m: float
    result: DoubleEdgeResult
    concrete_volume_m3: float
    steel_mass_kg: float


class DoubleEdgeSet(BaseModel):
    """`accepted` sobrevive al barrido: el estado de cada una es el que manda."""

    alternatives: list[DoubleEdgeAlternative] = Field(default_factory=list)
    evaluated_count: int = 0
    discarded_count: int = 0
    unresolved_count: int = 0
    truncated: bool = False
    search_note: str = ""
    discard_summary: dict[str, int] = Field(default_factory=dict)


# E.060 §7.7.1 a): la zapata se vacía contra el suelo. Es lo que usa la conectada para comparar.
COVER_CONTACT_SOIL_M = 0.075


def _ventana(line: StripLine, df_m: float, paso: float) -> tuple[float, float, list[float]]:
    """(longitud, distancia del primer elemento al extremo, anchos) de una línea."""
    direccion = "Y" if line.edge[0] == "X" else "X"
    elementos = [
        (sp.distance_from_first_m, sp.column.by_m if direccion == "Y" else sp.column.bx_m)
        for sp in line.specs
    ]
    r = strip_search_ranges(elementos, df_m, paso)
    anchos, w = [], r["width_min_m"]
    while w <= r["width_max_m"] + 1e-9:
        anchos.append(round(w, 9))
        w += r["width_step_m"]
    return r["length_min_m"], r["first_edge_m"], anchos


def _lado(line: StripLine, largo: float, borde: float, ancho: float, h: float) -> LineSide:
    direccion = "Y" if line.edge[0] == "X" else "X"
    limites = (
        SiteLimits(side_neg_clearance_m=line.edge_clearance_m) if line.edge.endswith("MIN")
        else SiteLimits(side_pos_clearance_m=line.edge_clearance_m)
    )
    corrimiento = auto_transverse_shift(line.specs, ancho, direccion, limites)
    if corrimiento is None:
        raise ValueError(f"GEOMETRIA_IMPOSIBLE: la línea {line.label} no cabe en {ancho:.3f} m.")
    return LineSide(
        label=line.label, strip=line.strip, edge=line.edge, h_m=h,
        layout=build_layout(line.specs, largo, ancho, borde, direccion, transverse_shift_m=corrimiento),
    )


def _volumen_y_acero(result: DoubleEdgeResult, a: LineSide, b: LineSide, ties: list[BeamTie], df_m: float) -> tuple[float, float]:
    m_a = compute_combined_metrics(result.line_a, df_m)
    m_b = compute_combined_metrics(result.line_b, df_m)
    vol = m_a.concrete_volume_m3 + m_b.concrete_volume_m3
    acero = m_a.steel_mass_kg + m_b.steel_mass_kg
    ejes = {t.label: t.axis_distance_m for t in ties}
    # Un eje que pasa por una combinada (V3-f) tiene dos vanos, «eje/línea»: el acero va de eje a eje de sus
    # columnas, como en las demás vigas (c_i − c_e).
    from engine.foundation.double_edge import _offset_t

    for t in ties:
        if t.via_line is None:
            continue
        lay = result.far_line_sides[t.via_line].layout
        por = {c.label: c for c in lay.columns}
        entre = abs(_offset_t(lay, por[t.via_columns[1]]) - _offset_t(lay, por[t.via_columns[0]]))
        ejes[f"{t.label}/{a.label}"] = t.via_distance_m
        ejes[f"{t.label}/{b.label}"] = t.axis_distance_m - t.via_distance_m - entre
    for etiqueta, viga, luz in zip(result.beam_labels, result.beams, result.beam_clear_spans_m):
        # b y h de la viga resuelta: con búsqueda de peralte (V2) no son los de la petición.
        vol += viga.b_m * viga.h_m * luz
        acero += (viga.As_negative_m2 + viga.As_positive_m2) * ejes[etiqueta] * STEEL_DENSITY_KGM3
    for res in result.far_lines.values():
        m = compute_combined_metrics(res, df_m)
        vol += m.concrete_volume_m3
        acero += m.steel_mass_kg
    for z in result.far_footings.values():
        m = compute_metrics(z, df_m, COVER_CONTACT_SOIL_M)
        vol += m.concrete_volume_m3
        acero += m.steel_mass_kg
    return vol, acero


def generate_double_edge(
    line_a: StripLine, line_b: StripLine, ties: list[BeamTie], params: DoubleEdgeSearch,
    *, soil: SoilProfile, concrete: MaterialConcrete, steel: MaterialSteel, code: IConcreteCode,
    contact_model: ContactPressureModel, top_cover: TopCoverDeclaration,
    far_lines: list[FarLineSpec] | None = None,
) -> DoubleEdgeSet:
    """Barre un ancho por línea y un peralte por línea, con las vigas declaradas.

    Para cada par de anchos se toma la primera pareja de peraltes aceptada, en orden de suma: es
    el mismo criterio que las otras tipologías. La búsqueda es limitada (`max_systems`) y lo dice
    si se trunca. Ordenar no aprueba."""
    largo_a, borde_a, anchos_a = _ventana(line_a, soil.Df_m, params.width_step_m)
    largo_b, borde_b, anchos_b = _ventana(line_b, soil.Df_m, params.width_step_m)
    alturas, h = [], params.h_min_m
    while h <= params.h_max_m + 1e-9:
        alturas.append(round(h, 9))
        h += params.h_step_m
    parejas = sorted(((x, y) for x in alturas for y in alturas), key=lambda p: (p[0] + p[1], p[0], p[1]))

    salida = DoubleEdgeSet()
    aceptadas: list[DoubleEdgeAlternative] = []
    guardadas: dict = {}
    eje_viga = line_a.edge[0]
    opciones_lejanas = {f.label: far_line_options(f, eje_viga) for f in (far_lines or [])}
    total = len(anchos_a) * len(anchos_b) * len(parejas)
    for ba in anchos_a:
        for bb in anchos_b:
            for ha, hb in parejas:
                if salida.evaluated_count >= params.max_systems:
                    salida.truncated = True
                    break
                salida.evaluated_count += 1
                try:
                    a = _lado(line_a, largo_a, borde_a, ba, ha)
                    b = _lado(line_b, largo_b, borde_b, bb, hb)
                    r = solve_double_edge(
                        a, b, ties, soil=soil, concrete=concrete, steel=steel, code=code,
                        contact_model=contact_model, top_cover=top_cover,
                        self_weight_dead_load_factor=params.self_weight_dead_load_factor,
                        far_search=params.far_footing, far_cache=guardadas, stop_on_line_fail=True,
                        far_lines=opciones_lejanas,
                    )
                except LineDiscarded as exc:
                    salida.discarded_count += 1
                    for m in exc.reasons:
                        clave = m.split(":")[0][:80]
                        salida.discard_summary[clave] = salida.discard_summary.get(clave, 0) + 1
                    continue
                except ValueError as exc:
                    salida.unresolved_count += 1
                    clave = str(exc).split(":")[0].split(" en ")[0][:80]
                    salida.discard_summary[clave] = salida.discard_summary.get(clave, 0) + 1
                    continue
                if r.overall_status.discards:
                    salida.discarded_count += 1
                    for m in r.discard_reasons:
                        clave = m.split(":")[0][:80]
                        salida.discard_summary[clave] = salida.discard_summary.get(clave, 0) + 1
                    continue
                vol, acero = _volumen_y_acero(r, a, b, ties, soil.Df_m)
                aceptadas.append(DoubleEdgeAlternative(
                    id=f"DL-{len(aceptadas) + 1:03d}", width_a_m=ba, width_b_m=bb, h_a_m=ha, h_b_m=hb,
                    result=r, concrete_volume_m3=vol, steel_mass_kg=acero,
                ))
                break  # primera pareja de peraltes aceptada para este par de anchos
    salida.alternatives = order_alternatives(aceptadas, lambda x: x, lambda x: x.id)
    notas = [
        f"Búsqueda por par de líneas: {len(anchos_a)} anchos en {line_a.label}, {len(anchos_b)} en "
        f"{line_b.label} y {len(parejas)} parejas de peraltes; {salida.evaluated_count} de {total} "
        f"sistemas evaluados.",
        ORDER_CRITERION_NOTE,
    ]
    if any(t.far_footing is not None and t.far_footing.B_m is None for t in ties):
        notas.append(FAR_SEARCH_NOTE)
    if far_lines:
        notas.append(FAR_LINE_NOTE)
    if salida.truncated:
        notas.insert(0, f"Búsqueda truncada en {params.max_systems} sistemas: el resultado NO es exhaustivo.")
    salida.search_note = " ".join(notas)
    return salida
