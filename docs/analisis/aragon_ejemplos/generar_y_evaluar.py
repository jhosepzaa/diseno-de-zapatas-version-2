"""Ejemplos de Aragón CR2-93-134 en las tres tipologías: archivos de proyecto y contraste.

Pedido del proyectista (2026-10-27): cargar los datos de los apuntes como ejemplo de la
aislada, la combinada y la conectada, en las unidades de los apuntes, y evaluar si alguna
propuesta del motor coincide con la respuesta del libro.

Aragón es BENCHMARK, no autoridad (CLAUDE.md §1): las diferencias se documentan y el motor no
se fuerza. Este script no cambia el motor.

Qué hace:
1. arma las peticiones en el modo de cargas por tipo (CM, CV, SX, SY) y en las unidades de
   los apuntes (tonf, tonf·m, kgf/cm², m, tonf/m³);
2. las guarda como proyectos en `proyectos/`;
3. ejecuta cada una con la búsqueda automática y además con la GEOMETRÍA DEL LIBRO fija,
   y escribe el contraste en `docs/analisis/aragon_ejemplos/resultado.json`.

CONVERSIÓN DEL SISMO A NIVEL DE RESISTENCIA. El modo por tipos exige CS a nivel de
resistencia. En los apuntes, la aislada lo da en condición ÚLTIMA y la combinada y las
conectadas en condición de SERVICIO. Para estas últimas se carga CS_res = 1,25·CS_serv:
- E.060 §9.2.3 (9-4a), U = 1,25 (CM + CV ± CS_serv), es idéntica a (9-4), 1,25 (CM + CV) ± CS_res;
- (9-4b), 0,9 CM ± 1,25 CS_serv, es idéntica a (9-5), 0,9 CM ± CS_res;
- en el suelo el programa aplica 0,8·CS_res (E.030 art. 29), que devuelve exactamente CS_serv.

Uso, desde la raíz:  py -3 -B docs/analisis/aragon_ejemplos/generar_y_evaluar.py
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import time

sys.path.insert(0, ".")
sys.stdout.reconfigure(encoding="utf-8")

UNIDADES = {"force": "tonf", "moment": "tonf·m", "pressure": "kgf/cm²", "strength": "kgf/cm²",
            "length": "m", "unit_weight": "tonf/m³"}
MATERIALES = {"fc_MPa": 210, "fy_MPa": 4200, "bar_type": "corrugada", "concrete_unit_weight_kNm3": 2.4}
SERVICIO_A_RESISTENCIA = 1.25


def suelo(qadm: float, Df: float, notas: str) -> dict:
    return {
        "qadm_kPa": qadm, "pressure_basis": "BRUTA", "gamma_kNm3": 1.8, "Df_m": Df,
        "mu_friction_soil_concrete": None, "cohesion_kPa": None,
        "FS_sliding_required": None, "FS_overturning_required": None,
        "use_effective_area_e050_art28": False, "qadm_declared_for_effective_area": False,
        # Los apuntes aumentan σadm en 30 % en los estados con sismo (E.060 §15.2.4).
        "allow_temporary_increase_30pct": True, "allow_seismic_reduction_80pct": False,
        "founded_on_rock": False, "source_notes": notas,
    }


def casos(cm, cv, sx, sy) -> list[dict]:
    def c(nombre, tipo, nivel, terna):
        P, Mx, My = terna
        return {"name": nombre, "kind": tipo, "level": nivel, "P_kN": P, "Mx_kNm": Mx, "My_kNm": My,
                "Hx_kN": 0, "Hy_kN": 0}
    return [c("CM", "CM", None, cm), c("CV", "CV", None, cv),
            c("SX", "CS", "RESISTENCIA", sx), c("SY", "CS", "RESISTENCIA", sy)]


def res(*terna):
    """Sismo de SERVICIO de los apuntes llevado a nivel de resistencia (ver el docstring)."""
    return [round(v * SERVICIO_A_RESISTENCIA, 6) for v in terna]


# --- §3.4.1 · zapata aislada ------------------------------------------------------------
AISLADA = {
    "project_name": "Aragón CR2 §3.4.1 — zapata aislada",
    "column": {"shape": "cuadrada", "bx_m": 0.45, "by_m": 0.45},
    "materials": MATERIALES,
    "soil": suelo(2.2, 1.0, "Aragón CR2 §3.4.1: σadm = 2,2 kg/cm² a 1 m de profundidad. "
                  "Sismo del enunciado en condición última."),
    "search": {"B_min_m": None, "B_max_m": None, "B_step_m": 0.1, "L_min_m": None, "L_max_m": None,
               "L_step_m": 0.1, "max_LB_ratio": 2.0, "h_min_m": None, "h_max_m": None, "h_step_m": 0.05,
               "cover_override_mm": None, "hook_type_x": "ninguno", "hook_type_y": "ninguno"},
    "units": UNIDADES,
    "combinations": [],
    # Sismo en condición ÚLTIMA en el enunciado: entra tal cual.
    "load_cases": casos([100, 8, 0], [60, 5, 0], [15, 65, 0], [10, 0, 50]),
    "combination_set": "E060_E030",
    "top_n": 5,
    "min_depth_interpretation": "EFFECTIVE_DEPTH",
}

# --- §3.5 · zapata combinada -----------------------------------------------------------
COMBINADA = {
    "project_name": "Aragón CR2 §3.5 — zapata combinada",
    "columns": [
        {"label": "C1", "shape": "cuadrada", "bx_m": 0.5, "by_m": 0.5, "distance_from_first_m": 0,
         "transverse_offset_m": 0, "combinations": [],
         "load_cases": casos([80, 6, 0], [30, 2.5, 0], res(-10, 50, 0), [0, 0, 0])},
        {"label": "C2", "shape": "cuadrada", "bx_m": 0.5, "by_m": 0.5, "distance_from_first_m": 5,
         "transverse_offset_m": 0, "combinations": [],
         "load_cases": casos([160, -2, 0], [60, -0.5, 0], res(10, 70, 0), [0, 0, 0])},
    ],
    "combination_set": "E060_E030",
    "materials": MATERIALES,
    "soil": suelo(1.5, 1.5, "Aragón CR2 §3.5: σadm = 1,5 kg/cm² a 1,50 m. Sismo del enunciado en "
                  "servicio, cargado como CS_res = 1,25·CS_serv (E.060 §9.2.3)."),
    "search": {"length_min_m": 6.8, "length_max_m": 7.8, "length_step_m": 0.2,
               "width_min_m": 3.6, "width_max_m": 4.4, "width_step_m": 0.2,
               "h_min_m": 0.65, "h_max_m": 0.95, "h_step_m": 0.05,
               # C1 al ras del lindero: su cara exterior coincide con el borde de la zapata.
               "first_column_edge_distance_m": 0.25, "longitudinal_direction": "X", "auto_ranges": True},
    "top_cover": {"case": None, "explicit_mm": None},
    "units": UNIDADES,
    "top_n": 5,
}

# --- §3.6 problema 1 · zapata conectada ------------------------------------------------
CONECTADA_P1 = {
    "project_name": "Aragón CR2 §3.6 problema 1 — zapata conectada",
    "analysis_model": "", "couple_transfer_mode": "",
    "exterior": {"label": "Z1", "shape": "cuadrada", "bx_m": 0.5, "by_m": 0.5,
                 "hook_type_x": "90", "hook_type_y": "90", "combinations": [],
                 "load_cases": casos([60, 4, 0], [25, 1.5, 0], res(0, 90, 0), [0, 0, 0])},
    "interior": {"label": "Z2", "shape": "cuadrada", "bx_m": 0.5, "by_m": 0.5,
                 "combinations": [],
                 "load_cases": casos([120, 0, 0], [50, 0, 0], [0, 0, 0], [0, 0, 0])},
    "combination_set": "E060_E030",
    "anchor": {"edge": "X_MIN", "face_clearance_m": 0},
    "beam": {"b_m": 0.35, "h_m": 1.2, "d_m": 1.1, "support_mode": "", "self_weight_mode": "",
             "stiffness_declaration": None, "concrete_unit_weight_kNm3": 2.4, "soffit_above_base_m": None},
    "axis_distance_m": 6,
    "longitudinal_axis": "X",
    "materials": MATERIALES,
    "soil": suelo(1.8, 0.8, "Aragón CR2 §3.6 problema 1: σadm = 1,8 kg/cm². El enunciado no da Df: se "
                  "usa 0,80 m, el mínimo de E.050 art. 26.2. Sismo en servicio, cargado como "
                  "CS_res = 1,25·CS_serv (E.060 §9.2.3)."),
    # Rango MANUAL alrededor de la geometría del libro: la búsqueda automática de la
    # conectada no encuentra ninguna terna en este problema (su pasada gruesa va de 1 m en
    # 1 m y, sin aceptadas, no refina; hallazgo AR-3). Mismo peralte en las dos zapatas,
    # como el libro.
    "search": {"ext_long_min_m": 1.2, "ext_long_max_m": 2.0, "ext_long_step_m": 0.2,
               "ext_transv_min_m": 3.6, "ext_transv_max_m": 5.0, "ext_transv_step_m": 0.2,
               "int_long_min_m": 2.8, "int_long_max_m": 3.6, "int_long_step_m": 0.2,
               "int_transv_min_m": 2.8, "int_transv_max_m": 3.6, "int_transv_step_m": 0.2,
               "h_min_m": 0.6, "h_max_m": 0.8, "h_step_m": 0.1, "max_systems": 3000,
               "same_depth_both_footings": True, "auto_ranges": False},
    "units": UNIDADES,
    "top_n": 5,
}

# Declaraciones con que se EVALÚA (en el archivo quedan sin declarar, para el proyectista).
# El libro usa el modelo articulado (§3.6, «Modelo a utilizar»); no da peso de viga.
DECLARACIONES_P1 = {"analysis_model": "ARTICULADO", "couple_transfer_mode": "EQUILIBRIO_EN_CIMENTACION",
                    "beam_support": "SIN_APOYO", "beam_weight": "DESPRECIADO"}
TAPA_COMBINADA = {"case": "contacto_suelo_barras_grandes", "explicit_mm": None}

LIBRO = {
    "aislada": {"geometria": "B × L × h = 3,40 × 3,40 × 0,60 m",
                "acero": "As X = 60 cm² (13 Ø1\" @ 0,275), As Y = 51,7 cm²"},
    "combinada": {"geometria": "L × B × h = 7,20 × 3,80 × 0,80 m"},
    "conectada_p1": {"geometria": "exterior 1,40 × 3,70 × 0,60; interior 3,20 × 3,20 × 0,60 m",
                     "acero": "viga 35 × 120: As(−) = 37,7 cm², As(+) = 16,5 cm²"},
}


def guardar(nombre: str, tipologia: str, peticion: dict) -> None:
    ruta = pathlib.Path("proyectos") / nombre
    proyecto = {"formato": "zapata-proyecto", "version": 1, "tipologia": tipologia,
                "guardado_en": "2026-10-27", "peticion": peticion}
    ruta.write_text(json.dumps(proyecto, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print("guardado", ruta)


def resumen_aislada(cli, pet, B=None, L=None, h=None) -> dict:
    p = copy.deepcopy(pet)
    if B:
        p["search"].update(B_min_m=B, B_max_m=B, L_min_m=L, L_max_m=L, h_min_m=h, h_max_m=h)
    t = time.time(); r = cli.post("/api/design", json=p); j = r.json()
    if r.status_code != 200:
        return {"http": r.status_code, "detalle": j}
    top = j["top"][0] if j["top"] else None
    out = {"segundos": round(time.time() - t, 1), "aceptadas": j["summary"]["n_valid"],
           "evaluadas": j["summary"]["n_evaluated"], "estados": j["summary"]["status_histogram"]}
    if top:
        out["recomendada"] = {"id": top["id"], "B": top["B_m"], "L": top["L_m"], "h": top["h_m"], "d": top["d_m"],
                              "estado": top["status_label"], "acero_x": top["rebar_x_label"], "acero_y": top["rebar_y_label"],
                              "As_req_x_cm2": round(top["As_req_x_cm2"], 1), "As_req_y_cm2": round(top["As_req_y_cm2"], 1),
                              "qmax_kPa": round(top["qmax_kPa"], 3), "volumen_m3": round(top["concrete_volume_m3"], 3)}
    else:
        out["descartes"] = [{"motivo": g.get("reason") or g.get("label"), "n": g.get("count")} for g in j.get("discarded", [])][:6]
    return out


def resumen_combinada(cli, pet, L=None, B=None, h=None) -> dict:
    p = copy.deepcopy(pet)
    p["top_cover"] = TAPA_COMBINADA
    if L:
        p["search"].update(length_min_m=L, length_max_m=L, width_min_m=B, width_max_m=B, h_min_m=h, h_max_m=h,
                           auto_ranges=False)
    t = time.time(); r = cli.post("/api/design-combined", json=p); j = r.json()
    if r.status_code != 200:
        return {"http": r.status_code, "detalle": j}
    out = {"segundos": round(time.time() - t, 1), "aceptadas": j.get("accepted_count"),
           "evaluadas": j.get("evaluated_count"), "conformes": j.get("accepted_and_compliant_count")}
    if j["top"]:
        a = j["top"][0]
        out["recomendada"] = {"id": a["id"], "L": a["length_m"], "B": a["width_m"], "h": a["h_m"],
                              "estado": a.get("status_label"), "volumen_m3": round(a["concrete_volume_m3"], 3)}
    else:
        out["descartes"] = [{"motivo": g.get("category") or g.get("reason"), "n": g.get("count")}
                            for g in j.get("discard_groups", [])][:8]
    return out


def resumen_conectada(cli, pet, decl, geo=None) -> dict:
    p = copy.deepcopy(pet)
    p["analysis_model"], p["couple_transfer_mode"] = decl["analysis_model"], decl["couple_transfer_mode"]
    p["beam"]["support_mode"], p["beam"]["self_weight_mode"] = decl["beam_support"], decl["beam_weight"]
    if geo:
        el, et, il, it, h = geo
        p["search"].update(ext_long_min_m=el, ext_long_max_m=el, ext_transv_min_m=et, ext_transv_max_m=et,
                           int_long_min_m=il, int_long_max_m=il, int_transv_min_m=it, int_transv_max_m=it,
                           h_min_m=h, h_max_m=h, auto_ranges=False)
    t = time.time(); r = cli.post("/api/design-connected", json=p); j = r.json()
    if r.status_code != 200:
        return {"http": r.status_code, "detalle": j}
    out = {"segundos": round(time.time() - t, 1), "aceptadas": j["accepted_count"], "evaluadas": j["evaluated_count"],
           "estado": j["overall_status"], "titular": j["headline"][:300],
           "rechazos": j["rejections_by_reason"]}
    if j["accepted"]:
        a = j["accepted"][0]
        out["recomendada"] = {"id": a["id"], "ext": [a["exterior_B_m"], a["exterior_L_m"], a["exterior_h_m"]],
                              "int": [a["interior_B_m"], a["interior_L_m"], a["interior_h_m"]],
                              "estado": a["status_label"], "volumen_m3": round(a["concrete_volume_m3"], 3)}
    elif j.get("rejected"):
        out["detalle_rechazo"] = j["rejected"][0]["detail"][:400]
    return out


def main() -> None:
    from fastapi.testclient import TestClient

    from api.server import app

    guardar("Aragon-CR2-3.4.1-aislada.zapata.json", "aislada", AISLADA)
    guardar("Aragon-CR2-3.5-combinada.zapata.json", "combinada", COMBINADA)
    guardar("Aragon-CR2-problema-1-conectada.zapata.json", "conectada", CONECTADA_P1)

    cli = TestClient(app)
    resultado = {"libro": LIBRO, "declaraciones_evaluadas_conectada": DECLARACIONES_P1,
                 "tapa_combinada_evaluada": TAPA_COMBINADA}
    resultado["aislada"] = {"busqueda": resumen_aislada(cli, AISLADA),
                            "geometria_del_libro": resumen_aislada(cli, AISLADA, 3.4, 3.4, 0.6)}
    print("aislada listo")
    resultado["combinada"] = {"busqueda": resumen_combinada(cli, COMBINADA),
                              "geometria_del_libro": resumen_combinada(cli, COMBINADA, 7.2, 3.8, 0.8)}
    print("combinada listo")
    par_puro = dict(DECLARACIONES_P1, couple_transfer_mode="PAR_PURO_EN_ZAPATA")
    resultado["conectada_p1"] = {
        "busqueda": resumen_conectada(cli, CONECTADA_P1, DECLARACIONES_P1),
        "busqueda_automatica": resumen_conectada(
            cli, dict(CONECTADA_P1, search=dict(CONECTADA_P1["search"], auto_ranges=True)), DECLARACIONES_P1),
        "geometria_del_libro": resumen_conectada(cli, CONECTADA_P1, DECLARACIONES_P1, (1.4, 3.7, 3.2, 3.2, 0.6)),
        "geometria_del_libro_par_puro": resumen_conectada(cli, CONECTADA_P1, par_puro, (1.4, 3.7, 3.2, 3.2, 0.6)),
    }
    print("conectada listo")
    salida = pathlib.Path("docs/analisis/aragon_ejemplos/resultado.json")
    salida.write_text(json.dumps(resultado, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(resultado, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
