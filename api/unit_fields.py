"""Qué campo de cada petición está expresado en qué magnitud.

POR QUÉ EXISTE ESTE MAPA
El usuario elige las unidades en que quiere escribir y leer sus datos. Cuando las
cambia, los números que ya escribió tienen que convertirse: 21 MPa pasan a 214,14
kgf/cm², y el valor FÍSICO no cambia. Para eso hay que saber qué campo es una
fuerza, cuál una longitud y cuál no tiene unidad.

Ese conocimiento estaba disperso en `api/mapping.py` y `api/server.py`, en cada
llamada a `length_to_m(...)`. Aquí queda enumerado en un solo sitio y, sobre todo,
queda AUDITADO: `tests/test_api_unit_fields.py` comprueba que todo campo numérico
de cada petición está o bien en el mapa de magnitudes, o bien en la lista de
exentos con su motivo escrito. Un campo nuevo que nadie clasifique rompe el test,
en vez de convertirse en silencio o quedarse sin convertir.

NO DECIDE NADA DE INGENIERÍA: solo dice en qué unidad viene un número. La tabla de
equivalencias sigue siendo única y vive en `engine/units/unit_registry.py`.
"""

from __future__ import annotations

import copy
import typing
from typing import Any

from pydantic import BaseModel

from engine.units.unit_registry import SI_UNITS, convert_for_display

# Cargas de una columna, en los dos modos de entrada (§9 de CLAUDE.md).
_CARGAS = {
    "P_kN": "force",
    "Mx_kNm": "moment",
    "My_kNm": "moment",
    "Hx_kN": "force",
    "Hy_kN": "force",
}


def _con_prefijo(prefijo: str, campos: dict[str, str]) -> dict[str, str]:
    return {f"{prefijo}.{k}": v for k, v in campos.items()}


def _bloque_cargas(prefijo: str) -> dict[str, str]:
    """Combinaciones directas y casos sin factorizar cuelgan del mismo sitio."""
    return {
        **_con_prefijo(f"{prefijo}combinations[]", _CARGAS),
        **_con_prefijo(f"{prefijo}load_cases[]", _CARGAS),
    }


_MATERIALES = {
    "materials.fc_MPa": "strength",
    "materials.fy_MPa": "strength",
    "materials.concrete_unit_weight_kNm3": "unit_weight",
}

_SUELO = {
    "soil.qadm_kPa": "pressure",
    "soil.gamma_kNm3": "unit_weight",
    "soil.Df_m": "length",
    "soil.cohesion_kPa": "pressure",
    "soil.surcharge_kPa": "pressure",
}


# --- Mapa de magnitudes por petición -------------------------------------------

UNIT_FIELDS: dict[str, dict[str, str]] = {
    "DesignRequest": {
        "column.bx_m": "length",
        "column.by_m": "length",
        "column.offset_x_m": "length",
        "column.offset_y_m": "length",
        **_MATERIALES,
        **_SUELO,
        "search.B_min_m": "length",
        "search.B_max_m": "length",
        "search.B_step_m": "length",
        "search.L_min_m": "length",
        "search.L_max_m": "length",
        "search.L_step_m": "length",
        "search.h_min_m": "length",
        "search.h_max_m": "length",
        "search.h_step_m": "length",
        # M7 (2026-11-23): separación de la parrilla declarada.
        "search.declared_rebar_x.spacing_m": "length",
        "search.declared_rebar_y.spacing_m": "length",
        **_bloque_cargas(""),
    },
    "CombinedDesignRequest": {
        "columns[].bx_m": "length",
        "columns[].by_m": "length",
        "columns[].distance_from_first_m": "length",
        "columns[].transverse_offset_m": "length",
        **_bloque_cargas("columns[]."),
        **_MATERIALES,
        **_SUELO,
        "search.length_min_m": "length",
        # M7 (2026-11-23): separaciones del armado declarado.
        "search.declared_bottom_longitudinal.spacing_m": "length",
        "search.declared_top_longitudinal.spacing_m": "length",
        "search.declared_transverse.spacing_m": "length",
        # M3 (2026-11-23): rangos de la sección T.
        "search.tee.web_width_min_m": "length",
        "search.tee.web_width_max_m": "length",
        "search.tee.web_width_step_m": "length",
        "search.tee.flange_min_m": "length",
        "search.tee.flange_max_m": "length",
        "search.tee.flange_step_m": "length",
        # M4 (2026-11-23): coeficiente de balasto, fuerza por volumen como el peso unitario.
        "search.winkler.k_s_kNm3": "unit_weight",
        "search.length_max_m": "length",
        "search.length_step_m": "length",
        "search.width_min_m": "length",
        "search.width_max_m": "length",
        "search.width_step_m": "length",
        "search.h_min_m": "length",
        "search.h_max_m": "length",
        "search.h_step_m": "length",
        "search.first_column_edge_distance_m": "length",
        "site_limits.start_clearance_m": "length",
        "site_limits.end_clearance_m": "length",
        "site_limits.side_neg_clearance_m": "length",
        "site_limits.side_pos_clearance_m": "length",
    },
    "ConnectedDesignRequest": {
        "exterior.bx_m": "length",
        "exterior.by_m": "length",
        **_bloque_cargas("exterior."),
        "interior.bx_m": "length",
        "interior.by_m": "length",
        **_bloque_cargas("interior."),
        "anchor.face_clearance_m": "length",
        "interior_anchor.face_clearance_m": "length",
        "beam.b_m": "length",
        "beam.h_m": "length",
        "beam.d_m": "length",
        "beam.soffit_above_base_m": "length",
        "beam.concrete_unit_weight_kNm3": "unit_weight",
        "axis_distance_m": "length",
        **_MATERIALES,
        **_SUELO,
        "search.ext_long_min_m": "length",
        "search.ext_long_max_m": "length",
        "search.ext_long_step_m": "length",
        "search.ext_transv_min_m": "length",
        "search.ext_transv_max_m": "length",
        "search.ext_transv_step_m": "length",
        "search.int_long_min_m": "length",
        "search.int_long_max_m": "length",
        "search.int_long_step_m": "length",
        "search.int_transv_min_m": "length",
        "search.int_transv_max_m": "length",
        "search.int_transv_step_m": "length",
        "search.h_min_m": "length",
        "search.h_max_m": "length",
        "search.h_step_m": "length",
        "site_limits.start_clearance_m": "length",
        "site_limits.end_clearance_m": "length",
        "site_limits.side_neg_clearance_m": "length",
        "site_limits.side_pos_clearance_m": "length",
    },
    "BeamDesignRequest": {
        "b_m": "length",
        "h_m": "length",
        "d_m": "length",
        "clear_span_m": "length",
        "Mu_negative_kNm": "moment",
        "Mu_positive_kNm": "moment",
        "Vu_kN": "force",
        "sum_Pu_kN": "force",
        "fyt_MPa": "strength",
        **_MATERIALES,
        **_SUELO,
    },
}


UNIT_FIELDS["StripDesignRequest"] = {
    **UNIT_FIELDS["CombinedDesignRequest"], "strip.wall_thickness_m": "length",
}


def _linea_doble(prefijo: str) -> dict[str, str]:
    return {
        f"{prefijo}.edge_clearance_m": "length",
        f"{prefijo}.columns[].bx_m": "length",
        f"{prefijo}.columns[].by_m": "length",
        f"{prefijo}.columns[].distance_from_first_m": "length",
        f"{prefijo}.columns[].transverse_offset_m": "length",
        **_bloque_cargas(f"{prefijo}.columns[]."),
        f"{prefijo}.strip.wall_thickness_m": "length",
    }


UNIT_FIELDS["DoubleEdgeDesignRequest"] = {
    **_linea_doble("line_a"),
    **_linea_doble("line_b"),
    "beams[].axis_distance_m": "length",
    "beams[].via_distance_m": "length",
    "beams[].depth_search.step_m": "length",
    "far_lines[].columns[].bx_m": "length",
    "far_lines[].columns[].by_m": "length",
    "far_lines[].columns[].distance_from_first_m": "length",
    "far_lines[].columns[].transverse_offset_m": "length",
    **_bloque_cargas("far_lines[].columns[]."),
    "far_lines[].start_clearance_m": "length",
    "far_lines[].width_min_m": "length",
    "far_lines[].width_max_m": "length",
    "far_lines[].width_step_m": "length",
    "far_lines[].h_min_m": "length",
    "far_lines[].h_max_m": "length",
    "far_lines[].h_step_m": "length",
    "beams[].crossings[].s_m": "length",
    "beams[].crossings[].t_m": "length",
    "beams[].crossings[].size_along_m": "length",
    "beams[].crossings[].size_across_m": "length",
    "beams[].far_footing.bx_m": "length",
    "beams[].far_footing.by_m": "length",
    "beams[].far_footing.B_m": "length",
    "beams[].far_footing.L_m": "length",
    "beams[].far_footing.h_m": "length",
    **_bloque_cargas("beams[].far_footing."),
    "beams[].beam.b_m": "length",
    "beams[].beam.h_m": "length",
    "beams[].beam.d_m": "length",
    "beams[].beam.soffit_above_base_m": "length",
    "beams[].beam.concrete_unit_weight_kNm3": "unit_weight",
    **_MATERIALES,
    **_SUELO,
    "search.width_step_m": "length",
    "search.h_min_m": "length",
    "search.h_max_m": "length",
    "search.h_step_m": "length",
    "search.far_side_min_m": "length",
    "search.far_side_max_m": "length",
    "search.far_side_step_m": "length",
    "search.far_h_min_m": "length",
    "search.far_h_max_m": "length",
    "search.far_h_step_m": "length",
}


UNIT_FIELDS["FootingAxisDesignRequest"] = {
    "footings[].bx_m": "length",
    "footings[].by_m": "length",
    "footings[].along_m": "length",
    "footings[].across_m": "length",
    "footings[].edge_clearance_m": "length",
    "footings[].transverse_clearance_m": "length",
    "footings[].B_m": "length",
    "footings[].L_m": "length",
    "footings[].h_m": "length",
    **_bloque_cargas("footings[]."),
    "beam.b_m": "length",
    "beam.h_m": "length",
    "beam.d_m": "length",
    "beam.soffit_above_base_m": "length",
    "beam.concrete_unit_weight_kNm3": "unit_weight",
    **_MATERIALES,
    **_SUELO,
    "search.side_min_m": "length",
    "search.side_max_m": "length",
    "search.side_step_m": "length",
    "search.h_min_m": "length",
    "search.h_max_m": "length",
    "search.h_step_m": "length",
}


UNIT_FIELDS["FootingGroupDesignRequest"] = {
    "footings[].bx_m": "length",
    "footings[].by_m": "length",
    "footings[].x_m": "length",
    "footings[].y_m": "length",
    "footings[].clearance_x_m": "length",
    "footings[].clearance_y_m": "length",
    "footings[].inner_elements[].x_m": "length",
    "footings[].inner_elements[].y_m": "length",
    "footings[].inner_elements[].bx_m": "length",
    "footings[].inner_elements[].by_m": "length",
    "beams[].a_x_m": "length",
    "beams[].a_y_m": "length",
    "beams[].b_x_m": "length",
    "beams[].b_y_m": "length",
    "lot_x_min_m": "length",
    "lot_x_max_m": "length",
    "lot_y_min_m": "length",
    "lot_y_max_m": "length",
    "extra_loads[].x_m": "length",
    "extra_loads[].y_m": "length",
    **_bloque_cargas("extra_loads[]."),
    "search.beam_h_step_m": "length",
    "search.beam_h_max_m": "length",
    "search.beam_b_step_m": "length",
    "search.beam_b_max_m": "length",
    "search.beam_h_min_m": "length",
    "footings[].B_m": "length",
    "footings[].L_m": "length",
    "footings[].h_m": "length",
    **_bloque_cargas("footings[]."),
    "beam.b_m": "length",
    "beam.h_m": "length",
    "beam.d_m": "length",
    "beam.soffit_above_base_m": "length",
    "beam.concrete_unit_weight_kNm3": "unit_weight",
    "beams[].beam.b_m": "length",
    "beams[].beam.h_m": "length",
    "beams[].beam.d_m": "length",
    "beams[].beam.soffit_above_base_m": "length",
    "beams[].beam.concrete_unit_weight_kNm3": "unit_weight",
    **_MATERIALES,
    **_SUELO,
    "search.side_min_m": "length",
    "search.side_max_m": "length",
    "search.side_step_m": "length",
    "search.h_min_m": "length",
    "search.h_max_m": "length",
    "search.h_step_m": "length",
}


UNIT_FIELDS["PlainStripDesignRequest"] = {
    "start_m": "length",
    "end_m": "length",
    "across_m": "length",
    "wall_thickness_m": "length",
    "nodes[].along_m": "length",
    **_bloque_cargas("nodes[]."),
    "plain_concrete.fc_design_MPa": "strength",
    "plain_concrete.fc_matrix_MPa": "strength",
    "plain_concrete.unit_weight_kNm3": "unit_weight",
    **_SUELO,
    "B_m": "length",
    "h_m": "length",
    "search.B_min_m": "length",
    "search.B_max_m": "length",
    "search.B_step_m": "length",
    "search.h_min_m": "length",
    "search.h_max_m": "length",
    "search.h_step_m": "length",
}


# --- Campos numéricos que NO se convierten, y por qué ---------------------------
# Cada motivo se comprueba contra el código: o el campo es adimensional, o su
# unidad es FIJA y no depende de lo que el usuario elija en los desplegables.

_ADIMENSIONALES_SUELO = {
    "soil.mu_friction_soil_concrete": "coeficiente de fricción, adimensional (E.020 art. 22.2)",
    "soil.FS_sliding_required": "factor de seguridad, adimensional",
    "soil.FS_overturning_required": "factor de seguridad, adimensional",
    "soil.FS_overturning_seismic_required": "factor de seguridad, adimensional",
}
# Los pesos de optimización (`weights.*`) se retiraron el 2026-10-27.

EXEMPT_FIELDS: dict[str, dict[str, str]] = {
    "DesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "search.max_LB_ratio": "cociente de dos longitudes, adimensional",
        "search.cover_override_mm": "recubrimiento SIEMPRE en mm (E.060 §7.7); no pasa por units.length",
        "search.top_cover.explicit_mm": "recubrimiento superior SIEMPRE en mm (E.060 §7.7.1 b), P12-18",
        "search.self_weight_dead_load_factor": "factor de carga muerta del peso propio en modo directo, adimensional (P12-15)",
        "top_n": "número de alternativas a devolver",
        "combination_definitions[].factors": "factores de combinación declarados por el usuario, adimensionales (E.060 §9.2)",
    },
    "CombinedDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "search.tee.stirrup_legs": "número de ramas del estribo del alma (M3)",
        "top_cover.explicit_mm": "recubrimiento superior SIEMPRE en mm (E.060 §7.7.1)",
        "search.self_weight_dead_load_factor": "factor de carga muerta del peso propio en modo directo, adimensional (P12-15)",
        "top_n": "número de alternativas a devolver",
        "combination_definitions[].factors": "factores de combinación, adimensionales",
    },
    "StripDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "search.tee.stirrup_legs": "número de ramas del estribo del alma (M3)",
        "top_cover.explicit_mm": "recubrimiento superior SIEMPRE en mm (E.060 §7.7.1)",
        "search.self_weight_dead_load_factor": "factor de carga muerta del peso propio en modo directo, adimensional (P12-15)",
        "top_n": "número de alternativas a devolver",
        "combination_definitions[].factors": "factores de combinación, adimensionales",
    },
    "ConnectedDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "beam.self_weight_dead_load_factor": "factor de carga muerta declarado por el proyectista, adimensional (TBD-C13)",
        "search.max_systems": "tope de sistemas evaluados, un conteo",
        "top_n": "número de alternativas a devolver",
        "combination_definitions[].factors": "factores de combinación, adimensionales",
    },
    "DoubleEdgeDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "top_cover.explicit_mm": "recubrimiento superior SIEMPRE en mm (E.060 §7.7.1)",
        "search.self_weight_dead_load_factor": "factor de carga muerta del peso propio en modo directo, adimensional (P12-15)",
        "search.max_systems": "tope de sistemas evaluados, un conteo",
        "beams[].beam.self_weight_dead_load_factor": "factor de carga muerta declarado por el proyectista, adimensional (TBD-C13)",
        "beams[].depth_search.cover.explicit_mm": "recubrimiento SIEMPRE en mm (E.060 §7.7.1)",
        "beams[].depth_search.max_factor": "cociente del tope de búsqueda sobre h₀, adimensional",
        "top_n": "número de alternativas a devolver",
        "combination_definitions[].factors": "factores de combinación, adimensionales",
    },
    "FootingAxisDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "top_cover.explicit_mm": "recubrimiento superior SIEMPRE en mm (E.060 §7.7.1)",
        "search.cover_override_mm": "recubrimiento SIEMPRE en mm (E.060 §7.7); no pasa por units.length",
        "search.self_weight_dead_load_factor": "factor de carga muerta del peso propio en modo directo, adimensional (P12-15)",
        "search.max_iterations": "tope de iteraciones de la búsqueda, un conteo",
        "beam.self_weight_dead_load_factor": "factor de carga muerta declarado por el proyectista, adimensional (TBD-C13)",
        "combination_definitions[].factors": "factores de combinación, adimensionales",
    },
    "FootingGroupDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "top_cover.explicit_mm": "recubrimiento superior SIEMPRE en mm (E.060 §7.7.1)",
        "search.cover_override_mm": "recubrimiento SIEMPRE en mm (E.060 §7.7); no pasa por units.length",
        "search.self_weight_dead_load_factor": "factor de carga muerta del peso propio en modo directo, adimensional (P12-15)",
        "search.max_iterations": "tope de iteraciones de la búsqueda, un conteo",
        "beam.self_weight_dead_load_factor": "factor de carga muerta declarado por el proyectista, adimensional (TBD-C13)",
        "beams[].beam.self_weight_dead_load_factor": "factor de carga muerta declarado por el proyectista, adimensional (TBD-C13)",
        "search.prune_max_solves": "tope de resoluciones de la poda, un conteo",
        "combination_definitions[].factors": "factores de combinación, adimensionales",
    },
    "PlainStripDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "combination_definitions[].factors": "factores de combinación, adimensionales",
    },
    "BeamDesignRequest": {
        **_ADIMENSIONALES_SUELO,
        "longitudinal_db_mm": "diámetro de barra SIEMPRE en mm (designación comercial)",
        "stirrup_diameter_mm": "diámetro de estribo SIEMPRE en mm (designación comercial)",
        "n_legs": "número de ramas del estribo, un conteo",
        "seismic.seismic_zone": "zona sísmica (E.030), un identificador",
    },
}


# --- Proyecto en planta (archivo v2, 2026-10-29, sesión de planta) ------------
# Anotado en docs/coordinacion_claude_codex_agente.md. La petición de cada grupo
# (`grupos[].peticion`) no se recorre aquí: la clasifica el mapa de su tipología.
# Va en diccionarios propios y no como quinta clave de UNIT_FIELDS, que enumera las
# PETICIONES de cálculo (tests/test_api_unit_fields.py::test_las_cuatro_tipologias_tienen_mapa).

PROJECT_UNIT_FIELDS: dict[str, str] = {
    "revision_lindero.vertices_aplicados[].x_m": "length",
    "revision_lindero.vertices_aplicados[].y_m": "length",
    **{k.replace("materials.", "materiales.", 1): v for k, v in _MATERIALES.items()},
    **{k.replace("soil.", "terreno.suelo.", 1): v for k, v in _SUELO.items()},
    "terreno.lote.vertices[].x_m": "length",
    "terreno.lote.vertices[].y_m": "length",
    "elementos[].seccion.bx_m": "length",
    "elementos[].seccion.by_m": "length",
    "elementos[].seccion.alas[].cx_m": "length",
    "elementos[].seccion.alas[].cy_m": "length",
    "elementos[].seccion.alas[].bx_m": "length",
    "elementos[].seccion.alas[].by_m": "length",
    "elementos[].x_m": "length",
    "elementos[].y_m": "length",
    **_con_prefijo("elementos[].cargas[]", _CARGAS),
    "criterios.holgura_minima_m": "length",
    "criterios.distancia_busqueda_vecino_m": "length",
    "criterios.tolerancia_asignacion_etabs_m": "length",
}
PROJECT_EXEMPT_FIELDS: dict[str, str] = {
    **{f"revision_lindero.documento.alineacion.{ruta}":
       "Registro documental: CAD en unidades originales, destino SI en metros y giro en grados; independiente de las unidades de pantalla"
       for ruta in ("origen_cad.x", "origen_cad.y", "origen_proyecto_m.x_m", "origen_proyecto_m.y_m",
                    "escala_m_por_unidad", "giro_grados", "referencias[].cad.x", "referencias[].cad.y",
                    "referencias[].proyecto_m.x_m", "referencias[].proyecto_m.y_m")},
    **{f"revision_lindero.documento.{ruta}": "Fuente documental: CAD original y referencias SI en metros; no usa la unidad de presentación del proyecto"
       for ruta in ("vertices_cad[].x_m", "vertices_cad[].y_m",
                    "traslacion_etabs_a_cad_m.x_m", "traslacion_etabs_a_cad_m.y_m",
                    "apoyos_etabs[].x_m", "apoyos_etabs[].y_m",
                    "referencias_etabs[].poligonos[].vertices[].x_m", "referencias_etabs[].poligonos[].vertices[].y_m")},
    "revision_lindero.traza[].result_value": "Traza archivada siempre en SI, con su result_unit; no se convierte (§9 bis)",
    **{k.replace("soil.", "terreno.suelo.", 1): v for k, v in _ADIMENSIONALES_SUELO.items()},
    "elementos[].theta_deg": "ángulo de giro en planta, SIEMPRE en grados sexagesimales",
    "terreno.vs30_m_s": "velocidad de onda de corte SIEMPRE en m/s (E.030 Tabla N° 3); no es una unidad que se elija",
}


# --- Reescritura de una petición a otras unidades -------------------------------


def _aplicar(obj: Any, segmentos: list[str], fn) -> None:
    """Recorre la ruta y sustituye el valor de la hoja. `[]` recorre una lista."""
    if obj is None:
        return
    cabeza, resto = segmentos[0], segmentos[1:]
    if cabeza.endswith("[]"):
        for elemento in getattr(obj, cabeza[:-2], None) or []:
            _aplicar(elemento, resto, fn)
        return
    if resto:
        _aplicar(getattr(obj, cabeza, None), resto, fn)
        return
    valor = getattr(obj, cabeza, None)
    if valor is None:
        return
    setattr(obj, cabeza, fn(valor))


def rewrite_units(request: BaseModel, target: BaseModel) -> BaseModel:
    """Devuelve la petición con sus números expresados en las unidades `target`.

    El valor FÍSICO no cambia: cada número se convierte con el factor exacto del
    registro y se redondea a las cifras significativas declaradas allí. El bloque
    `units` de la petición devuelta es `target`.

    `target` es un `schemas.UnitsInput`; se pide por duck typing para no importar
    `api.schemas` desde aquí y evitar el ciclo."""
    nombre = type(request).__name__
    if nombre not in UNIT_FIELDS:
        raise ValueError(f"No hay mapa de unidades para {nombre}.")

    origen = request.units
    nueva = request.model_copy(deep=True)

    for ruta, magnitud in UNIT_FIELDS[nombre].items():
        desde = getattr(origen, magnitud)
        hasta = getattr(target, magnitud)
        if desde == hasta:
            continue
        _aplicar(
            nueva,
            ruta.split("."),
            lambda v, m=magnitud, a=desde, b=hasta: convert_for_display(v, m, a, b),
        )

    nueva.units = target.model_copy(deep=True)
    return nueva


# --- Valores por defecto con unidad (2026-11-03) ---------------------------------
#
# DEFECTO CORREGIDO. Los valores por defecto de los contratos están escritos en SI —24 kN/m³
# para el concreto, pasos de búsqueda de 0,1 m, la sección de 0,4 m de la columna…—, pero cada
# número de una petición se lee en las unidades que la petición declara. Una petición en tonf/m³
# que no declaraba el peso del concreto lo tomaba como 24 tonf/m³, diez veces el real; una en cm
# que no declaraba el paso de la búsqueda lo tomaba como 0,1 cm.
#
# Antes de validar, cada campo con unidad que la petición NO declara recibe su valor por
# defecto CONVERTIDO a las unidades de la petición: el mismo valor físico que el contrato quiso
# siempre, con el redondeo declarado de `convert_for_display`, igual que si la interfaz lo
# hubiera reescrito (§9 bis). Lo declarado no se toca. Un bloque intermedio que falta solo se
# crea si el contrato lo construye por defecto; uno obligatorio que falta lo dice la validación,
# y uno cuyo defecto es None sigue siendo None.


def _submodelo(anotacion: Any) -> type[BaseModel] | None:
    """El modelo de un campo, también dentro de `list[...]` u `... | None`."""
    if isinstance(anotacion, type) and issubclass(anotacion, BaseModel):
        return anotacion
    for a in typing.get_args(anotacion):
        if (m := _submodelo(a)) is not None:
            return m
    return None


def _defecto_numerico(campo) -> float | None:
    d = campo.default
    return d if isinstance(d, (int, float)) and not isinstance(d, bool) and d != 0 else None


def _rellenar(nodo: dict, modelo: type[BaseModel], partes: list[str], magnitud: str, unidad: str) -> None:
    cabeza = partes[0]
    lista = cabeza.endswith("[]")
    nombre = cabeza[:-2] if lista else cabeza
    campo = modelo.model_fields.get(nombre)
    if campo is None:
        return
    if len(partes) == 1:
        if not lista and nombre not in nodo and (d := _defecto_numerico(campo)) is not None:
            nodo[nombre] = convert_for_display(d, magnitud, SI_UNITS[magnitud], unidad)
        return
    sub = _submodelo(campo.annotation)
    if sub is None:
        return
    if lista:
        for elemento in nodo.get(nombre) or []:
            if isinstance(elemento, dict):
                _rellenar(elemento, sub, partes[1:], magnitud, unidad)
        return
    if nombre not in nodo:
        if campo.default_factory is None and not isinstance(campo.default, BaseModel):
            return
        nodo[nombre] = {}
    if isinstance(nodo[nombre], dict):
        _rellenar(nodo[nombre], sub, partes[1:], magnitud, unidad)


def fill_unit_defaults(
    data: dict,
    modelo: type[BaseModel],
    mapa: dict[str, str],
    unidades: dict[str, str],
    excluir: tuple[str, ...] = (),
) -> None:
    """Escribe EN `data` los valores por defecto de los campos de `mapa` que no declara,
    convertidos de SI a `unidades`. `excluir` son prefijos de ruta que no se rellenan."""
    for ruta, magnitud in mapa.items():
        unidad = unidades.get(magnitud, SI_UNITS[magnitud])
        if unidad == SI_UNITS[magnitud] or ruta.startswith(excluir):
            continue
        _rellenar(data, modelo, ruta.split("."), magnitud, unidad)


def request_with_unit_defaults(modelo: type[BaseModel], data: Any) -> Any:
    """Validador previo de cada petición de cálculo: la petición con sus valores por defecto en
    las unidades que declara. Sin `units`, o en SI, se devuelve tal cual. Una unidad que el
    registro no conoce no se resuelve aquí: la rechaza la conversión, como antes."""
    if not isinstance(data, dict) or not isinstance(data.get("units"), dict):
        return data
    unidades = data["units"]
    if all(unidades.get(m, SI_UNITS[m]) == SI_UNITS[m] for m in SI_UNITS):
        return data
    salida = copy.deepcopy(data)
    try:
        fill_unit_defaults(salida, modelo, UNIT_FIELDS[modelo.__name__], unidades)
    except (KeyError, ValueError):
        return data
    return salida
