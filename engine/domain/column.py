"""Geometría de la columna que apoya sobre la zapata.

Solo rectangular/cuadrada en el MVP (columnas circulares quedan para una fase
posterior, ver limitaciones de la Fase 1). E.060 §15.3 permite, para columnas
circulares o de polígono regular, tratarlas como cuadradas de área equivalente al
ubicar secciones críticas -- eso ya deja la arquitectura preparada para ese caso
futuro sin cambiar el resto del motor.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

from engine.units.validators import COLUMN_DIM_RANGE_M, PlausibilityWarning, check_range

ColumnShape = Literal["rectangular", "cuadrada"]

# Fase 12 (P12-1 A, 2026-11-04): la placa rectangular es una columna alargada. La etiqueta
# solo cambia cómo se NOMBRA el elemento en la traza y la memoria; ninguna ecuación la lee
# (invariante I12-1: placa y columna de la misma sección dan el mismo resultado).
#
# Fase 13, D13-2 A (2026-11-05): MURO_ALBANILERIA SÍ cambia el cálculo. Excepción declarada a
# P12-1: la sección crítica va al punto medio entre el eje y la cara (E.060 §15.4.2), y la regla
# vive en `engine/foundation/element_section.py`.
#
# Fase 13, D13-6 A y S1 A (2026-11-07): APOYO_SIN_SECCION, la escalera. Es una CARGA puntual sin
# sección: entra al diagrama y a la resultante y lleva franja transversal de ancho sin sección,
# pero no punzona ni tiene refuerzo que anclar. Solo la admite la zapata combinada; bx = by = 0.
ElementType = Literal["COLUMNA", "PLACA", "MURO_ALBANILERIA", "APOYO_SIN_SECCION"]
SECTIONLESS_SUPPORT = "APOYO_SIN_SECCION"

# M2 A (2026-11-07): el muro de albañilería CONFINADA no tiene refuerzo vertical propio: está en
# las columnas de confinamiento (E.070 12.2), que se verifican como columnas. Se DECLARA con este
# valor; sin declarar nada, el anclaje queda NO VERIFICADO como en una columna.
VERTICAL_BAR_NONE = "SIN_REFUERZO"


class Column(BaseModel):
    shape: ColumnShape
    # ge=0 solo para el apoyo sin sección (D13-6); `_dimensiones_segun_tipo` exige > 0 a los demás.
    bx_m: float = Field(..., ge=0, description="Dimensión de columna en X [m]")
    by_m: float = Field(..., ge=0, description="Dimensión de columna en Y [m]")
    element_type: ElementType = Field(
        default="COLUMNA",
        description=(
            "COLUMNA o PLACA (muro de concreto): solo rotulan. MURO_ALBANILERIA cambia la sección "
            "crítica (E.060 §15.4.2, D13-2 A)."
        ),
    )
    # P12-5 A (2026-11-04): datos del refuerzo vertical del elemento, para verificar que el
    # peralte permite anclarlo (E.060 §15.7, segunda frase; §21.12.2.1). Opcionales: sin
    # ellos la verificación queda NO VERIFICADA, sin TBD (es un dato del proyecto).
    vertical_bar: str | None = Field(
        default=None,
        description="Designación de la barra vertical de mayor diámetro que ancla en la zapata, p. ej. 3/4\".",
    )
    vertical_bar_hooked: bool | None = Field(
        default=None,
        description="True si las barras verticales terminan en gancho estándar de 90° en la zapata.",
    )
    # L9 (2026-11-08): con la columna en tracción, el cuerpo libre local del punzonamiento va hacia
    # arriba y el motor no lo demuestra. El proyectista puede declarar que lo resuelve; sin declarar,
    # sigue NO VERIFICADO. Es una declaración, no un cálculo.
    tension_punching_declared: bool = Field(
        default=False,
        description="El proyectista resuelve el punzonamiento de este elemento cuando queda en tracción.",
    )

    @model_validator(mode="after")
    def _barra_del_catalogo(self) -> "Column":
        if self.vertical_bar == VERTICAL_BAR_NONE:
            if self.element_type != "MURO_ALBANILERIA":
                raise ValueError(
                    f"vertical_bar = {VERTICAL_BAR_NONE!r} solo se admite en un muro de albañilería "
                    "(M2 A): una columna o una placa siempre tienen refuerzo vertical."
                )
            return self
        if self.vertical_bar is not None:
            from engine.codes.peru.rebar_catalog_peru import rebar_by_designation

            rebar_by_designation(self.vertical_bar)
        return self

    @model_validator(mode="after")
    def _dimensiones_segun_tipo(self) -> "Column":
        if self.element_type == SECTIONLESS_SUPPORT:
            if self.bx_m != 0.0 or self.by_m != 0.0:
                raise ValueError("Un apoyo sin sección (D13-6) se declara con bx = by = 0.")
            if self.vertical_bar is not None or self.vertical_bar_hooked is not None:
                raise ValueError("Un apoyo sin sección no tiene barra vertical que declarar.")
        elif self.bx_m <= 0.0 or self.by_m <= 0.0:
            raise ValueError(
                f"bx y by deben ser mayores que cero (recibido {self.bx_m} × {self.by_m} m)."
            )
        return self

    @model_validator(mode="after")
    def _muro_con_espesor(self) -> "Column":
        # El espesor del muro es su lado MENOR; con los dos iguales sería ambiguo en qué
        # dirección actúa la regla de §15.4.2 (element_section.py).
        if self.element_type == "MURO_ALBANILERIA" and abs(self.bx_m - self.by_m) <= 1e-9:
            raise ValueError(
                "Un muro de albañilería necesita un espesor menor que su longitud: bx y by no "
                f"pueden ser iguales (recibido {self.bx_m} × {self.by_m} m)."
            )
        return self

    @property
    def element_label(self) -> str:
        return {
            "PLACA": "placa", "MURO_ALBANILERIA": "muro de albañilería",
            SECTIONLESS_SUPPORT: "apoyo sin sección",
        }.get(self.element_type, "columna")

    @model_validator(mode="after")
    def _cuadrada_consistente(self) -> "Column":
        if self.shape == "cuadrada" and abs(self.bx_m - self.by_m) > 1e-9:
            raise ValueError(
                f"shape='cuadrada' requiere bx_m == by_m (recibido bx={self.bx_m}, by={self.by_m})."
            )
        return self

    def plausibility_warnings(self) -> list[PlausibilityWarning]:
        warnings = []
        lo, hi = COLUMN_DIM_RANGE_M
        if self.element_type == SECTIONLESS_SUPPORT:
            return warnings
        for name, value in (("bx_m", self.bx_m), ("by_m", self.by_m)):
            # Una placa es larga por definición: solo se mira el mínimo.
            largo = self.element_type in ("PLACA", "MURO_ALBANILERIA")
            w = check_range(name, value, lo, float("inf") if largo else hi, "m")
            if w:
                warnings.append(w)
        return warnings
