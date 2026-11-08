"""Sección del elemento soportado desde la que se miden flexión, cortante y punzonamiento (Fase 13).

No confundir con `critical_section.py`, que es la GEOMETRÍA del perímetro de punzonamiento: este
módulo solo dice desde qué rectángulo se mide.

Decisiones del proyectista:
- D13-2 A (2026-11-05): el muro de albañilería lleva la sección crítica de flexión al punto
  medio entre su eje y su cara, y con ella la de cortante. Es una excepción declarada a P12-1
  («el tipo solo rotula»), que sigue valiendo para COLUMNA y PLACA (invariante I12-1).
- M1 A (2026-11-07): el punzonamiento también se mide desde esa sección. Es la lectura literal
  de §15.5.2, que no distingue entre una y dos direcciones.
- M3 B (2026-11-07): el acero superior (P12-16) y el desarrollo del refuerzo (§15.6.3) siguen
  midiéndose desde la CARA del muro. Este módulo NO se usa para ellos.

NORMA (docs/normativa/texto/e.060-concreto-armado-sencico.txt)
- §15.4.2, tabla: «En el punto medio entre el eje y la cara del muro de albañilería».
- §15.5.2: «La ubicación de la sección crítica para cortante de acuerdo con el Capítulo 11 debe
  medirse desde las secciones indicadas en 15.4.2.»

LECTURA (interpretación declarada). El «eje» de un muro es su línea media a lo largo, y la regla
mueve la sección en la dirección del ESPESOR: la sección crítica queda a t/4 del eje, a cada
lado, y equivale a un núcleo de espesor t/2 centrado en el eje del muro. A lo largo del muro, la
sección sigue en la cara del extremo: un muro de 3 m no lleva sus secciones 0,75 m hacia
adentro. El espesor es el lado MENOR del rectángulo; un muro de albañilería con los dos lados
iguales se rechaza al validar la entrada (`Column`), porque su espesor sería ambiguo.

Una sola implementación para todas las tipologías: la aislada y cada zapata de la conectada
(`depth_solver`), y la combinada (`combined_solver`).
"""

from __future__ import annotations

from dataclasses import dataclass

from engine.domain.column import Column
from engine.results.calculation_trace import CalculationTraceEntry
from engine.results.status import CheckStatus

MASONRY_WALL_SECTION_FACTOR = 0.5  # núcleo de espesor t/2: secciones a t/4 del eje


@dataclass(frozen=True)
class ElementSection:
    """Dimensiones del rectángulo desde cuyo borde se miden flexión, cortante y punzonamiento."""

    bx_m: float
    by_m: float
    shifted: bool  # True solo para el muro de albañilería

    def cantilevers(self, real_cantilevers: tuple[float, float], real_dim_m: float, along: str):
        """Voladizos medidos desde la sección crítica, a partir de los medidos desde la cara."""
        efectiva = self.bx_m if along == "X" else self.by_m
        extra = (real_dim_m - efectiva) / 2.0
        if extra == 0.0:
            return real_cantilevers
        return (real_cantilevers[0] + extra, real_cantilevers[1] + extra)


def element_section(column: Column) -> ElementSection:
    if column.element_type != "MURO_ALBANILERIA":
        return ElementSection(column.bx_m, column.by_m, shifted=False)
    if column.bx_m < column.by_m:
        return ElementSection(column.bx_m * MASONRY_WALL_SECTION_FACTOR, column.by_m, shifted=True)
    return ElementSection(column.bx_m, column.by_m * MASONRY_WALL_SECTION_FACTOR, shifted=True)


def element_section_trace_entry(
    column: Column, scope: str | None = None, entry_id: str = "element_section"
) -> CalculationTraceEntry | None:
    """Solo para el muro de albañilería: deja constancia de dónde se midieron las secciones."""
    sec = element_section(column)
    if not sec.shifted:
        return None
    espesor_x = column.bx_m < column.by_m
    t = column.bx_m if espesor_x else column.by_m
    return CalculationTraceEntry(
        id=entry_id,
        scope=scope,
        description="Sección crítica bajo el muro de albañilería (punto medio entre eje y cara)",
        equation_symbolic="sección a t/4 del eje del muro → núcleo de espesor t/2 en la dirección del espesor",
        equation_substituted=(
            f"t = {t:.3f} m en dirección {'X' if espesor_x else 'Y'} → núcleo de "
            f"{t * MASONRY_WALL_SECTION_FACTOR:.3f} m; a lo largo del muro, la cara del extremo "
            f"({column.by_m if espesor_x else column.bx_m:.3f} m)"
        ),
        result_value=t * MASONRY_WALL_SECTION_FACTOR,
        result_unit="m (espesor del núcleo)",
        hypotheses=[
            "D13-2 A: flexión en el punto medio entre el eje y la cara del muro de albañilería "
            "(E.060 §15.4.2) y cortante medido desde esa sección (§15.5.2).",
            "M1 A: el punzonamiento también se mide desde esa sección (lectura literal de §15.5.2).",
            "M3 B: el acero superior y el desarrollo del refuerzo se miden desde la CARA del muro.",
            "Lectura del programa: la regla actúa en la dirección del espesor (el lado menor); a lo "
            "largo del muro la sección queda en la cara del extremo.",
        ],
        code_name="E.060",
        code_reference="§15.4.2; §15.5.2",
        status=CheckStatus.INFO,
    )
