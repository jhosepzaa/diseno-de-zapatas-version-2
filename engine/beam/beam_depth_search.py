"""Predimensionamiento y búsqueda del peralte de la viga de conexión (decisiones del 2026-11-09).

DE DÓNDE SALE CADA REGLA
========================
- **Peralte inicial h₀ = L/7, con L entre ejes.** Regla de predimensionamiento del proyectista (chat de
  planta, 2026-11-09). No es norma: es un punto de partida, y la viga se verifica igual.
- **Ancho b = máx(ancho de columna, ln/20)** (V1). E.060 §21.12.3.2: «la menor dimensión transversal sea
  igual o mayor que el espacio libre entre columnas conectadas dividido por 20, pero no necesita ser mayor
  a 450 mm». La regla de partida decía b ≤ ancho de columna, y con vigas largas eso daba FAIL siempre.
- **d = h − recubrimiento − estribo − db/2** (V2). El recubrimiento y el estribo los declara el
  proyectista; la barra sale del armado, en una capa con la distancia libre de §7.6.1 («db, pero no menor
  de 25 mm»), y se itera porque la barra cambia d.
- **Crecer si no verifica** (V2): de h₀ en pasos hasta un tope. Se queda el primer peralte cuya viga no
  falla. Pasos y tope son SUPUESTOS de búsqueda, editables: no son criterio de diseño.

El armado en una capa es solo para estimar d. No es el detallado de la viga (`reinforcement/beam_layout.py`
verifica un armado declarado); si ninguna barra cabe en una capa, d no queda demostrado.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from pydantic import BaseModel, Field

from engine.codes.peru.rebar_catalog_peru import REBAR_CATALOG, RebarSize, rebar_by_designation

# E.060 §21.12.3.2: «pero no necesita ser mayor a 450 mm».
MAX_REQUIRED_WIDTH_M = 0.45
# E.060 §7.6.1: distancia libre mínima entre barras de una capa, «db, pero no menor de 25 mm».
MIN_CLEAR_SPACING_M = 0.025
DEPTH_RULE_DIVISOR = 7.0
WIDTH_RULE_DIVISOR = 20.0


def minimum_beam_width_m(clear_span_m: float, column_width_m: float, round_up_m: float = 0.05) -> float:
    """b = máx(ancho de columna, mín(ln/20, 450 mm)), redondeado hacia arriba (V1).

    El redondeo es constructivo y se declara: no rebaja nunca lo que pide la norma."""
    requerido = min(clear_span_m / WIDTH_RULE_DIVISOR, MAX_REQUIRED_WIDTH_M)
    b = max(column_width_m, requerido)
    if round_up_m > 0.0 and b > column_width_m + 1e-12:
        b = math.ceil(b / round_up_m - 1e-9) * round_up_m
    return round(b, 6)


def initial_depth_m(axis_distance_m: float) -> float:
    """h₀ = L/7, con L entre ejes: regla de predimensionamiento del proyectista."""
    return axis_distance_m / DEPTH_RULE_DIVISOR


class BeamDepthSearch(BaseModel):
    """Lo que declara el proyectista para buscar el peralte (V2)."""

    cover_mm: float = Field(..., gt=0, description="Recubrimiento al estribo, E.060 §7.7.1, declarado")
    stirrup_designation: str = Field(..., description='Estribo declarado, p. ej. 3/8"')
    step_m: float = Field(default=0.05, gt=0, description="SUPUESTO de búsqueda, editable")
    max_factor: float = Field(default=1.5, ge=1.0, description="Tope: h ≤ factor·h₀. SUPUESTO, editable")

    def depths(self, axis_distance_m: float) -> list[float]:
        """De h₀ (redondeado al paso, hacia arriba) al tope."""
        h0 = initial_depth_m(axis_distance_m)
        inicio = math.ceil(h0 / self.step_m - 1e-9) * self.step_m
        tope = self.max_factor * h0
        salida, h = [], inicio
        while h <= tope + 1e-9:
            salida.append(round(h, 6))
            h += self.step_m
        return salida or [round(inicio, 6)]


@dataclass(frozen=True)
class Layer:
    bar: RebarSize
    count: int

    @property
    def label(self) -> str:
        return f"{self.count} Ø{self.bar.designation}"


def one_layer(As_m2: float, b_m: float, cover_m: float, stirrup_m: float) -> Layer | None:
    """La barra más delgada del catálogo que da As en una capa con la distancia libre de §7.6.1.

    Al menos dos barras. None si ninguna cabe: entonces d no queda demostrado."""
    for barra in REBAR_CATALOG:
        db = barra.diameter_mm / 1000.0
        n = max(2, math.ceil(As_m2 / (barra.area_mm2 * 1e-6) - 1e-9))
        libre = (b_m - 2.0 * (cover_m + stirrup_m) - n * db) / (n - 1)
        if libre >= max(db, MIN_CLEAR_SPACING_M) - 1e-9:
            return Layer(barra, n)
    return None


def effective_depth_m(h_m: float, cover_m: float, stirrup_m: float, bar_mm: float) -> float:
    """d = h − recubrimiento − estribo − db/2 (V2)."""
    return h_m - cover_m - stirrup_m - bar_mm / 2000.0


def stirrup_m(search: BeamDepthSearch) -> float:
    return rebar_by_designation(search.stirrup_designation).diameter_mm / 1000.0
