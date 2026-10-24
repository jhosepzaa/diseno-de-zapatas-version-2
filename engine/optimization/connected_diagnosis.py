"""Diagnóstico de un barrido conectado SIN ternas aceptadas (2026-10-23, hallazgo E4).

QUÉ RESUELVE
============
Con la columna en el lindero, E.060 §15.6.2 exige desarrollar la tracción a cada lado de
la sección crítica, y hacia el lindero la barra solo cuenta con el ancho de la columna
menos el recubrimiento (`rebar_geometry.development_length_available`). Sin gancho
declarado, ninguna barra recta del catálogo suele caber, y el barrido entero se rechaza
con un titular que solo dice NO_CUMPLE. El gancho se declara y nunca se supone
(CLAUDE.md §13): el motor no puede ponerlo, pero sí puede decir que la salida está ahí.

QUÉ NO HACE
===========
- No cambia ningún estado, número, motivo estructurado ni texto de descarte: lee los
  textos de descarte ya emitidos (`depth_solver`) y redacta una nota.
- Solo se pronuncia si NO hay ternas aceptadas, la zapata de lindero no declara gancho en
  la dirección de la viga y ese desarrollo falla en al menos la mitad de los sistemas que
  se resolvieron enteros (`NO_CUMPLE`). Es un umbral de PRESENTACIÓN, no de ingeniería.
"""

from __future__ import annotations

import re

from engine.domain.connected_layout import ConnectedFootingLayout
from engine.optimization.connected_generator import ConnectedAlternativeSet, RejectionReason

DIAGNOSIS_MIN_SHARE = 0.5
"""Fracción mínima de sistemas NO_CUMPLE en que debe fallar el desarrollo para emitir la nota."""

_FALTAN = re.compile(r"faltan (\d+) mm")


def edge_development_diagnosis(
    alternatives: ConnectedAlternativeSet, layout: ConnectedFootingLayout
) -> str:
    """Nota para el titular, o cadena vacía si el diagnóstico no aplica."""
    if alternatives.accepted:
        return ""
    eje = layout.longitudinal_axis
    exterior = layout.exterior
    if getattr(exterior, f"hook_type_{eje.lower()}") != "ninguno":
        return ""

    etiqueta = f"[{exterior.label}]"
    sin_opcion = f"{etiqueta} Ninguna opción de armado en dirección {eje} puede desarrollarse"
    insuficiente = f"{etiqueta} Longitud de desarrollo insuficiente en dirección {eje}:"

    resueltos = [r for r in alternatives.rejected if r.reason is RejectionReason.NO_CUMPLE]
    afectados = [r for r in resueltos if sin_opcion in r.detail or insuficiente in r.detail]
    if not resueltos or len(afectados) < DIAGNOSIS_MIN_SHARE * len(resueltos):
        return ""

    deficits = [
        int(m.group(1))
        for r in afectados
        for parte in r.detail.split("; ")
        if parte.startswith(insuficiente) and (m := _FALTAN.search(parte))
    ]
    cercano = f" En el caso más cercano faltan {min(deficits)} mm." if deficits else ""
    return (
        f" Diagnóstico: en {len(afectados)} de {len(resueltos)} sistemas resueltos la zapata "
        f"de lindero {exterior.label} no logra desarrollar su acero en dirección {eje} "
        f"(E.060 §15.6.2, a cada lado de la sección crítica): hacia el lindero no hay "
        f"voladizo y la barra recta solo cuenta con el ancho de la columna menos el "
        f"recubrimiento.{cercano} {exterior.label} no declara gancho en dirección {eje} y el "
        f"programa no lo supone; si el detalle lo admite, declárelo en los datos de "
        f"{exterior.label}."
    )
