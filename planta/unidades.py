"""Proyecto v2 en otras unidades, y peticiones regeneradas desde los elementos (C2).

REESCRIBIR UNIDADES (pedido de la sesión principal para la pestaña Terreno)
    Mismo invariante que `POST /api/units/rewrite`: el valor FÍSICO no cambia. Cada número
    se convierte con `engine.units.unit_registry.convert_for_display` (factor exacto y las
    cifras significativas declaradas allí), y QUÉ campo es de qué magnitud lo dicen los
    mapas auditados de `api/unit_fields.py`: `PROJECT_UNIT_FIELDS` para el proyecto y el de
    cada tipología para la petición de cada grupo y para las plantillas.

    Se recorre el JSON tal como se guarda, no el modelo validado: así la petición de cada
    grupo sigue siendo LITERAL (sin la expansión de `combination_set`). Después las partes
    DERIVADAS de cada petición se vuelven a escribir desde los elementos ya convertidos:
    redondear por separado una distancia y las dos coordenadas de las que sale podría dejar
    una diferencia en la última cifra, y el proyecto la rechazaría por no casar.

REGENERAR (`regenerar_peticiones`)
    Tras editar elementos o el lote, la petición de cada grupo deja de casar: el proyecto
    la rechaza (una sola fuente de verdad). Regenerar escribe encima lo derivado y conserva
    lo que es del grupo. Es la operación que hace la interfaz después de cada edición.
"""

from __future__ import annotations

import copy
from typing import Any

from api.unit_fields import PROJECT_UNIT_FIELDS, UNIT_FIELDS
from engine.units.unit_registry import convert_for_display

_DTO_POR_TIPOLOGIA = {"aislada": "DesignRequest", "combinada": "CombinedDesignRequest",
                      "corrida": "StripDesignRequest",
                      "doble_lindero": "DoubleEdgeDesignRequest",
                      "grupo_zapatas": "FootingGroupDesignRequest",
                      "conectada": "ConnectedDesignRequest"}


def _aplicar_dict(obj: Any, segmentos: list[str], fn) -> None:
    if obj is None:
        return
    cabeza, resto = segmentos[0], segmentos[1:]
    if cabeza.endswith("[]"):
        lista = obj.get(cabeza[:-2]) if isinstance(obj, dict) else None
        for elemento in lista or []:
            _aplicar_dict(elemento, resto, fn)
        return
    if not isinstance(obj, dict) or cabeza not in obj:
        return
    if resto:
        _aplicar_dict(obj[cabeza], resto, fn)
    elif obj[cabeza] is not None:
        obj[cabeza] = fn(obj[cabeza])


def _convertir(datos: dict, mapa: dict[str, str], desde: dict, hasta: dict) -> None:
    for ruta, magnitud in mapa.items():
        a, b = desde.get(magnitud), hasta.get(magnitud)
        if a == b:
            continue
        _aplicar_dict(datos, ruta.split("."), lambda v, m=magnitud, a=a, b=b: convert_for_display(v, m, a, b))


def regenerar_peticiones(datos: dict) -> dict:
    """El proyecto (JSON) con la petición de cada grupo regenerada desde sus elementos."""
    from planta import derivacion
    from planta.modelo import Proyecto

    salida = copy.deepcopy(datos)
    grupos = salida.get("grupos") or []
    sin_grupos = Proyecto.model_validate({**salida, "grupos": []})
    for g in grupos:
        g["peticion"] = derivacion.peticion_efectiva(sin_grupos, g["tipologia"], g["miembros"], g.get("peticion") or {})
    return Proyecto.model_validate(salida).model_dump(mode="json")


def reescribir(datos: dict, unidades: dict) -> dict:
    """El proyecto (JSON v2) en las `unidades` pedidas. Devuelve un proyecto validado."""
    from planta.modelo import Proyecto, UnitsInput
    from planta.preliminares import actualizar_firmas_unidades

    Proyecto.model_validate(datos)                  # se reescribe solo un proyecto válido
    desde = UnitsInput.model_validate(datos.get("unidades") or {}).model_dump()
    hasta = UnitsInput.model_validate(unidades).model_dump()
    salida = copy.deepcopy(datos)
    _convertir(salida, PROJECT_UNIT_FIELDS, desde, hasta)
    salida["unidades"] = hasta
    for g in salida.get("grupos") or []:
        anterior = copy.deepcopy(g["peticion"])
        _convertir(g["peticion"], UNIT_FIELDS[_DTO_POR_TIPOLOGIA[g["tipologia"]]], desde, hasta)
        actualizar_firmas_unidades(anterior, g["peticion"])
        if "units" in g["peticion"]:
            g["peticion"]["units"] = hasta
    for tipologia, plantilla in (salida.get("plantillas") or {}).items():
        anterior = copy.deepcopy(plantilla)
        _convertir(plantilla, UNIT_FIELDS[_DTO_POR_TIPOLOGIA[tipologia]], desde, hasta)
        actualizar_firmas_unidades(anterior, plantilla)
        if "units" in plantilla:
            plantilla["units"] = hasta
    return regenerar_peticiones(salida)
