"""Armado ORIENTATIVO de la zapata combinada para el visor 3D.

DECISIÓN DEL PROYECTISTA (2026-10-22)
=====================================
El visor general debe mostrar el acero de la combinada «aun si no tiene la disposición
correcta», porque es solo una herramienta visual. Hasta entonces la escena no llevaba
barras: el motor diseña el acero de la combinada —cara inferior, cara superior y franjas
transversales bajo cada columna— pero NO resuelve la posición de cada barra.

Este módulo dibuja ese acero con una disposición convencional. Es PRESENTACIÓN:

- Cantidad, diámetro y recubrimiento salen íntegros del resultado
  (`FaceRebar.n_bars`, `diameter_mm`, `FaceDesign.cover_m`). Nada se recalcula.
- La POSICIÓN es convención de dibujo, no del cálculo:
    · barras repartidas uniformemente entre recubrimientos;
    · la parrilla longitudinal inferior, debajo de la transversal;
    · cada franja centrada en su columna y, si rebasa la zapata, corrida hacia dentro
      hasta caber; si es más ancha que la zapata, se estrecha a lo que cabe;
    · barras rectas de recubrimiento a recubrimiento, sin ganchos ni traslapes; en planta
      se toma el recubrimiento de la cara inferior, que es la que está contra el suelo.
- Fuera de las franjas se dibuja el mínimo de §15.10.4 que el motor diseña desde D-1c
  (2026-10-22), con sus barras repartidas en los huecos que dejan las franjas.

No es la propuesta física de `steel_detail.py` (orden de capas declarado, comprobación de
cabida, d propuesto): esa sigue siendo la única que se presenta como disposición.
Nada de esto entra en verificaciones, métricas, estados ni baselines.
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from engine.domain.combined_layout import CombinedFootingLayout
from engine.foundation.combined_solver import CombinedFootingResult
from engine.visualization.scene_dto import Vec3

COMBINED_VISUAL_REBAR_NOTE = (
    "Armado orientativo: cantidad y diámetro de barras son los del cálculo, pero su "
    "posición es una convención de dibujo (reparto uniforme, longitudinal inferior debajo, "
    "franjas centradas en su columna). No es plano de construcción; la propuesta física "
    "está en Acero."
)


class CombinedVisualBarDTO(BaseModel):
    """Una barra del armado orientativo, en el sistema de la escena combinada."""

    group: str = Field(..., description='"long_inf", "long_sup", "franja:<columna>" o "fuera_franjas"')
    index: int
    direction: str = Field(..., description='"X" o "Y": eje del proyecto a lo largo del cual corre')
    layer: str = Field(..., description='"inferior" o "superior"')
    designation: str
    diameter_m: float
    length_m: float
    start: Vec3
    end: Vec3


def _posiciones(n: int, centro: float, ancho_util: float) -> list[float]:
    """n posiciones uniformes en un tramo de ancho `ancho_util` centrado en `centro`."""
    if n <= 0:
        return []
    if n == 1 or ancho_util <= 0:
        return [centro]
    paso = ancho_util / (n - 1)
    return [centro - ancho_util / 2.0 + i * paso for i in range(n)]


def build_combined_visual_bars(
    layout: CombinedFootingLayout, r: CombinedFootingResult
) -> list[CombinedVisualBarDTO]:
    """Barras orientativas del resultado `r`. Origen en el centro de la base de la zapata."""
    eje = r.longitudinal_direction
    transversal = "Y" if eje == "X" else "X"
    largo = layout.longitudinal_length_m
    ancho = layout.transverse_width_m
    rec = r.bottom_face.cover_m

    def punto(s: float, t: float, z: float) -> Vec3:
        # s a lo largo de la dirección longitudinal, t a lo largo de la transversal.
        return Vec3(x=s, y=t, z=z) if eje == "X" else Vec3(x=t, y=s, z=z)

    barras: list[CombinedVisualBarDTO] = []
    inf = r.bottom_face.rebar
    db_inf = inf.diameter_mm / 1000.0 if inf else 0.0

    # Longitudinales: de extremo a extremo de la zapata, repartidas en el ancho.
    for grupo, cara in (("long_inf", r.bottom_face), ("long_sup", r.top_face)):
        if cara is None or cara.rebar is None:
            continue
        rb = cara.rebar
        db = rb.diameter_mm / 1000.0
        z = cara.cover_m + db / 2.0 if grupo == "long_inf" else r.h_m - cara.cover_m - db / 2.0
        # En planta, el recubrimiento es el de las caras laterales, contra el suelo: el
        # de la cara inferior. El de cada cara solo fija la cota de su capa.
        tramo = largo - 2.0 * rec
        for i, t in enumerate(_posiciones(rb.n_bars, 0.0, ancho - 2.0 * rec - db)):
            barras.append(CombinedVisualBarDTO(
                group=grupo, index=i, direction=eje,
                layer="inferior" if grupo == "long_inf" else "superior",
                designation=rb.bar_designation, diameter_m=db, length_m=tramo,
                start=punto(-tramo / 2.0, t, z), end=punto(tramo / 2.0, t, z),
            ))

    # Franjas transversales: bajo cada columna, encima de la longitudinal inferior.
    por_etiqueta = {c.label: c for c in layout.columns}
    disponible = largo - 2.0 * rec
    dibujadas: list[tuple[float, float]] = []
    for franja in r.transverse_strips:
        rb = franja.rebar
        col = por_etiqueta.get(franja.column_label)
        # En la corrida la franja es la del muro y ocupa toda la longitud: no hay columna.
        if rb is None or (col is None and franja.strip_width_m < largo - 1e-9):
            continue
        db = rb.diameter_mm / 1000.0
        z = rec + db_inf + db / 2.0
        tramo = ancho - 2.0 * rec
        ancho_franja = min(franja.strip_width_m, disponible)
        centro = 0.0 if col is None else (col.offset_x_m if eje == "X" else col.offset_y_m)
        limite = (disponible - ancho_franja) / 2.0
        centro = min(max(centro, -limite), limite)
        dibujadas.append((centro - ancho_franja / 2.0, centro + ancho_franja / 2.0))
        for i, s in enumerate(_posiciones(rb.n_bars, centro, ancho_franja - db)):
            barras.append(CombinedVisualBarDTO(
                group=f"franja:{franja.column_label}", index=i, direction=transversal,
                layer="inferior", designation=rb.bar_designation, diameter_m=db, length_m=tramo,
                start=punto(s, -tramo / 2.0, z), end=punto(s, tramo / 2.0, z),
            ))

    # Mínimo transversal fuera de las franjas (D-1c): sus barras, en los huecos que dejan
    # las franjas dibujadas, repartidas en proporción a la longitud de cada hueco.
    fuera = r.transverse_outside_strips
    if fuera is not None and fuera.rebar is not None:
        rb = fuera.rebar
        db = rb.diameter_mm / 1000.0
        z = rec + db_inf + db / 2.0
        tramo = ancho - 2.0 * rec
        huecos, cursor = [], -disponible / 2.0
        for a, b in sorted(dibujadas):
            if a > cursor:
                huecos.append((cursor, a))
            cursor = max(cursor, b)
        if cursor < disponible / 2.0:
            huecos.append((cursor, disponible / 2.0))
        total = sum(b - a for a, b in huecos)
        if total > 0.0:
            restantes, indice = rb.n_bars, 0
            for k, (a, b) in enumerate(huecos):
                n = restantes if k == len(huecos) - 1 else min(restantes, round(rb.n_bars * (b - a) / total))
                restantes -= n
                for j in range(n):
                    s_pos = a + (j + 0.5) * (b - a) / n
                    barras.append(CombinedVisualBarDTO(
                        group="fuera_franjas", index=indice, direction=transversal,
                        layer="inferior", designation=rb.bar_designation, diameter_m=db, length_m=tramo,
                        start=punto(s_pos, -tramo / 2.0, z), end=punto(s_pos, tramo / 2.0, z),
                    ))
                    indice += 1
    return barras
