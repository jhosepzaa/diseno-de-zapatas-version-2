"""Peso propio de la zapata y peso del relleno de suelo sobre la zapata.

No es una ecuación normativa (es geometría + peso unitario), por eso no lleva
cita de artículo -- se marca "N/A" en el CalculationTrace cuando corresponda.

Depende de B, L, h (candidato), por lo que debe recalcularse en cada iteración
de h (punto 4 de la corrección de Fase 2) -- nunca se congela un valor de peso
propio calculado para un h distinto del que se está evaluando.
"""

from __future__ import annotations

from pydantic import BaseModel


class SelfWeightResult(BaseModel):
    W_footing_kN: float
    W_soil_backfill_kN: float
    W_total_kN: float


def compute_self_weight(
    B_m: float,
    L_m: float,
    h_m: float,
    Df_m: float,
    concrete_unit_weight_kNm3: float,
    soil_unit_weight_kNm3: float,
) -> SelfWeightResult:
    """W_footing = gamma_concreto * B * L * h.
    W_relleno = gamma_suelo * B * L * (Df - h), solo si Df > h (relleno sobre la
    zapata); si Df <= h, no hay relleno sobre la zapata y este término es 0.
    """
    W_footing = concrete_unit_weight_kNm3 * B_m * L_m * h_m
    backfill_thickness = max(Df_m - h_m, 0.0)
    W_soil = soil_unit_weight_kNm3 * B_m * L_m * backfill_thickness
    return SelfWeightResult(
        W_footing_kN=W_footing,
        W_soil_backfill_kN=W_soil,
        W_total_kN=W_footing + W_soil,
    )


def compute_self_weight_tee(
    longitudinal_m: float,
    transverse_m: float,
    h_m: float,
    flange_thickness_m: float,
    web_width_m: float,
    Df_m: float,
    concrete_unit_weight_kNm3: float,
    soil_unit_weight_kNm3: float,
) -> SelfWeightResult:
    """M3 (2026-11-23): la sección T invertida. Concreto = γc·Llong·(B·hf + bw·(h − hf)). Relleno sobre el ala, a los
    lados del alma, hasta el nivel del terreno: γs·Llong·(B·máx(Df − hf, 0) − bw·máx(mín(Df, h) − hf, 0)). Con hf = h
    es la misma fórmula de la sección rectangular."""
    W_footing = concrete_unit_weight_kNm3 * longitudinal_m * (
        transverse_m * flange_thickness_m + web_width_m * (h_m - flange_thickness_m))
    W_soil = soil_unit_weight_kNm3 * longitudinal_m * (
        transverse_m * max(Df_m - flange_thickness_m, 0.0)
        - web_width_m * max(min(Df_m, h_m) - flange_thickness_m, 0.0))
    return SelfWeightResult(W_footing_kN=W_footing, W_soil_backfill_kN=W_soil, W_total_kN=W_footing + W_soil)


def weight_components_kN(self_weight: SelfWeightResult) -> tuple[float, float]:
    """(concreto de la zapata, relleno sobre ella), para presentarlos por separado (M10). Los pesos salen de
    `compute_self_weight`, la única fórmula del motor; quien presenta no la repite."""
    return self_weight.W_footing_kN, self_weight.W_soil_backfill_kN


# --- Sobrecarga sobre el terreno (OV-2, aprobada el 2026-10-29) --------------------------
# Decisión del proyectista del 2026-10-31: la s/c se evalúa SOLO en las combinaciones de
# servicio de gravedad. En las que llevan sismo o viento —acciones momentáneas— no se suma.

SURCHARGE_HYPOTHESES = [
    "Sobrecarga uniforme s/c sobre el terreno, encima de TODA la huella de la zapata: se suma "
    "como una carga vertical centrada, igual que el relleno, en la presión de contacto de las "
    "combinaciones de servicio SIN sismo ni viento. Es la forma en que la restan los textos de "
    "diseño (σneto = σt − γm·Df − s/c).",
    "NO se suma en las combinaciones de servicio con sismo o viento: criterio del proyectista "
    "(2026-10-31), no exigencia normativa. Son acciones momentáneas, y sumarles además la s/c "
    "agrandaría el área sin necesidad.",
    "NO entra en la estabilidad: es carga viva, y la fuerza estabilizante es solo carga muerta "
    "(E.020 art. 20.1).",
    "NO entra en el diseño factorizado (punzonamiento, flexión, cortante): actúa sobre la "
    "zapata y la reacción del suelo que produce la equilibra en el mismo sitio, como el "
    "relleno.",
    "NO entra en el despegue del sistema conectado: omitir una carga hacia abajo deja ese "
    "control del lado desfavorable, es decir, conservador.",
]


def surface_surcharge_kN(B_m: float, L_m: float, surcharge_kPa: float) -> float:
    """Resultante de la sobrecarga sobre la huella B × L. Una sola implementación (OV-2)."""
    return surcharge_kPa * B_m * L_m


def surcharge_applies(includes_seismic_loads: bool, includes_wind_loads: bool) -> bool:
    """¿Lleva s/c esta combinación de servicio? Solo si no tiene sismo ni viento (2026-10-31)."""
    return not (includes_seismic_loads or includes_wind_loads)


def surcharge_trace_entry(B_m: float, L_m: float, surcharge_kPa: float):
    """Entrada de traza de la sobrecarga, solo si se declaró una (s/c > 0). Sin sobrecarga no
    se emite nada: la traza de las geometrías sin s/c queda idéntica a la de antes."""
    if surcharge_kPa <= 0.0:
        return None
    from engine.results.calculation_trace import CalculationTraceEntry
    from engine.results.status import CheckStatus

    S = surface_surcharge_kN(B_m, L_m, surcharge_kPa)
    return CalculationTraceEntry(
        id="surcharge",
        description="Sobrecarga sobre el terreno encima de la zapata (s/c)",
        equation_symbolic="S = s/c * B * L",
        equation_substituted=f"S = {surcharge_kPa:.3f}*{B_m}*{L_m} = {S:.2f} kN",
        result_value=S,
        result_unit="kN",
        hypotheses=list(SURCHARGE_HYPOTHESES),
        code_name="N/A",
        code_reference="N/A (carga declarada por el proyectista; no es una ecuación normativa)",
        status=CheckStatus.INFO,
    )
