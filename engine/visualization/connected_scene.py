"""ConnectedSceneDTO — contrato entre el motor y la vista del sistema conectado (Fase 4G).

Misma regla que `scene_dto.py`: la visualización muestra datos ya calculados y NUNCA los
recalcula. Todas las posiciones se resuelven aquí, del lado del motor, a partir de las
huellas que el propio solver usó (`ConnectedFootingLayout.footprints`) y del resultado
de la estática. Este módulo no contiene ninguna ecuación de ingeniería.

SISTEMA DE COORDENADAS (metros), el MISMO del reparto del par:
    X  a lo largo de la viga (coordenada `s`), origen en el LINDERO, positivo hacia el
       interior
    Y  transversal, centrado en la línea de ejes de las dos columnas
    Z  vertical hacia arriba, origen en la base de las zapatas

Con la viga declarada sobre el eje Y del proyecto, X de la escena sigue siendo la
dirección de la viga: la escena se dibuja en el sistema local del problema, y las
dimensiones B y L se asignan con la misma regla que usa el solver.

LO QUE NO SE DIBUJA, Y SE DECLARA
=================================
- El armado de las dos ZAPATAS se dibuja desde el 2026-10-23 (`bars`): es la parrilla que
  el motor resolvió para cada zapata (`FootingRebarGeometry`), colocada con la MISMA función
  que la zapata aislada (`scene_dto._bars_for_layer`) y llevada al sistema local de la viga.
- El de la VIGA es ORIENTATIVO (decisión del proyectista, 2026-10-23): el motor da las
  áreas de acero, no la disposición. Se dibujan barras de 3/4" —diámetro convencional de
  dibujo—, n = ⌈As / A_barra⌉ en cada cara, rectas entre los ejes de las columnas, a la cota
  del peralte efectivo declarado y sin estribos (`BEAM_VISUAL_REBAR_NOTE`).
- La cota vertical de la viga respecto de las zapatas: el motor no la calcula. La viga se
  apoya en la base común por convención de dibujo, no por un dato de diseño.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from engine.domain.connected_layout import ConnectedFootingLayout
from engine.optimization.connected_generator import ConnectedAlternative
from engine.reports.connected_report import alternative_label
from engine.results.status import CheckStatus
from engine.visualization.scene_dto import (
    COLUMN_STUB_HEIGHT_M,
    BarDTO,
    BoxDTO,
    DimensionDTO,
    Vec3,
    _bars_for_layer,
)

CONNECTED_SCOPE_NOTE = (
    "Esquema del sistema conectado dibujado con las huellas y distancias que usó el "
    "cálculo. Las barras de las zapatas son las que resolvió el motor; el armado de la viga "
    "no se dibuja (el motor da sus áreas, no la disposición). La posición vertical de la "
    "viga respecto de las zapatas es una convención de dibujo: el motor no la calcula."
)


BEAM_VISUAL_BAR = '3/4"'
BEAM_VISUAL_REBAR_NOTE = (
    "Armado de la viga orientativo: el cálculo da las áreas de acero superior e inferior, no "
    "la disposición. Se dibujan barras de 3/4\" (convención de dibujo), tantas como cubren "
    "cada área, rectas entre los ejes de las columnas y sin estribos. Las parrillas de las "
    "zapatas sí son las del cálculo. No es plano de construcción."
)


class ConnectedBarDTO(BarDTO):
    """Una barra del sistema conectado, en el sistema local de la viga."""

    element: str = Field(..., description='"exterior", "interior" o "viga"')
    orientative: bool = Field(default=False, description="True en la viga: posición y diámetro de dibujo")


def _beam_bars(layout, alternative, x_ext: float, x_int: float) -> list[ConnectedBarDTO]:
    """Barras orientativas de la viga (2026-10-23): 3/4\", n = ⌈As/A_barra⌉ por cara."""
    import math

    from engine.codes.peru.rebar_catalog_peru import rebar_by_designation

    viga = getattr(alternative.result, "beam", None)
    if viga is None:
        return []
    barra = rebar_by_designation(BEAM_VISUAL_BAR)
    db = barra.diameter_mm / 1000.0
    area = barra.area_mm2 * 1e-6
    b, h, d = layout.beam.b_m, layout.beam.h_m, layout.beam.d_m
    recubrimiento_eje = max(h - d, db / 2.0)   # del borde al eje de la barra, el del cálculo
    largo = x_int - x_ext
    barras: list[ConnectedBarDTO] = []
    for capa, As, z in (("superior", viga.As_negative_m2, d), ("inferior", viga.As_positive_m2, h - d)):
        n = math.ceil(As / area - 1e-9) if As > 0 else 0
        if n <= 0:
            continue
        util = b - 2.0 * recubrimiento_eje
        ys = [0.0] if n == 1 or util <= 0 else [-util / 2.0 + i * util / (n - 1) for i in range(n)]
        for i, y in enumerate(ys):
            barras.append(ConnectedBarDTO(
                index=i, direction="X", layer=capa, diameter_m=db, length_m=largo,
                start=Vec3(x=x_ext, y=y, z=z), end=Vec3(x=x_int, y=y, z=z),
                has_hook=False, hook_type="ninguno", element="viga", orientative=True,
            ))
    return barras


def _footing_bars(candidate, centro_x: float, viga_sobre_y: bool, cual: str) -> list[ConnectedBarDTO]:
    """La parrilla del motor, del sistema de la zapata (X a lo largo de B) al de la viga."""
    g = getattr(candidate, "rebar_geometry", None)
    if g is None:
        return []
    barras = []
    for layer in (g.layer_x, g.layer_y):
        for b in _bars_for_layer(layer, candidate.B_m, candidate.L_m):
            def a_viga(v: Vec3) -> Vec3:
                return Vec3(x=centro_x + (v.y if viga_sobre_y else v.x),
                            y=(v.x if viga_sobre_y else v.y), z=v.z)
            barras.append(ConnectedBarDTO(**{**b.model_dump(), "start": a_viga(b.start),
                                             "end": a_viga(b.end)}, element=cual))
    return barras


class ConnectedSceneDTO(BaseModel):
    """Todo lo necesario para dibujar el sistema. Nada más, nada calculable."""

    alternative_id: str
    status: CheckStatus = Field(..., description="Estado real. El visor no lo presenta como PASS.")
    status_label: str = Field(..., description="Rótulo del vocabulario cerrado, del motor")
    open_tbds: list[str] = Field(default_factory=list)
    longitudinal_axis: str

    exterior_footing: BoxDTO
    interior_footing: BoxDTO
    beam: BoxDTO
    exterior_column: BoxDTO
    interior_column: BoxDTO

    property_line_x_m: float = 0.0
    exterior_column_axis_x_m: float
    interior_column_axis_x_m: float
    free_span_start_x_m: float
    free_span_end_x_m: float
    system_length_m: float

    dimensions: list[DimensionDTO]
    scope_note: str = CONNECTED_SCOPE_NOTE
    bars: list[ConnectedBarDTO] = Field(
        default_factory=list,
        description="2026-10-23: parrillas de las zapatas (del cálculo) y viga orientativa",
    )
    bars_note: str = BEAM_VISUAL_REBAR_NOTE


def _box(x0: float, x1: float, width: float, z0: float, height: float) -> BoxDTO:
    return BoxDTO(
        center=Vec3(x=(x0 + x1) / 2.0, y=0.0, z=z0 + height / 2.0),
        size=Vec3(x=x1 - x0, y=width, z=height),
    )


def build_connected_scene(
    layout: ConnectedFootingLayout, alternative: ConnectedAlternative
) -> ConnectedSceneDTO:
    """Ensambla la escena a partir de la geometría y del resultado ya calculados."""
    g = alternative.geometry
    fp = layout.footprints(
        g.exterior_B_m, g.exterior_L_m, g.exterior_h_m,
        g.interior_B_m, g.interior_L_m, g.interior_h_m,
    )
    fe, fi = fp.exterior, fp.interior
    eje_x = layout.longitudinal_axis == "X"

    def a_lo_largo(col) -> tuple[float, float]:
        """(dimensión a lo largo de la viga, dimensión transversal) de una columna."""
        return (col.bx_m, col.by_m) if eje_x else (col.by_m, col.bx_m)

    a = layout.exterior.anchor.axis_distance_to_column_center_m(layout.exterior.column)
    x_int = a + layout.axis_distance_m
    ce_s, ce_t = a_lo_largo(layout.exterior.column)
    ci_s, ci_t = a_lo_largo(layout.interior.column)

    def columna(x: float, s: float, t: float, h: float) -> BoxDTO:
        return BoxDTO(
            center=Vec3(x=x, y=0.0, z=h + COLUMN_STUB_HEIGHT_M / 2.0),
            size=Vec3(x=s, y=t, z=COLUMN_STUB_HEIGHT_M),
        )

    off = 0.40
    y_cota = -max(fe.width_m, fi.width_m) / 2.0 - off
    dims = [
        DimensionDTO(id="L1", label=f"zapata de lindero = {fe.length_m:.2f} m", plane="XY",
                     start=Vec3(x=fe.start_m, y=y_cota, z=0.0), end=Vec3(x=fe.end_m, y=y_cota, z=0.0)),
        DimensionDTO(id="S", label=f"entre ejes = {layout.axis_distance_m:.2f} m", plane="XY",
                     start=Vec3(x=a, y=y_cota - off, z=0.0), end=Vec3(x=x_int, y=y_cota - off, z=0.0)),
        DimensionDTO(id="vano", label=f"vano libre = {fi.start_m - fe.end_m:.2f} m", plane="XY",
                     start=Vec3(x=fe.end_m, y=y_cota, z=0.0), end=Vec3(x=fi.start_m, y=y_cota, z=0.0)),
        DimensionDTO(id="L2", label=f"zapata interior = {fi.length_m:.2f} m", plane="XY",
                     start=Vec3(x=fi.start_m, y=y_cota, z=0.0), end=Vec3(x=fi.end_m, y=y_cota, z=0.0)),
        DimensionDTO(id="B1", label=f"{fe.width_m:.2f} m", plane="XY",
                     start=Vec3(x=fe.start_m - off, y=-fe.width_m / 2, z=0.0),
                     end=Vec3(x=fe.start_m - off, y=fe.width_m / 2, z=0.0)),
        DimensionDTO(id="B2", label=f"{fi.width_m:.2f} m", plane="XY",
                     start=Vec3(x=fi.end_m + off, y=-fi.width_m / 2, z=0.0),
                     end=Vec3(x=fi.end_m + off, y=fi.width_m / 2, z=0.0)),
    ]

    return ConnectedSceneDTO(
        alternative_id=alternative.id,
        status=alternative.overall_status,
        status_label=alternative_label(alternative),
        open_tbds=list(alternative.open_tbds),
        longitudinal_axis=layout.longitudinal_axis,
        exterior_footing=_box(fe.start_m, fe.end_m, fe.width_m, 0.0, fe.h_m),
        interior_footing=_box(fi.start_m, fi.end_m, fi.width_m, 0.0, fi.h_m),
        beam=_box(fe.end_m, fi.start_m, layout.beam.b_m, 0.0, layout.beam.h_m),
        exterior_column=columna(a, ce_s, ce_t, fe.h_m),
        interior_column=columna(x_int, ci_s, ci_t, fi.h_m),
        exterior_column_axis_x_m=a,
        interior_column_axis_x_m=x_int,
        free_span_start_x_m=fe.end_m,
        free_span_end_x_m=fi.start_m,
        system_length_m=fi.end_m - fe.start_m,
        dimensions=dims,
        bars=(
            _footing_bars(alternative.result.exterior, (fe.start_m + fe.end_m) / 2.0, not eje_x, "exterior")
            + _footing_bars(alternative.result.interior, (fi.start_m + fi.end_m) / 2.0, not eje_x, "interior")
            + _beam_bars(layout, alternative, a, x_int)
        ),
    )
