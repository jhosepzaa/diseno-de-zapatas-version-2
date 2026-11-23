"""Reevaluación de los expedientes de la evaluación del 2026-11-23 con las mejoras M1 a M10.

Mismos datos que `docs/analisis/evaluacion_externa_2026_11_23/` (Pachitea Z-1 a Z-3, Aguilar P1 y las cuatro corridas
de Tablazo Norte). Por la API del motor, sin cambiar el programa. Escribe `resultados.json` junto a este archivo.

Uso, desde la raíz del repositorio:  py -3 -B docs/analisis/reevaluacion_2026_11_23/reevaluar.py
"""
from __future__ import annotations

import copy
import json
import pathlib
import re
import sys

sys.path.insert(0, ".")
from fastapi.testclient import TestClient  # noqa: E402

from api.server import app  # noqa: E402

AQUI = pathlib.Path(__file__).resolve().parent
ANTES = AQUI.parent / "evaluacion_externa_2026_11_23"
G = 9.80665
UNITS = dict(force="tonf", moment="tonf·m", pressure="kgf/cm²", strength="kgf/cm²", length="m", unit_weight="tonf/m³")
DEFS = [dict(name="S1", type="SERVICIO", factors={"CM": 1.0, "CV": 1.0}),
        dict(name="U1", type="FACTORIZADA", factors={"CM": 1.4, "CV": 1.7})]
cli = TestClient(app)

# ------------------------------------------------------------------ aisladas
AISLADAS = {
    "PACH_Z1": dict(PD=20.33, PL=13.17, bx=0.50, by=0.40, B=1.75, L=1.65, h=0.50, barra='1/2"', s=0.15,
                    soil=dict(qadm_kPa=1.41, gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05)),
    "PACH_Z2": dict(PD=23.20, PL=11.07, bx=1.05, by=0.40, B=2.10, L=1.40, h=0.50, barra='1/2"', s=0.15,
                    soil=dict(qadm_kPa=1.41, gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05)),
    "PACH_Z3": dict(PD=7.77, PL=9.53, bx=0.50, by=0.40, B=1.30, L=1.30, h=0.50, barra='1/2"', s=0.15,
                    soil=dict(qadm_kPa=1.41, gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05)),
    "AGUILAR_P1": dict(PD=364.4, PL=90.9, bx=0.55, by=0.50, B=2.80, L=4.10, h=1.00, barra=None, s=None,
                       soil=dict(qadm_kPa=6.0, gamma_kNm3=1.80, Df_m=1.00, surcharge_kPa=0.0)),
}


def aislada(c, fijar, grado=False, ganchos=False, declarado=False, sin_presion=False):
    search = dict(max_LB_ratio=2.0, h_step_m=0.05, B_step_m=0.05, L_step_m=0.05)
    if fijar:
        search.update(B_min_m=c["B"], B_max_m=c["B"], L_min_m=c["L"], L_max_m=c["L"], h_min_m=c["h"], h_max_m=c["h"])
    if ganchos:
        search.update(hook_type_x="90", hook_type_y="90")
    if declarado and c["barra"]:
        search.update(declared_rebar_x=dict(designation=c["barra"], spacing_m=c["s"]),
                      declared_rebar_y=dict(designation=c["barra"], spacing_m=c["s"]))
    mat = dict(fc_MPa=210.0, fy_MPa=4200.0, concrete_unit_weight_kNm3=2.40)
    if grado:
        mat["steel_grade"] = "GRADO_60"
    return dict(project_name="reeval", units=UNITS, column=dict(shape="rectangular", bx_m=c["bx"], by_m=c["by"]),
                materials=mat, soil=dict(pressure_basis="BRUTA", **{**c["soil"], **({"qadm_kPa": 99.0} if sin_presion else {})}),
                search=search,
                load_cases=[dict(name="CM", kind="CM", P_kN=c["PD"]), dict(name="CV", kind="CV", P_kN=c["PL"])],
                combination_definitions=DEFS, top_n=1)


def resumen_aislada(r):
    j = r.json()
    if r.status_code != 200 or not j.get("top"):
        return dict(sin_solucion=True, motivos=[d["reason"] for d in j.get("discarded", [])][:3])
    t = j["top"][0]
    tr = {e["id"]: e for e in t["trace"]}
    return dict(
        B=t["B_m"], L=t["L_m"], h=t["h_m"], vol=round(t["B_m"] * t["L_m"] * t["h_m"], 3), estado=t["status_label"],
        qmax_tm2=round(t["qmax_kPa"] / G, 2),
        Mu_x_tmm=round(t["Mu_x_kNm_per_m"] / G, 2), Mu_y_tmm=round(t["Mu_y_kNm_per_m"] / G, 2),
        Asmin_x_cm2m=round(t["As_min_x_cm2_per_m"], 2), Asreq_x_cm2m=round(t["As_req_x_cm2_per_m"], 2),
        rebar_x=tr["rebar_x"]["equation_substituted"].split(" ->")[0], rebar_y=tr["rebar_y"]["equation_substituted"].split(" ->")[0],
        rebar_x_estado=tr["rebar_x"]["status"], rebar_y_estado=tr["rebar_y"]["status"],
        desarrollo=[tr[k]["status"] for k in ("development_x", "development_y") if k in tr],
    )


def correr_aisladas():
    out = {}
    for k, c in AISLADAS.items():
        out[k] = {
            "antes_documento": resumen_aislada(cli.post("/api/design", json=aislada(c, True))),
            "ahora_documento": resumen_aislada(cli.post("/api/design", json=aislada(c, True, grado=True, ganchos=True))),
            # Solo para comparar acero y momentos sobre la pieza del documento: admisible alta (la presión ya se sabe
            # que no pasa con la geometría del documento).
            "ahora_documento_resistencia": resumen_aislada(cli.post("/api/design", json=aislada(
                c, True, grado=True, ganchos=True, sin_presion=True))),
            "ahora_documento_armado_declarado_resistencia": resumen_aislada(cli.post("/api/design", json=aislada(
                c, True, grado=True, ganchos=True, declarado=True, sin_presion=True))),
            "ahora_documento_armado_declarado": resumen_aislada(
                cli.post("/api/design", json=aislada(c, True, grado=True, ganchos=True, declarado=True))),
            "antes_buscar": resumen_aislada(cli.post("/api/design", json=aislada(c, False))),
            "ahora_buscar": resumen_aislada(cli.post("/api/design", json=aislada(c, False, grado=True, ganchos=True))),
        }
        print(k, json.dumps(out[k], ensure_ascii=False)[:300])
    return out


# ------------------------------------------------------------------ Tablazo
def definiciones():
    d = [dict(name="S_DL", type="SERVICIO", factors={"CM": 1, "CV": 1}),
         dict(name="U_14_17", type="FACTORIZADA", factors={"CM": 1.4, "CV": 1.7})]
    for s in ("SX", "SY"):
        for sg, nom in ((1, "+"), (-1, "-")):
            d.append(dict(name=f"S_DL{nom}{s}", type="SERVICIO", factors={"CM": 1, "CV": 1, s: sg}))
            d.append(dict(name=f"U_125{nom}{s}", type="FACTORIZADA", factors={"CM": 1.25, "CV": 1.25, s: sg}))
    return d


def columnas(c):
    out = []
    for i in range(6):
        casos = [dict(name="CM", kind="CM", P_kN=c["PD"][i], Mx_kNm=c["MD_long"][i], My_kNm=c["MD_trans"][i]),
                 dict(name="CV", kind="CV", P_kN=c["PL"][i], Mx_kNm=c["ML_long"][i], My_kNm=c["ML_trans"][i]),
                 dict(name="SX", kind="CS", level="RESISTENCIA", P_kN=c["PS_long"][i], Mx_kNm=c["MS_long"][i]),
                 dict(name="SY", kind="CS", level="RESISTENCIA", P_kN=c["PS_trans"][i], My_kNm=c["MS_trans"][i])]
        out.append(dict(label=f"C{i + 1}", shape="rectangular", bx_m=c["h_m"][i], by_m=c["b_m"][i],
                        distance_from_first_m=c["x_m"][i], load_cases=casos, vertical_bar='5/8"',
                        vertical_bar_hooked=True))
    for i in range(5):
        xm = (c["x_m"][i] + c["x_m"][i + 1]) / 2
        out.append(dict(label=f"T{i + 1}", element_type="APOYO_SIN_SECCION", shape="rectangular", bx_m=0, by_m=0,
                        distance_from_first_m=xm,
                        load_cases=[dict(name=n, kind=k, **({"level": "RESISTENCIA"} if k == "CS" else {}), P_kN=0.0)
                                    for n, k in (("CM", "CM"), ("CV", "CV"), ("SX", "CS"), ("SY", "CS"))]))
    return out


def corrida(c, search, combos="exp", tee=None, winkler=None, sin_presion=False):
    L = c["L_final_m"]
    s = dict(length_min_m=L, length_max_m=L, length_step_m=0.1, first_column_edge_distance_m=0.125,
             longitudinal_direction="X", hook_type_longitudinal="90", hook_type_transverse="90", **search)
    if tee:
        s["tee"] = tee
    if winkler:
        s["winkler"] = dict(k_s_kNm3=winkler)
    req = dict(project_name="Tablazo " + c["archivo"], units=UNITS, columns=columnas(c),
               materials=dict(fc_MPa=210.0, fy_MPa=4200.0, concrete_unit_weight_kNm3=2.40, steel_grade="GRADO_60"),
               soil=dict(qadm_kPa=9.9 if sin_presion else c["qadm_kgcm2"], pressure_basis="BRUTA", gamma_kNm3=1.80,
                         Df_m=c["hf_m"]),
               search=s, strip=dict(wall_label="T", wall_thickness_m=0.30, rigid_body_declaration="CUERPO_RIGIDO"),
               top_cover=dict(explicit_mm=50.0), top_n=1)
    if combos == "exp":
        req["combination_definitions"] = definiciones()
    else:
        req["combination_set"] = "E060_E030"
        req["soil"]["allow_seismic_reduction_80pct"] = True
    return req


def resumen_corrida(r):
    j = r.json()
    if r.status_code != 200:
        return dict(error=str(j)[:300])
    base = dict(designed_as=j.get("designed_as"), nota=j.get("strip_fallback_note", "")[-200:],
                evaluadas=j["evaluated_count"])
    if not j["top"]:
        base["sin_solucion"] = [f'{g["label"]}: {g["count"]}' for g in j["discard_groups"]][:5]
        return base
    t = j["top"][0]
    tr = {e["id"]: e for e in t["trace"]}
    trans = next((e for k, e in tr.items() if k.startswith("transverse_strip")), None)
    m = re.search(r"Mu = ([\d.]+) kN·m/m -> As = ([\d.]+) cm²/m", trans["equation_substituted"]) if trans else None
    cp = tr.get("contact_pressure", {}).get("result_value")
    cw = tr.get("contact_pressure_winkler")
    base.update(
        L=t["length_m"], B=t["width_m"], h=t["h_m"], bw=t.get("web_width_m"), hf=t.get("flange_thickness_m"),
        vol=round(t["concrete_volume_m3"], 2), estado=t["status_label"],
        M_neg_tm=round(t["M_negative_kNm"] / G, 1), M_pos_tm=round(t["M_positive_kNm"] / G, 1),
        arriba=(f'{t["top_face"]["bar_designation"]} @ {t["top_face"]["spacing_m"]} ({t["top_face"]["As_design_cm2"]:.1f} cm²)'
                if t.get("top_face") else "—"),
        abajo=f'{t["bottom_face"]["bar_designation"]} @ {t["bottom_face"]["spacing_m"]} ({t["bottom_face"]["As_design_cm2"]:.1f} cm²)',
        Mu_trans_tmm=round(float(m.group(1)) / G, 2) if m else None, As_trans_cm2m=float(m.group(2)) if m else None,
        cortante=tr["shear_longitudinal"]["equation_substituted"][-150:],
        qmax_rigido_tm2=round(cp / G, 2) if cp else None,
        winkler=(cw["equation_substituted"][:160] if cw else None),
    )
    return base


def correr_tablazo():
    datos = json.loads((ANTES / "tablazo.json").read_text(encoding="utf-8"))
    out = {}
    rect = dict(width_min_m=1.0, width_max_m=3.0, width_step_m=0.1, h_min_m=0.40, h_max_m=1.20, h_step_m=0.05)
    tee_buscar = dict(width_min_m=1.6, width_max_m=2.6, width_step_m=0.2, h_min_m=0.90, h_max_m=1.50, h_step_m=0.15)
    tee_rangos = dict(web_width_min_m=0.70, web_width_max_m=1.30, web_width_step_m=0.20,
                      flange_min_m=0.40, flange_max_m=0.70, flange_step_m=0.10)
    for k, c in datos.items():
        B = c["B_final_m"]
        doc_t = dict(width_min_m=B, width_max_m=B, h_min_m=1.20, h_max_m=1.20)
        o = {}
        o["rect_buscar_exp"] = resumen_corrida(cli.post("/api/design-strip", json=corrida(c, rect)))
        o["rect_buscar_prog"] = resumen_corrida(cli.post("/api/design-strip", json=corrida(c, rect, "prog")))
        # La T del expediente (alma 0,30) no cabe: sus columnas miden 0,50-0,70 m de ancho. La más cercana admisible:
        # alma 0,70 con el ala y el peralte del expediente.
        o["T_doc_alma030"] = resumen_corrida(cli.post("/api/design-strip", json=corrida(
            c, doc_t, tee=dict(web_width_min_m=0.30, web_width_max_m=0.30, flange_min_m=0.60, flange_max_m=0.60))))
        o["T_doc_alma070"] = resumen_corrida(cli.post("/api/design-strip", json=corrida(
            c, doc_t, tee=dict(web_width_min_m=0.70, web_width_max_m=0.70, flange_min_m=0.60, flange_max_m=0.60))))
        o["T_buscar_exp"] = resumen_corrida(cli.post("/api/design-strip", json=corrida(c, tee_buscar, tee=tee_rangos)))
        # Misma pieza con la presión desactivada (admisible alta, solo para comparar momentos y acero), en cuerpo
        # rígido y con Winkler. k_s SUPUESTO para sensibilidad: 1,93 y 5,08 kg/cm³ son de otros EMS (Tumbes, Sayán).
        t070 = dict(web_width_min_m=0.70, web_width_max_m=0.70, flange_min_m=0.60, flange_max_m=0.60)
        o["T_doc_alma070_resistencia"] = resumen_corrida(cli.post("/api/design-strip", json=corrida(
            c, doc_t, tee=t070, sin_presion=True)))
        for ks, rot in ((1930.0, "winkler_1_93"), (5080.0, "winkler_5_08")):   # tonf/m³
            o[f"T_doc_alma070_resistencia_{rot}"] = resumen_corrida(cli.post("/api/design-strip", json=corrida(
                c, doc_t, tee=t070, winkler=ks, sin_presion=True)))
        out[k] = o
        print(k, json.dumps(o, ensure_ascii=False)[:400])
    return out


if __name__ == "__main__":
    previo = AQUI / "resultados.json"
    solo_tablazo = "--tablazo" in sys.argv and previo.exists()
    res = {"aisladas": (json.loads(previo.read_text(encoding="utf-8"))["aisladas"] if solo_tablazo else correr_aisladas()),
           "tablazo": correr_tablazo()}
    (AQUI / "resultados.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
