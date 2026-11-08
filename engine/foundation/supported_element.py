"""El elemento que se apoya en la zapata: anclaje de su refuerzo y estribos de borde (Fase 12).

Decisiones del proyectista del 2026-11-04 (`docs/fase12_analisis_cimentacion_placas.md` §7):

- **P12-5 A · peralte compatible con el anclaje (E.060 §15.7, segunda frase; §21.12.2.1).**
  Verificación común a columnas y placas, en las tres tipologías. Datos del proyecto,
  opcionales: la barra vertical de mayor diámetro (`Column.vertical_bar`) y si termina en
  gancho de 90° (`Column.vertical_bar_hooked`). Sin ellos: NO VERIFICADO sin `open_tbd`,
  porque falta un dato del proyecto, no un criterio (CLAUDE.md §6).
- **P12-7 A · estribos prolongados en la zapata (§21.12.2.3).** Regla de detalle: si un borde
  del elemento dista del borde de la zapata h/2 o menos, y la zapata transfiere fuerzas
  sísmicas (§21.12.1.1), sus estribos se prolongan dentro de la zapata. Se escribe como
  INFO: no cambia ningún estado.

REQUISITO NORMATIVO, INTERPRETACIÓN E HIPÓTESIS
===============================================
- Requisito (§15.7): «El peralte de la zapata deberá ser compatible con los requerimientos de
  anclaje de las armaduras de las columnas, pedestales y muros que se apoyen en la zapata.»
  §21.12.2.1: el refuerzo longitudinal de los elementos que resisten sismo «debe estar
  anclado para desarrollar totalmente la tracción en la interfase».
- Interpretación del programa: las barras se desarrollan a fy en la interfase, que es la
  cara superior de la zapata.
  - En TRACCIÓN cuando alguna combinación factorizada tiene sismo (§21.12.2.1), tracción neta
    (Pu < 0) o momento: el motor no conoce el reparto de esfuerzos dentro de la sección del
    elemento y no puede descartar la tracción en una cara. Es el mismo criterio del módulo de
    transferencia C3 (`column_transfer.py`).
  - En COMPRESIÓN cuando alguna tiene Pu > 0 (§12.3).
- Hipótesis de modelación: la barra baja hasta apoyarse sobre la parrilla inferior, de modo
  que la longitud disponible es `h − recubrimiento − 2·db_parrilla`. En compresión el gancho
  no cuenta (§12.5.5): se descuenta el doblez con el diámetro mínimo de la Tabla 7.1.
- Sin los factores de reducción de §12.3.3 y §12.5.3 (ψc = ψr = 1, que §12.5.3 permite
  conservadoramente), con concreto de peso normal y barras sin recubrimiento epóxico.
- Barra recta en tracción: §12.2.3 pide cb, la menor distancia entre el centro de la barra y
  la superficie o la mitad de la separación entre barras, que dependen del armado del
  elemento. El motor no la tiene y no la supone: NO VERIFICADO con el dato que falta.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

from engine.codes.peru.e060_development import compression_development_length, hook_development_length
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.domain.column import SECTIONLESS_SUPPORT, VERTICAL_BAR_NONE, Column
from engine.domain.loads import LoadCombination
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

ANCHORAGE_DISCARD_REASON = (
    "Peralte insuficiente para anclar el refuerzo del elemento soportado (E.060 §15.7)."
)

ANCHORAGE_HYPOTHESES = [
    "Interpretación del programa: el refuerzo vertical se desarrolla a fy en la interfase "
    "(cara superior de la zapata). En tracción si alguna combinación factorizada tiene sismo "
    "(§21.12.2.1), tracción neta o momento; en compresión si alguna tiene Pu > 0 (§12.3).",
    "Hipótesis de modelación: la barra se apoya sobre la parrilla inferior; disponible = "
    "h − recubrimiento − 2·db de la parrilla. En compresión el gancho no cuenta (§12.5.5) y "
    "se descuenta el doblez con el diámetro mínimo de la Tabla 7.1.",
    "Sin reducciones de §12.3.3 ni §12.5.3 (ψc = ψr = 1, permitido por §12.5.3); concreto de "
    "peso normal y barra sin recubrimiento epóxico (λ = ψe = 1).",
]


def min_inside_bend_diameter_m(db_m: float) -> float:
    """Tabla 7.1: 6db de 1/4" a 1"; 8db de 1 1/8" a 1 3/8"; 10db de 1 11/16" a 2 1/4"."""
    if db_m <= 0.0254 + 1e-9:
        return 6.0 * db_m
    if db_m <= 0.0349 + 1e-9:
        return 8.0 * db_m
    return 10.0 * db_m


@dataclass(frozen=True)
class AnchorageDemand:
    tension: bool
    compression: bool


def anchorage_demand(factored: Iterable[LoadCombination]) -> AnchorageDemand:
    combos = list(factored)
    tension = any(
        c.includes_seismic_loads or c.P_kN < 0.0 or abs(c.Mx_kNm) > 1e-9 or abs(c.My_kNm) > 1e-9
        for c in combos
    )
    compression = any(c.P_kN > 0.0 for c in combos)
    return AnchorageDemand(tension=tension, compression=compression)


def anchorage_trace_entry(
    column: Column,
    factored: Iterable[LoadCombination],
    h_m: float,
    cover_m: float,
    db_mat_m: float,
    fc_MPa: float,
    fy_MPa: float,
    *,
    entry_id: str = "anchorage",
    scope: str | None = None,
    element_name: str | None = None,
) -> CalculationTraceEntry:
    """La entrada de traza de P12-5. FAIL solo si un requisito calculado no cabe."""
    nombre = element_name or column.element_label
    demanda = anchorage_demand(factored)
    disponible = h_m - cover_m - 2.0 * db_mat_m
    base = dict(
        id=entry_id,
        scope=scope,
        description=f"Anclaje del refuerzo de la {nombre} dentro de la zapata",
        code_name="E.060",
        code_reference="§15.7 (peralte compatible con el anclaje); §21.12.2.1; §12.3; §12.5; §7.2.1",
        hypotheses=list(ANCHORAGE_HYPOTHESES),
    )
    disp_txt = (
        f"disponible = h − r − 2·db_parrilla = {h_m:.3f} − {cover_m:.3f} − 2·{db_mat_m:.4f} "
        f"= {disponible:.4f} m"
    )
    # D13-6 (2026-11-07): el apoyo sin sección es una carga; no hay elemento que anclar.
    if column.element_type == SECTIONLESS_SUPPORT:
        return CalculationTraceEntry(
            **{**base, "hypotheses": list(ANCHORAGE_HYPOTHESES) + [
                "D13-6 A y S1 A (decisión del proyectista): el apoyo sin sección (la escalera) es "
                "una carga sobre la zapata combinada, sin elemento ni refuerzo que anclar.",
            ]},
            equation_symbolic="apoyo sin sección → no hay refuerzo que anclar",
            equation_substituted=f"{disp_txt}. Apoyo sin sección: no aplica.",
            result_value=disponible,
            result_unit="m (disponible)",
            status=CheckStatus.INFO,
        )
    # M2 A (2026-11-07): muro de albañilería declarado SIN refuerzo vertical propio (confinado):
    # el refuerzo está en las columnas de confinamiento, que se verifican como columnas.
    if column.vertical_bar == VERTICAL_BAR_NONE:
        return CalculationTraceEntry(
            **{**base, "hypotheses": list(ANCHORAGE_HYPOTHESES) + [
                "M2 A (decisión del proyectista, 2026-11-07): el muro de albañilería confinada no "
                "tiene refuerzo vertical propio; el que se ancla en la cimentación (E.070 12.2) es "
                "el de las columnas de confinamiento, que se verifican como columnas. Lo DECLARA "
                "el proyectista; sin declararlo, la verificación queda NO VERIFICADA.",
            ]},
            equation_symbolic="sin refuerzo vertical propio declarado → no hay barra que anclar",
            equation_substituted=(
                f"{disp_txt}. Declarado sin refuerzo vertical propio (albañilería confinada): no "
                f"hay longitud de anclaje que comparar en este elemento."
            ),
            result_value=disponible,
            result_unit="m (disponible)",
            status=CheckStatus.INFO,
        )
    faltan = [
        campo for campo, valor in (
            ("column.vertical_bar", column.vertical_bar),
            ("column.vertical_bar_hooked", column.vertical_bar_hooked),
        ) if valor is None
    ]
    if faltan:
        return CalculationTraceEntry(
            **base,
            equation_symbolic="l_requerida <= h − r − 2·db_parrilla",
            equation_substituted=(
                f"{disp_txt}. Faltan datos del proyecto: {', '.join(faltan)}. Sin la barra "
                f"vertical y su terminación no puede compararse la longitud de anclaje."
            ),
            result_value=disponible,
            result_unit="m (disponible)",
            status=CheckStatus.NOT_VERIFIED,
        )

    db = rebar_by_designation(column.vertical_bar).diameter_mm / 1000.0
    partes: list[str] = []
    cocientes: list[float] = []
    estados: list[CheckStatus] = []
    if demanda.tension:
        if column.vertical_bar_hooked:
            gancho = hook_development_length(db, fy_MPa, fc_MPa, "90")
            cocientes.append(gancho.ldg_m / disponible)
            estados.append(CheckStatus.PASS if gancho.ldg_m <= disponible + 1e-9 else CheckStatus.FAIL)
            partes.append(f"Tracción, gancho de 90° (§12.5): {gancho.equation_substituted} "
                          f"frente a {disponible * 1000:.1f} mm")
        else:
            estados.append(CheckStatus.NOT_VERIFIED)
            partes.append("Tracción con barra recta (§12.2.3): falta cb —recubrimiento y "
                          "separación de las barras del elemento—; el motor no lo supone")
    if demanda.compression:
        ldc, _eq, sustitucion = compression_development_length(db, fy_MPa, fc_MPa)
        recta = disponible
        detalle_gancho = ""
        if column.vertical_bar_hooked:
            D = min_inside_bend_diameter_m(db)
            recta = disponible - D / 2.0 - db
            detalle_gancho = (f"; el gancho no cuenta (§12.5.5): recta = {disponible:.4f} − "
                              f"D/2 − db = {disponible:.4f} − {D / 2:.4f} − {db:.4f} = {recta:.4f} m")
        cocientes.append(ldc / recta if recta > 0 else float("inf"))
        estados.append(CheckStatus.PASS if ldc <= recta + 1e-9 else CheckStatus.FAIL)
        partes.append(f"Compresión (§12.3): {sustitucion}{detalle_gancho}")
    if not partes:
        return CalculationTraceEntry(
            **base,
            equation_symbolic="sin demanda",
            equation_substituted=f"{disp_txt}. Ninguna combinación factorizada carga las barras.",
            result_value=0.0, result_unit="adimensional (l_req/l_disp)",
            status=CheckStatus.INFO,
        )
    return CalculationTraceEntry(
        **base,
        equation_symbolic="l_requerida / (h − r − 2·db_parrilla) <= 1",
        equation_substituted=f"Barra {column.vertical_bar} (db = {db * 1000:.1f} mm), "
        f"{'con' if column.vertical_bar_hooked else 'sin'} gancho. {disp_txt}. " + " | ".join(partes),
        result_value=min(max(cocientes), 1e9) if cocientes else 0.0,
        result_unit="adimensional (l_req/l_disp)",
        status=CheckStatus.worst(estados),
    )


EDGE_STIRRUPS_HYPOTHESES = [
    "P12-7 A (decisión del proyectista, 2026-11-04): indicación de detalle para la memoria; "
    "no cambia el estado de la alternativa.",
    "Se aplica cuando alguna combinación factorizada tiene sismo: la zapata transfiere fuerzas "
    "sísmicas (§21.12.1.1).",
]


def edge_stirrups_trace_entry(
    column: Column,
    margins_m: Iterable[float],
    h_m: float,
    has_seismic: bool,
    *,
    scope: str | None = None,
    element_name: str | None = None,
    entry_id: str = "edge_stirrups",
) -> CalculationTraceEntry | None:
    """§21.12.2.3. `margins_m`: distancias de cada borde del elemento al borde de la zapata.

    Devuelve None cuando la regla no se activa: no hay nada que indicar."""
    if not has_seismic:
        return None
    m = min(margins_m)
    if m > h_m / 2.0 + 1e-9:
        return None
    nombre = element_name or column.element_label
    return CalculationTraceEntry(
        id=entry_id,
        scope=scope,
        description=f"Estribos de la {nombre} prolongados dentro de la zapata (E.060 §21.12.2.3)",
        equation_symbolic="distancia borde del elemento – borde de zapata <= h/2",
        equation_substituted=(
            f"{m:.4f} m <= h/2 = {h_m / 2:.4f} m: los estribos del elemento deben extenderse "
            f"dentro de la zapata una distancia no menor que la longitud de desarrollo en "
            f"tracción de su refuerzo longitudinal."
        ),
        result_value=m,
        result_unit="m",
        hypotheses=list(EDGE_STIRRUPS_HYPOTHESES),
        code_name="E.060",
        code_reference="§21.12.2.3",
        status=CheckStatus.INFO,
    )
