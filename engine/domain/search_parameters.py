"""Parámetros de búsqueda para la generación de geometría B-L y la iteración de h.

Puramente definidos por el usuario del programa -- no hay valores normativos aquí.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from engine.reinforcement.declared_reinforcement import DeclaredBar
from engine.reinforcement.face_reinforcement import TopCoverDeclaration


class GeometrySearchParameters(BaseModel):
    B_min_m: float = Field(..., gt=0)
    B_max_m: float = Field(..., gt=0)
    B_step_m: float = Field(..., gt=0)
    L_min_m: float = Field(..., gt=0)
    L_max_m: float = Field(..., gt=0)
    L_step_m: float = Field(..., gt=0)
    max_LB_ratio: float = Field(default=2.0, gt=1.0)

    @model_validator(mode="after")
    def _rangos_consistentes(self) -> "GeometrySearchParameters":
        if self.B_max_m < self.B_min_m:
            raise ValueError("B_max_m debe ser >= B_min_m")
        if self.L_max_m < self.L_min_m:
            raise ValueError("L_max_m debe ser >= L_min_m")
        return self


class DepthSearchParameters(BaseModel):
    h_min_m: float = Field(..., gt=0)
    h_max_m: float = Field(..., gt=0)
    h_step_m: float = Field(..., gt=0)
    assumed_bar_diameter_mm: float = Field(
        default=16.0,
        gt=0,
        description=(
            "Diámetro de barra asumido para estimar d antes de diseñar el acero "
            "(d = h - recubrimiento - db/2). Supuesto de ingeniería editable, no normativo."
        ),
    )
    hook_type_x: Literal["ninguno", "90", "180"] = Field(
        default="ninguno",
        description="Gancho declarado en dirección X. NUNCA se asume: por defecto no hay gancho.",
    )
    hook_type_y: Literal["ninguno", "90", "180"] = Field(
        default="ninguno",
        description="Gancho declarado en dirección Y. NUNCA se asume: por defecto no hay gancho.",
    )
    # Fase 12, P12-21 B (2026-11-07): el gancho de la barra SUPERIOR se declara aparte. Con la
    # columna en el borde la barra superior solo dispone del ancho de la columna hacia el
    # borde, igual que la inferior; declarar el gancho de una no lo declara para la otra.
    top_hook_type_x: Literal["ninguno", "90", "180"] = Field(
        default="ninguno",
        description="Gancho de la barra superior en X. NUNCA se asume: por defecto, recta.",
    )
    top_hook_type_y: Literal["ninguno", "90", "180"] = Field(
        default="ninguno",
        description="Gancho de la barra superior en Y. NUNCA se asume: por defecto, recta.",
    )
    cover_override_mm: float | None = Field(
        default=None,
        description="Recubrimiento a usar en vez del valor por defecto de E.060 §7.7.1 a) (75 mm).",
    )
    # M7 (2026-11-23): parrilla inferior DECLARADA. Se verifica y no se elige otra; las dos direcciones o ninguna.
    declared_rebar_x: DeclaredBar | None = Field(
        default=None, description="M7: barra y separación declaradas de la parrilla inferior en X.")
    declared_rebar_y: DeclaredBar | None = Field(
        default=None, description="M7: barra y separación declaradas de la parrilla inferior en Y.")
    # Fase 14 (2026-11-15), solo para la zapata ATADA por vigas (eje y grupo). Por defecto, nada cambia.
    weight_keeps_contact: bool = Field(
        default=False,
        description=(
            "Con la resultante de la carga corregida fuera de la huella pero la de la carga TOTAL (con el peso "
            "factorizado) dentro, la combinación se juzga como contrapeso (E6), igual que con Pu ≤ 0."
        ),
    )
    punching_transfer_moments: dict[str, tuple[float, float]] | None = Field(
        default=None,
        description=(
            "Por combinación factorizada, el momento (Mx, My) que el elemento transfiere a la zapata (§11.12.7). En "
            "una zapata atada la carga corregida trae además el momento que entregan las vigas, que no pasa por la "
            "columna. None: el de la combinación, como siempre."
        ),
    )
    # Fase 12, P12-18 (2026-11-05): recubrimiento de la cara SUPERIOR. None = el mínimo de
    # E.060 §7.7.1 b) según la barra (40 mm hasta 5/8", 50 mm desde 3/4").
    top_cover: TopCoverDeclaration | None = Field(
        default=None,
        description="Recubrimiento superior declarado; sin él, E.060 §7.7.1 b) según la barra.",
    )
    # Fase 12, P12-15 (2026-11-05): factor de CM del peso propio y del relleno en las
    # combinaciones FACTORIZADAS del modo DIRECTO, donde el motor no conoce la composición. En
    # los modos por casos y de combinaciones del programa se usa el de cada combinación. Sin él,
    # el acero superior de las combinaciones que despegan queda NO VERIFICADO (dato faltante).
    self_weight_dead_load_factor: float | None = Field(
        default=None,
        gt=0,
        description="Factor de CM del peso propio en modo directo (solo factorizadas).",
    )

    @model_validator(mode="after")
    def _rangos_consistentes(self) -> "DepthSearchParameters":
        if self.h_max_m < self.h_min_m:
            raise ValueError("h_max_m debe ser >= h_min_m")
        if (self.declared_rebar_x is None) != (self.declared_rebar_y is None):
            raise ValueError("M7: la parrilla declarada lleva las dos direcciones, X e Y, o ninguna.")
        return self

