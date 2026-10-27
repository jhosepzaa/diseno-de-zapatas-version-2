"""Orden de las alternativas aceptadas — ÚNICO criterio para las tres tipologías.

DECISIÓN DEL PROYECTISTA (2026-10-27)
=====================================
Se retiraron del motor los pesos de optimización (volumen, acero, dimensión máxima y
constructibilidad) y su puntuación ponderada. La preferencia de cada usuario la evaluará más
adelante el agente de proyecto (`docs/plan_integracion_interfaz_cima.md`, fase 9); el motor ya
no la pondera.

El motor ordena con un solo criterio físico, sin pesos:

    1. menor volumen de concreto;
    2. si empatan, menor masa de acero;
    3. si siguen empatadas, el identificador, para que el orden sea determinista.

La primera de la lista es la que la interfaz y la memoria presentan como «recomendada».
Ordenar NO aprueba: una alternativa NO VERIFICADA sigue siéndolo aunque sea la primera.

No es una función normativa: ninguna norma prescribe cómo elegir entre geometrías que cumplen.
"""

from __future__ import annotations

from typing import Any, Callable, Iterable, TypeVar

ORDER_CRITERION_NOTE = (
    "Alternativas ordenadas por menor volumen de concreto; si empatan, por menor masa de "
    "acero. Criterio del programa, no normativo, y sin pesos: ordenar no aprueba."
)

T = TypeVar("T")


def order_key(metrics: Any, alternative_id: str) -> tuple[float, float, str]:
    """Clave de orden: cualquier objeto con `concrete_volume_m3` y `steel_mass_kg` sirve, de
    modo que las tres tipologías comparten exactamente el mismo criterio."""
    return (metrics.concrete_volume_m3, metrics.steel_mass_kg, alternative_id)


def order_alternatives(
    items: Iterable[T], metrics_of: Callable[[T], Any], id_of: Callable[[T], str]
) -> list[T]:
    """Devuelve los elementos ordenados por `order_key`, sin modificarlos."""
    return sorted(items, key=lambda x: order_key(metrics_of(x), id_of(x)))
