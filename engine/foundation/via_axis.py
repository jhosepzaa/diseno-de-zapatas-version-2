"""Eje de tres huellas: corrida A → viga → combinada → viga → corrida E (V3-e, V3-f y V3-g, 2026-11-10).

Decisiones del proyectista (`docs/fase13_v3_combinada_lejana.md` §9):
- V3-e A: 79, 84, 89 y 94 forman UNA combinada que recibe las cuatro vigas de los ejes 1 y 2.
- V3-f A: cada eje es un cuerpo rígido con una recta de presión sobre sus tres huellas (`rigid_axis`).
- V3-g A: la combinada se diseña en X, en cada fila, con el diagrama de ese cuerpo rígido.

Lo que entrega a cada línea sigue la regla de las vigas de dos huellas: la carga corregida del tramo menos
la que el tramo ya recibía (L6 A), como una carga sin sección en el eje de su columna de referencia.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from engine.analysis.connected_statics import (
    ENGINE_FOOTING_WEIGHT_CASE,
    ORIGIN_ENGINE,
    RIGID_BODY_PREMISE,
    STIFFNESS_DECLARED_NOTE,
    STIFFNESS_NOT_DECLARED_NOTE,
)
from engine.analysis.connecting_beam_statics import _SAMPLES, design_extreme
from engine.analysis.rigid_axis import AxisFootprint, AxisLoad, RigidAxisSolution, solve_rigid_axis
from engine.beam.connecting_beam import ConnectingBeamResult, SeismicContext, design_connecting_beam
from engine.domain.connected_layout import BeamSelfWeightMode, StiffnessDeclaration
from engine.domain.loads import ComponentAction, LoadCaseSet, LoadCombination, LoadCombinationType, LoadComposition
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import SoilProfile
from engine.foundation.self_weight import compute_self_weight
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

VIA_AXIS_NOTE = (
    "V3-f A (decisión del proyectista, 2026-11-10): el eje es UN cuerpo rígido con una recta de presión a lo "
    "largo de la viga sobre sus tres huellas —tramo de la corrida de cada lado y tramo de la combinada, con sus "
    "columnas en su posición real—. Es L1 A extendido a tres huellas; sigue siendo isostático. Es hipótesis de "
    "modelación, no exigencia de la norma: E.060 §15.2.6 pide evaluar la rigidez y la responde el proyectista."
)
VIA_ROW_NOTE = (
    "V3-g A (decisión del proyectista, 2026-11-10): en la dirección de las vigas, la fila de la combinada se "
    "diseña con el diagrama del cuerpo rígido de su eje, con el ancho de su tramo. Secciones críticas de "
    "flexión en las caras de las columnas (§15.4.2) y entre ellas; de cortante, a d de las caras (§15.5.2). "
    "Sustituye las franjas en voladizo de esas columnas, que ignoraban la otra columna de la fila."
)


@dataclass(frozen=True)
class AxisRow:
    """Una fila de la combinada que se diseña en la dirección de las vigas con el diagrama de su eje (V3-g).

    `tramo` va en la coordenada longitudinal de la combinada (0 a L); `s_center_m` es la s del eje en el
    centro de la combinada; `demand(d)` devuelve la demanda (ver `row_demand`)."""

    label: str
    columns: tuple[str, ...]
    tramo: tuple[float, float]
    s_center_m: float
    demand: object


@dataclass(frozen=True)
class SpanDesign:
    label: str
    start_m: float
    end_m: float
    clear_span_m: float
    Mu_negative_kNm: float
    Mu_positive_kNm: float
    Vu_kN: float
    design: ConnectingBeamResult


@dataclass(frozen=True)
class ViaStatics:
    """Un eje de tres huellas resuelto. Las claves de los diccionarios son las etiquetas de las líneas."""

    tie: object
    lines: tuple[str, str, str]
    tramos: dict
    inputs: dict
    corrected: dict
    footprints: dict
    refs: dict
    solutions: dict
    spans: tuple[SpanDesign, ...]
    via_columns_s: tuple[float, float] = (0.0, 0.0)
    depth_entry: CalculationTraceEntry | None = None
    extra: dict = field(default_factory=dict)

    @property
    def ends(self) -> tuple[str, str]:
        return self.lines[0], self.lines[2]

    @property
    def factored_solutions(self) -> list[tuple[str, RigidAxisSolution]]:
        return [(k, s) for k, s in self.solutions.items() if self.extra["tipos"][k] == "FACTORIZADA"]


def _peso(side, tramo, soil: SoilProfile, concrete: MaterialConcrete) -> float:
    return compute_self_weight(
        B_m=side.layout.transverse_width_m, L_m=tramo.length_m, h_m=side.h_m, Df_m=soil.Df_m,
        concrete_unit_weight_kNm3=concrete.unit_weight_kNm3, soil_unit_weight_kNm3=soil.gamma_kNm3,
    ).W_total_kN


def _factor_peso(combos: list[LoadCombination]) -> float:
    """D10C-1: el peso de las huellas, ×f_CM en las factorizadas por casos; 1,0 en servicio y en modo directo."""
    composiciones = [c.composition for c in combos]
    if all(c is None for c in composiciones):
        return 1.0
    if any(c is None for c in composiciones):
        raise ValueError(f'La combinación "{combos[0].name}" no usa el mismo modo de cargas en las tres huellas.')
    factores = {c.dead_load_factor for c in composiciones}
    if len(factores) != 1:
        raise ValueError(f'La combinación "{combos[0].name}" aplica factores de CM distintos en las huellas del eje.')
    if combos[0].type is not LoadCombinationType.FACTORIZADA:
        return 1.0
    f = next(iter(factores))
    return f if f is not None else 0.0


def _M(c, eje: str) -> float:
    return c.Mx_kNm if eje == "X" else c.My_kNm


def _con(combo: LoadCombination, eje: str, P: float, M: float, comp: LoadComposition | None) -> LoadCombination:
    campos = {"P_kN": P, "Mx_kNm": 0.0, "My_kNm": 0.0, "Hx_kN": 0.0, "Hy_kN": 0.0, "composition": comp}
    campos["Mx_kNm" if eje == "X" else "My_kNm"] = M
    return combo.model_copy(update=campos)


def _miembros_en_s(side, tramo, s_ref: float) -> tuple[float, list[tuple]]:
    """(s del eje de la línea, [(miembro, parte, s)]): la geometría del tramo, una vez por eje."""
    from engine.foundation.double_edge import _offset_t

    t_col = _offset_t(side.layout, tramo.column)
    return s_ref - t_col, [
        (m, tramo.share_of(m), s_ref + _offset_t(side.layout, m) - t_col) for m in tramo.members
    ]


def _cargas_en_su_sitio(side, tramo, combo_tramo, nombre: str, s_ref: float, eje: str,
                        geometria: tuple | None = None) -> list[AxisLoad]:
    """La carga del tramo con cada elemento en su posición real a lo largo del eje.

    La recta no cambia —es estáticamente equivalente a la carga reducida a la columna—, pero el diagrama
    DENTRO de la huella sí: reducir la combinada a su primera columna pondría la carga de la segunda como un
    par en la primera. La diferencia de L6 A (reacción del tramo menos la suma de sus cargas) actúa en el eje
    de la línea, como en `tramo_loads`."""
    from engine.foundation.double_edge import _combo, _momento_t

    s_linea, miembros = geometria if geometria is not None else _miembros_en_s(side, tramo, s_ref)
    cargas = []
    for m, parte, s_m in miembros:
        k = _combo(m, nombre)
        cargas.append(AxisLoad(side.label, s_m, parte * k.P_kN, parte * _momento_t(k, eje)))
    diferencia = combo_tramo.P_kN - sum(c.P_kN for c in cargas)
    cargas.append(AxisLoad(side.label, s_linea, diferencia, 0.0))
    # Cierre: el mismo P y el mismo momento respecto de s_ref que la carga reducida.
    M_ref = sum(c.M_kNm + c.P_kN * (c.s_m - s_ref) for c in cargas)
    escala = max(abs(combo_tramo.P_kN), 1.0) * max(side.layout.transverse_width_m, 1.0)
    if abs(M_ref - _M(combo_tramo, eje)) > 1e-9 * escala:
        raise ValueError(f"{side.label}, «{nombre}»: la carga repartida no reproduce la del tramo.")
    return cargas


def solve_via_tie(
    tie, a, b, via, tramo_a, tramo_b, tramo_v, *, soil: SoilProfile, concrete: MaterialConcrete,
    steel: MaterialSteel, seismic: SeismicContext | None = None,
    longitudinal_db_mm: float = 25.4, stirrup_diameter_mm: float = 9.525, n_legs: int = 2,
    tramo_cache: dict | None = None,
) -> ViaStatics:
    """El eje de tres huellas: la recta de cada combinación, las cargas corregidas y el diseño de los dos vanos.

    `tramo_cache`: lo que cada corrida entrega a su tramo no depende de la combinada; al probar varias
    geometrías de la combinada se guarda en vez de repetirlo."""
    from engine.foundation.double_edge import _offset_t, tramo_loads

    if tie.beam.self_weight_mode is BeamSelfWeightMode.EXPLICITO:
        raise ValueError(
            f"Viga {tie.label}: el peso propio EXPLÍCITO de la viga no está implementado en un eje de tres huellas. "
            "Declárelo en las cargas de columna o despréciselo."
        )
    eje = a.edge[0]
    # s es la coordenada de la planta a lo largo de la viga, con origen en la columna de la corrida a.
    sigma = 1.0 if a.edge.endswith("MIN") else -1.0
    col_a, col_b = tramo_a.column, tramo_b.column
    col_v1 = tramo_v.column
    por_etiqueta = {c.label: c for c in via.layout.columns}
    col_v2 = por_etiqueta[tie.via_columns[1]]
    s_a = 0.0
    s_b = sigma * tie.axis_distance_m
    s_v1 = sigma * tie.via_distance_m
    s_v2 = s_v1 + (_offset_t(via.layout, col_v2) - _offset_t(via.layout, col_v1))

    def huella(side, tramo, s_col, col) -> AxisFootprint:
        centro = s_col - _offset_t(side.layout, col)
        w = side.layout.transverse_width_m
        return AxisFootprint(side.label, centro - w / 2.0, centro + w / 2.0, tramo.length_m)

    huellas = {
        a.label: huella(a, tramo_a, s_a, col_a),
        via.label: huella(via, tramo_v, s_v1, col_v1),
        b.label: huella(b, tramo_b, s_b, col_b),
    }
    refs = {a.label: s_a, via.label: s_v1, b.label: s_b}
    lados = {a.label: (a, tramo_a), via.label: (via, tramo_v), b.label: (b, tramo_b)}
    def del_tramo(side, tramo):
        clave = ("tramo", side.label, side.layout.B_m, side.layout.L_m, side.h_m, tramo.column.label,
                 tramo.start_m, tramo.end_m)
        if tramo_cache is not None and clave in tramo_cache:
            return tramo_cache[clave]
        W = _peso(side, tramo, soil, concrete)
        par = (W, tramo_loads(side.layout, tramo, eje, W))
        if tramo_cache is not None:
            tramo_cache[clave] = par
        return par

    por_lado = {k: del_tramo(side, tramo) for k, (side, tramo) in lados.items()}
    pesos = {k: v[0] for k, v in por_lado.items()}
    entradas = {k: v[1] for k, v in por_lado.items()}

    # Primera pasada: la recta de cada combinación. Si alguna despega, el eje se rechaza sin más cálculo.
    soluciones: dict[str, RigidAxisSolution] = {}
    tipos: dict[str, str] = {}
    datos: list[tuple] = []
    despegues: list[str] = []
    lista_huellas = list(huellas.values())
    geometrias = {k: _miembros_en_s(side, tramo, refs[k]) for k, (side, tramo) in lados.items()}
    for grupo in ("service", "factored"):
        for base in getattr(entradas[a.label], grupo):
            combos = {k: next(c for c in getattr(entradas[k], grupo) if c.name == base.name) for k in lados}
            f_w = _factor_peso(list(combos.values()))
            w = {k: f_w * pesos[k] for k in lados}
            cargas = [
                c for k, (side, tramo) in lados.items()
                for c in _cargas_en_su_sitio(side, tramo, combos[k], base.name, refs[k], eje, geometrias[k])
            ]
            sol = solve_rigid_axis(lista_huellas, cargas, w)
            soluciones[base.name] = sol
            tipos[base.name] = base.type.value
            datos.append((grupo, base, combos, f_w, sol))
            if sol.uplift():
                despegues.append(f"eje {tie.label}, «{base.name}»: σ_min = {sol.sigma_extremes_kPa()[0]:.2f} kPa")
    if despegues:
        raise ValueError("DESPEGUE en " + "; ".join(despegues) + ". La recta de presión de ese eje deja de valer.")

    # Segunda pasada: composición por superposición. La recta es LINEAL en las cargas: basta con la respuesta
    # a una carga unitaria y a un momento unitario en cada apoyo, y con la del peso de las huellas.
    def respuesta(cargas, w) -> dict[str, tuple[float, float]]:
        parcial = solve_rigid_axis(lista_huellas, cargas, w)
        return {k: parcial.corrected(k, refs[k]) for k in lados}

    uni_P = {k: respuesta([AxisLoad(k, refs[k], 1.0, 0.0)], {}) for k in lados}
    uni_M = {k: respuesta([AxisLoad(k, refs[k], 0.0, 1.0)], {}) for k in lados}
    uni_W = respuesta([], pesos) if any(pesos.values()) else None

    corregidas: dict[str, dict[str, list[LoadCombination]]] = {k: {"service": [], "factored": []} for k in lados}
    for grupo, base, combos, f_w, sol in datos:
        comps: dict[str, list[ComponentAction]] | None = None
        if all(c.composition is not None for c in combos.values()):
            comps = {k: [] for k in lados}
            for k_origen in lados:
                for g in combos[k_origen].composition.components:
                    m_g = _M(g, eje)
                    for k in lados:
                        comps[k].append(_componente(
                            g, eje,
                            g.P_kN * uni_P[k_origen][k][0] + m_g * uni_M[k_origen][k][0],
                            g.P_kN * uni_P[k_origen][k][1] + m_g * uni_M[k_origen][k][1],
                        ))
            if uni_W is not None and f_w != 0.0:
                for k in lados:
                    P, M = f_w * uni_W[k][0], f_w * uni_W[k][1]
                    comps[k].append(ComponentAction(
                        case_name=ENGINE_FOOTING_WEIGHT_CASE, kind="CM", level=None, factor=f_w, origin=ORIGIN_ENGINE,
                        P_kN=P, Mx_kNm=M if eje == "X" else 0.0, My_kNm=M if eje == "Y" else 0.0, Hx_kN=0.0, Hy_kN=0.0,
                    ))
        for k in lados:
            P, M = sol.corrected(k, refs[k])
            comp = None
            if comps is not None:
                suma_P = sum(c.P_kN for c in comps[k])
                suma_M = sum(_M(c, eje) for c in comps[k])
                escala = max(abs(sol.P_total_kN), 1.0) * max(abs(s_b), 1.0)
                if abs(suma_P - P) > 1e-7 * escala or abs(suma_M - M) > 1e-7 * escala:
                    raise ValueError(f"Eje {tie.label}, «{base.name}»: las componentes no suman la carga corregida.")
                comp = LoadComposition(
                    components=comps[k], dead_load_factor=combos[k].composition.dead_load_factor,
                    redistributed=True,
                )
            corregidas[k][grupo].append(_con(combos[k], eje, P, M, comp))
    corregidas_set = {k: LoadCaseSet(service=v["service"], factored=v["factored"]) for k, v in corregidas.items()}

    # --- Los dos vanos de la viga ---------------------------------------------------------------------
    def lado(col) -> float:
        return col.placement.column.bx_m if eje == "X" else col.placement.column.by_m

    factorizadas = [s for k, s in soluciones.items() if tipos[k] == "FACTORIZADA"]
    if not factorizadas:
        raise ValueError("No hay ninguna combinación FACTORIZADA: la viga se diseña con cargas amplificadas.")
    vanos = []
    fa, fv, fb = huellas[a.label], huellas[via.label], huellas[b.label]
    # Vano libre entre huellas consecutivas a lo largo de s (crece de a hacia b si sigma > 0).
    v1 = (fa.end_m, fv.start_m) if sigma > 0 else (fv.end_m, fa.start_m)
    v2 = (fv.end_m, fb.start_m) if sigma > 0 else (fb.end_m, fv.start_m)
    tramos_vano = (
        (f"{tie.label}/{a.label}", *v1, abs(s_v1 - s_a) - lado(col_a) / 2 - lado(col_v1) / 2, (a.label, via.label)),
        (f"{tie.label}/{b.label}", *v2, abs(s_b - s_v2) - lado(col_b) / 2 - lado(col_v2) / 2, (via.label, b.label)),
    )
    for etiqueta, s0, s1, luz, extremos in tramos_vano:
        if s1 <= s0:
            raise ValueError(f"Viga {etiqueta}: las huellas se tocan; no queda vano libre.")
        muestras = [s0 + (s1 - s0) * i / _SAMPLES for i in range(_SAMPLES + 1)]
        M_pos = M_neg = V_max = 0.0
        for sol in factorizadas:
            tol = 1e-9 * max(sol.P_total_kN, 1.0) * max(sol.s_end_m - sol.s_start_m, 1.0)
            Ms = [sol.M(s) for s in muestras]
            M_pos = max(M_pos, design_extreme(max(Ms), tol))
            M_neg = max(M_neg, design_extreme(-min(Ms), tol))
            V_max = max(V_max, max(abs(sol.V(s)) for s in muestras))
        diseno = design_connecting_beam(
            b_m=tie.beam.b_m, h_m=tie.beam.h_m, d_m=tie.beam.d_m, clear_span_m=luz,
            Mu_negative_kNm=M_neg, Mu_positive_kNm=M_pos, Vu_kN=V_max,
            fc_MPa=concrete.fc_MPa, fy_MPa=steel.fy_MPa, longitudinal_db_mm=longitudinal_db_mm,
            sum_Pu_kN=max(max(c.P_kN for c in corregidas_set[k].factored) for k in extremos),
            seismic=seismic or SeismicContext(qadm_kPa=soil.qadm_kPa),
            stirrup_diameter_mm=stirrup_diameter_mm, n_legs=n_legs,
        )
        vanos.append(SpanDesign(etiqueta, s0, s1, luz, M_neg, M_pos, V_max, diseno))

    return ViaStatics(
        tie=tie, lines=(a.label, via.label, b.label),
        tramos={a.label: tramo_a, via.label: tramo_v, b.label: tramo_b},
        inputs=entradas, corrected=corregidas_set, footprints=huellas, refs=refs, solutions=soluciones,
        spans=tuple(vanos), via_columns_s=(s_v1, s_v2), extra={"tipos": tipos, "eje": eje},
    )


def _componente(g: ComponentAction, eje: str, P: float, M: float) -> ComponentAction:
    return g.model_copy(update={
        "P_kN": P, "Mx_kNm": M if eje == "X" else 0.0, "My_kNm": M if eje == "Y" else 0.0,
        "Hx_kN": 0.0, "Hy_kN": 0.0, "origin": None,
    })


def via_system_entries(v: ViaStatics) -> list[CalculationTraceEntry]:
    """La premisa del cuerpo rígido (TBD-C1, como la conectada) y la recta de cada eje."""
    declarada = v.tie.beam.stiffness_declaration is StiffnessDeclaration.DECLARADA_POR_PROYECTISTA
    entradas = [CalculationTraceEntry(
        id="rigid_body_premise",
        description="Premisa de que el eje de tres huellas gira como un solo cuerpo rígido.",
        equation_symbolic="E.060 §15.2.6 exige evaluar la rigidez; no prescribe criterio con que hacerlo",
        equation_substituted=(
            "Declaración del proyectista: el modelo adoptado satisface §15.2.6." if declarada
            else "Sin declaración del proyectista."
        ),
        result_value=0.0, result_unit="—",
        hypotheses=[RIGID_BODY_PREMISE, VIA_AXIS_NOTE,
                    STIFFNESS_DECLARED_NOTE if declarada else STIFFNESS_NOT_DECLARED_NOTE],
        code_name="N/A (hipótesis de modelación)",
        code_reference="E.060 §15.2.6 (manda evaluar la rigidez de las vigas de conexión, sin prescribir método)",
        status=CheckStatus.INFO if declarada else CheckStatus.NOT_VERIFIED,
        open_tbd=None if declarada else "TBD-C1",
    )]
    peor = min(v.solutions.items(), key=lambda kv: kv[1].sigma_extremes_kPa()[0])
    nombre, sol = peor
    s_min, s_max = sol.sigma_extremes_kPa()
    huellas = " | ".join(
        f"{k}: [{f.start_m:.3f}, {f.end_m:.3f}] m × {f.width_m:.3f} m" for k, f in v.footprints.items()
    )
    entradas.append(CalculationTraceEntry(
        id="rigid_axis_pressure",
        description=f"Recta de presión del eje {v.tie.label} sobre sus tres huellas",
        equation_symbolic="p(s) = P/A + (M_o − P·x_c)/I · (s − x_c), sobre todas las huellas del eje",
        equation_substituted=(
            f"{huellas} | combinación con la menor presión «{nombre}»: p₀ = {sol.p0:.3f} kPa, "
            f"p₁ = {sol.p1:+.4f} kPa/m, x_c = {sol.x_c:.4f} m, σ = [{s_min:.2f}, {s_max:.2f}] kPa"
        ),
        result_value=s_min, result_unit="kPa",
        hypotheses=[VIA_AXIS_NOTE, "Ninguna combinación despega: con despegue el eje se rechaza (como la conectada)."],
        governing_combo=nombre,
        code_name="N/A (hipótesis de modelación)",
        code_reference="Equilibrio de un cuerpo rígido (L1 A extendido, V3-f A)",
        status=CheckStatus.INFO,
    ))
    return entradas


def row_demand(v: ViaStatics, via_label: str, columnas: dict, eje: str):
    """La demanda de la fila de la combinada en X a partir del diagrama del eje (V3-g A).

    Devuelve una función d → dict con Mu⁺, Mu⁻ (en las caras y entre las columnas) y Vu (a d de las caras),
    cada uno con su combinación y su sección, en la coordenada s del eje."""
    f = v.footprints[via_label]
    s1, s2 = v.via_columns_s
    lado = lambda c: c.placement.column.bx_m if eje == "X" else c.placement.column.by_m
    c1, c2 = columnas
    caras = [(s1 - lado(c1) / 2, s1 + lado(c1) / 2), (s2 - lado(c2) / 2, s2 + lado(c2) / 2)]
    caras.sort()
    (i1, d1), (i2, d2) = caras

    def demanda(d_m: float) -> dict:
        flex = [i1, d1, i2, d2] + [d1 + (i2 - d1) * k / _SAMPLES for k in range(1, _SAMPLES)]
        flex = [s for s in flex if f.start_m - 1e-9 <= s <= f.end_m + 1e-9]
        corte = [s for s in (i1 - d_m, d1 + d_m, i2 - d_m, d2 + d_m) if f.start_m < s < f.end_m]
        corte = [s for s in corte if not (i1 < s < d1 or i2 < s < d2)]
        out = {"Mu_pos": (0.0, None, None), "Mu_neg": (0.0, None, None), "Vu": (0.0, None, None)}
        for nombre, sol in v.factored_solutions:
            tol = 1e-9 * max(sol.P_total_kN, 1.0) * max(sol.s_end_m - sol.s_start_m, 1.0)
            for s in flex:
                m = sol.M(s)
                if design_extreme(m, tol) > out["Mu_pos"][0]:
                    out["Mu_pos"] = (design_extreme(m, tol), nombre, s)
                if design_extreme(-m, tol) > out["Mu_neg"][0]:
                    out["Mu_neg"] = (design_extreme(-m, tol), nombre, s)
            for s in corte:
                vv = abs(sol.V(s))
                if vv > out["Vu"][0]:
                    out["Vu"] = (vv, nombre, s)
        out["faces"] = (i1, d1, i2, d2)
        out["edges"] = (f.start_m, f.end_m)
        out["width_m"] = f.width_m
        return out

    return demanda
