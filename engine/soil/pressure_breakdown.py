"""Desglose de la presión de contacto de servicio (M10, 2026-11-23).

Presentación de lo que el motor ya calcula, sin cambiar ningún resultado. La presión de contacto
de las tres tipologías carga el suelo con la columna (o las columnas), el peso del concreto de la
zapata, el del relleno que queda encima y, si corresponde, la sobrecarga sobre el terreno (OV-2).
Muchas memorias comparan solo P/A con la admisible: el desglose muestra cuánto pesa cada parte,
para que el proyectista vea de dónde sale la diferencia
(docs/evaluacion_documentos_externos_2026_11_23.md, M10).

Los términos se escriben sobre el área real B·L y suman la presión media; el pico sale del modelo
de contacto (núcleo central o área efectiva) y no se descompone.
"""
from __future__ import annotations

from pydantic import BaseModel

from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.self_weight import SelfWeightResult, weight_components_kN
from engine.soil.pressure_basis import convert_pressure

SERVICE_PRESSURE_BREAKDOWN_NOTE = (
    "Términos sobre el área real B·L: su suma es la presión media. El pico lo da el modelo de "
    "contacto con la excentricidad. Una memoria que compara solo P/A con la admisible omite el peso "
    "de la zapata y del relleno; con base NETA, el motor resta γ·Df del pico antes de compararlo."
)


class ServicePressureBreakdown(BaseModel):
    combo_name: str
    area_m2: float
    P_column_kN: float
    footing_weight_kN: float
    backfill_weight_kN: float
    surcharge_kN: float
    q_column_kPa: float
    q_footing_kPa: float
    q_backfill_kPa: float
    q_surcharge_kPa: float
    q_avg_kPa: float
    qmax_kPa: float
    pressure_basis: str
    overburden_kPa: float
    qmax_in_basis_kPa: float
    qadm_kPa: float


def service_pressure_breakdown(
    combo_name: str,
    B_m: float,
    L_m: float,
    P_column_kN: float,
    self_weight: SelfWeightResult,
    surcharge_kN: float,
    qmax_kPa: float,
    soil: SoilProfile,
) -> ServicePressureBreakdown:
    """`P_column_kN` es la carga de columna que recibe el suelo en esa combinación, con la
    reducción sísmica si corresponde (`depth_solver.soil_actions`); `surcharge_kN`, la sobrecarga
    que entró en ESA combinación (cero en las de sismo o viento)."""
    A = B_m * L_m
    concreto, relleno = weight_components_kN(self_weight)
    q_col = P_column_kN / A
    q_zap = concreto / A
    q_rel = relleno / A
    q_sc = surcharge_kN / A
    sobrecapa = soil.gamma_kNm3 * soil.Df_m if soil.pressure_basis is PressureBasis.NETA else 0.0
    return ServicePressureBreakdown(
        combo_name=combo_name, area_m2=A, P_column_kN=P_column_kN,
        footing_weight_kN=concreto, backfill_weight_kN=relleno,
        surcharge_kN=surcharge_kN,
        q_column_kPa=q_col, q_footing_kPa=q_zap, q_backfill_kPa=q_rel, q_surcharge_kPa=q_sc,
        q_avg_kPa=q_col + q_zap + q_rel + q_sc, qmax_kPa=qmax_kPa,
        pressure_basis=soil.pressure_basis.value, overburden_kPa=sobrecapa,
        qmax_in_basis_kPa=convert_pressure(qmax_kPa, PressureBasis.BRUTA, soil.pressure_basis,
                                           soil.gamma_kNm3, soil.Df_m),
        qadm_kPa=soil.qadm_kPa,
    )
