"""Resumen expediente vs motor para las cuatro corridas de Tablazo Norte."""
import json
import re

E = "C:/Users/ACER/AppData/Local/Temp/claude/9ceccb97a2895296/17ee09b3-e3fa-41b7-a6db-61799b0fa8ca/scratchpad/eval"
G = 9.80665
exp = json.load(open(E + "/tablazo.json", encoding="utf-8"))
mot = json.load(open(E + "/tablazo_motor.json", encoding="utf-8"))
filas = {}
for k, c in exp.items():
    vol_doc = (c["B_final_m"] * c["ala_h_cm"] / 100 + c["viga_bw_m"] * (c["viga_h_m"] - c["ala_h_cm"] / 100)) * c["L_final_m"]
    f = dict(doc=dict(B=c["B_final_m"], seccion=f"T: ala {c['B_final_m']}×{c['ala_h_cm'] / 100:.2f} + alma {c['viga_bw_m']}×{c['viga_h_m']}",
                      vol=round(vol_doc, 2), q_serv_max=max(c["presion_servicio_max_tm2"]), sigma_u=c["sigma_u_tm2"],
                      M_long_max=max(c["M_tramos_tm"] + c["M_apoyos_tm"]), As_long="3 ∅3/4\" (8,55 cm²) arriba y abajo",
                      Mu_trans=c["transversal"]["Mu_tm"], As_trans=f"5/8\" @ {c['transversal']['s_cm'] / 100:.2f} (9,95 cm²/m)",
                      Vu_viga=round(c["viga_Vu_kg"] / 1000, 2), estribos=c["estribos"]))
    for combos in ("exp", "prog"):
        for geo in ("verificar", "buscar"):
            b = mot[f"{k}:{combos}:{geo}"]["body"]
            if not b.get("top"):
                f[f"{combos}:{geo}"] = dict(sin=True, motivos=[g.get("label") for g in b.get("discard_groups", [])][:4])
                continue
            t = b["top"][0]
            tr = {e["id"]: e for e in t["trace"]}
            ts = tr.get("transverse_strip_T", {}).get("equation_substituted", "")
            m = re.search(r"Mu = ([\d.]+) kN·m/m -> As = ([\d.]+) cm²/m", ts)
            sl = tr.get("shear_longitudinal", {}).get("equation_substituted", "")
            vu = re.search(r"Vu = ([\d.]+) kN", sl)
            cp = tr["contact_pressure"]["equation_substituted"]
            qm = re.search(r"qmax=([\d.]+) kPa", cp)
            punz = max((tr[i] for i in tr if i.startswith("punching_C")), key=lambda e: e["result_value"], default=None)
            f[f"{combos}:{geo}"] = dict(
                estado=t["status_label"], L=t["length_m"], B=t["width_m"], h=t["h_m"], vol=round(t["concrete_volume_m3"], 2),
                q_serv_max=round(float(qm.group(1)) / G, 2) if qm else None,
                M_neg=round(t["M_negative_kNm"] / G, 2), M_pos=round(t["M_positive_kNm"] / G, 2),
                abajo=f"{t['bottom_face'].get('bar_designation')} @ {t['bottom_face'].get('spacing_m')} ({t['bottom_face']['As_design_cm2']:.1f} cm²)",
                arriba=(f"{t['top_face'].get('bar_designation')} @ {t['top_face'].get('spacing_m')} ({t['top_face']['As_design_cm2']:.1f} cm²)"
                        if t.get("top_face") else "—"),
                Mu_trans=round(float(m.group(1)) / G, 2) if m else None, As_trans_m=float(m.group(2)) if m else None,
                trans_label=t.get("top_transverse_rebar_label"),
                Vu_long=round(float(vu.group(1)) / G, 2) if vu else None,
                punz_max=punz and round(punz["result_value"], 3))
    filas[k] = f
json.dump(filas, open(E + "/tablazo_resumen.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, f in filas.items():
    print("=====", k)
    for kk, v in f.items():
        print(" ", kk, v)
