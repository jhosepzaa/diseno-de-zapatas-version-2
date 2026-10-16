"""Contrato SI de transmisión local §15.8; no sustituye el diseño de la zapata."""
from __future__ import annotations

from math import hypot
from typing import Literal
from pydantic import Field, field_validator, model_validator
from engine.codes.peru.rebar_catalog_peru import rebar_by_designation
from engine.results.calculation_trace import CalculationTrace
from engine.results.status import CheckStatus
from engine.results.mechanism import EngineeringModel, MechanismCheck
from engine.results.vocabulary import StatusLabel


class TransferGeometry(EngineeringModel):
    column_x_m: float = Field(gt=0)
    column_y_m: float = Field(gt=0)
    support_x_m: float = Field(gt=0)
    support_y_m: float = Field(gt=0)
    support_depth_m: float = Field(gt=0)
    supported_height_m: float = Field(gt=0)
    offset_x_m: float
    offset_y_m: float
    bottom_clear_cover_m: float = Field(ge=0)

    @model_validator(mode="after")
    def contained(self):
        if (abs(self.offset_x_m) + self.column_x_m / 2 > self.support_x_m / 2 + 1e-12
                or abs(self.offset_y_m) + self.column_y_m / 2 > self.support_y_m / 2 + 1e-12):
            raise ValueError("La superficie completa del elemento debe estar dentro del apoyo prismático.")
        if self.bottom_clear_cover_m >= self.support_depth_m:
            raise ValueError("El recubrimiento inferior debe ser menor que el espesor del apoyo.")
        return self


class TransferMaterials(EngineeringModel):
    fc_supported_MPa: float | None = Field(default=None, gt=0)
    fc_support_MPa: float | None = Field(default=None, gt=0)
    fy_MPa: float | None = Field(default=None, gt=0)
    concrete_type: Literal["NORMAL", "LIVIANO"] | None = None


class TransferAction(EngineeringModel):
    name: str = Field(min_length=1, max_length=120)
    type: Literal["FACTORIZADA"]
    P_kN: float = Field(description="Compresión positiva; acciones en el centro de la interfaz, sin peso de zapata.")
    Mx_kNm: float = Field(description="Momento que desplaza la resultante en X, convención existente E.050.")
    My_kNm: float
    Hx_kN: float
    Hy_kN: float
    includes_seismic_loads: bool


class StandardHookGeometry(EngineeringModel):
    bend_axis: Literal["X", "Y"]
    bend_sign: Literal["+", "-"]
    inside_bend_diameter_mm: float = Field(gt=0)
    straight_before_bend_m: float = Field(ge=0, description="Interfaz a tangencia inicial del doblez, eje de barra.")
    tail_length_m: float = Field(gt=0, description="Cola recta después de tangencia final, medida por eje.")
    exposure: Literal["CONTRA_SUELO", "PROTEGIDO"]
    clear_cover_m: float = Field(ge=0, description="Recubrimiento requerido por el detalle, todas las caras exteriores del alojamiento.")


class TransferAnchor(EngineeringModel):
    termination: Literal["RECTA_CONTINUA", "GANCHO_90", "GANCHO_180", "TRASLAPE", "MECANICO"]
    available_m: float = Field(ge=0)
    hook: StandardHookGeometry | None = None

    @model_validator(mode="after")
    def hook_matches_termination(self):
        if self.hook is not None and self.termination not in ("GANCHO_90", "GANCHO_180"):
            raise ValueError("La geometría de gancho solo corresponde a una terminación GANCHO_90/180.")
        return self


class TransferBar(EngineeringModel):
    id: str = Field(min_length=1, max_length=80)
    designation: str
    coating: Literal["SIN_TRATAMIENTO"] = Field(description="Alcance v1: barras sin tratamiento superficial declarado.")
    x_m: float = Field(description="Centro de barra respecto del centro del elemento soportado.")
    y_m: float
    role: Literal["LONGITUDINAL", "FRICCION"]
    supported_anchor: TransferAnchor | None = None
    support_anchor: TransferAnchor | None = None

    @field_validator("designation")
    @classmethod
    def catalogued(cls, value):
        rebar_by_designation(value)
        return value


class TransferSurface(EngineeringModel):
    kind: Literal["MONOLITICA", "RUGOSA", "NO_RUGOSA"]
    clean_and_laitance_free: bool | None = None
    roughness_mm: float | None = Field(default=None, ge=0)
    specified_in_construction_documents: bool | None = None


class ColumnTransferRequest(EngineeringModel):
    schema_version: Literal["1"] = "1"
    units: Literal["SI"] = "SI"
    foundation_type: Literal["aislada", "combinada", "conectada"]
    interface_id: str = Field(min_length=1, max_length=120)
    alternative_id: str | None = Field(default=None, max_length=120)
    element_type: Literal["COLUMNA", "PEDESTAL", "MURO"]
    construction: Literal["EN_OBRA", "PREFABRICADA", "ARTICULADA"]
    fixed_base: bool
    geometry: TransferGeometry
    materials: TransferMaterials
    # None significa desconocido, [] significa que se declara ausencia de barras.
    bars: list[TransferBar] | None = Field(default=None, max_length=256)
    surface: TransferSurface | None = None
    actions: list[TransferAction] = Field(min_length=1, max_length=128)
    transverse_extension_into_support_m: float | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def consistent(self):
        if len({a.name for a in self.actions}) != len(self.actions):
            raise ValueError("Nombres de combinación duplicados.")
        bars = self.bars or []
        if len({b.id for b in bars}) != len(bars):
            raise ValueError("Identificadores de barra duplicados: cada barra física se cuenta una sola vez.")
        g = self.geometry
        for i, b in enumerate(bars):
            r = rebar_by_designation(b.designation).diameter_mm / 2000
            if abs(b.x_m) + r >= g.column_x_m / 2 or abs(b.y_m) + r >= g.column_y_m / 2:
                raise ValueError(f"Barra {b.id}: falta recubrimiento o sale del elemento soportado.")
            for other in bars[:i]:
                r2 = rebar_by_designation(other.designation).diameter_mm / 2000
                if hypot(b.x_m-other.x_m, b.y_m-other.y_m) <= r+r2:
                    raise ValueError(f"Barras {b.id}/{other.id} superpuestas o en contacto; paquetes no modelados.")
            if b.support_anchor and b.support_anchor.available_m > g.support_depth_m-g.bottom_clear_cover_m+1e-12:
                raise ValueError(f"Barra {b.id}: anclaje disponible excede espesor menos recubrimiento inferior.")
            if b.supported_anchor and b.supported_anchor.available_m > g.supported_height_m+1e-12:
                raise ValueError(f"Barra {b.id}: anclaje disponible excede altura del elemento soportado.")
        return self


class ColumnTransferResult(EngineeringModel):
    schema_version: Literal["1"] = "1"
    scope: Literal["INTERFAZ_LOCAL"] = "INTERFAZ_LOCAL"
    request: ColumnTransferRequest
    overall_status: CheckStatus
    status_label: StatusLabel
    verified: bool
    compliant: bool
    foundation_compliance_assessed: Literal[False] = False
    checks: list[MechanismCheck]
    trace: CalculationTrace
    missing_data: list[str]
    rejection_reasons: list[str]
    limitations: list[str]
