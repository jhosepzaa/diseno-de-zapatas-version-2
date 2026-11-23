"""Tablazo Norte: las cuatro cimentaciones corridas del expediente en el motor (/api/design-strip).

Modos:
- 'exp': combinaciones del expediente, declaradas por casos: servicio D+L y D+L±S (sismo al 100 %), factorizadas
  1.4D+1.7L y 1.25(D+L)±S. Así se compara el mismo problema.
- 'prog': combinaciones del programa (E060_E030), con su reducción del 80 % del sismo para el suelo.
Geometría: 'verificar' fija L, B y h = 0,60 m (el ala de la T); 'buscar' deja B y h libres con L fija.
"""
import json
import sys

sys.path.insert(0, "D:/Programa diseño de zapata")
from fastapi.testclient import TestClient

from api.server import app

E = "C:/Users/ACER/AppData/Local/Temp/claude/9ceccb97a2895296/17ee09b3-e3fa-41b7-a6db-61799b0fa8ca/scratchpad/eval"
UNITS = dict(force="tonf", moment="tonf·m", pressure="kgf/cm²", strength="kgf/cm²", length="m", unit_weight="tonf/m³")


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
                        distance_from_first_m=c["x_m"][i], load_cases=casos))
    # Nudos del «muro» sin carga en el centro de cada tramo: la corrida del motor los exige. El alma de la T
    # (bw = 0,30 m) hace el papel del muro en la dirección transversal (SUPUESTO de modelación).
    for i in range(5):
        xm = (c["x_m"][i] + c["x_m"][i + 1]) / 2
        out.append(dict(label=f"T{i + 1}", element_type="APOYO_SIN_SECCION", shape="rectangular", bx_m=0, by_m=0,
                        distance_from_first_m=xm, load_cases=[dict(name=n, kind=k, **({"level": "RESISTENCIA"} if k == "CS" else {}), P_kN=0.0) for n, k in (("CM", "CM"), ("CV", "CV"), ("SX", "CS"), ("SY", "CS"))]))
    return out


def peticion(c, combos, geo):
    B, L = c["B_final_m"], c["L_final_m"]
    s = dict(length_min_m=L, length_max_m=L, length_step_m=0.1, first_column_edge_distance_m=0.125,
             longitudinal_direction="X")
    if geo == "verificar":
        s.update(width_min_m=B, width_max_m=B, h_min_m=0.60, h_max_m=0.60)
    else:
        s.update(width_min_m=1.0, width_max_m=3.0, width_step_m=0.1, h_min_m=0.40, h_max_m=1.20, h_step_m=0.05)
    req = dict(project_name="Tablazo " + c["archivo"], units=UNITS, columns=columnas(c),
               materials=dict(fc_MPa=210.0, fy_MPa=4200.0, concrete_unit_weight_kNm3=2.40),
               # verificar: 0,99 como NETA (el expediente compara P/A sin pesos); buscar: BRUTA, el diseño del motor.
               soil=dict(qadm_kPa=c["qadm_kgcm2"], pressure_basis="NETA" if geo == "verificar" else "BRUTA",
                         gamma_kNm3=1.80, Df_m=c["hf_m"]),
               search=s, strip=dict(wall_label="T", wall_thickness_m=0.30, rigid_body_declaration="CUERPO_RIGIDO"),
               top_cover=dict(explicit_mm=50.0), top_n=3)
    if combos == "exp":
        req["combination_definitions"] = definiciones()
    else:
        req["combination_set"] = "E060_E030"
        req["soil"]["allow_seismic_reduction_80pct"] = True
    return req


def main():
    datos = json.load(open(E + "/tablazo.json", encoding="utf-8"))
    cli = TestClient(app)
    salida = {}
    for k, c in datos.items():
        for combos in ("exp", "prog"):
            for geo in ("verificar", "buscar"):
                r = cli.post("/api/design-strip", json=peticion(c, combos, geo))
                salida[f"{k}:{combos}:{geo}"] = dict(status=r.status_code, body=r.json())
                print(k, combos, geo, r.status_code, flush=True)
    json.dump(salida, open(E + "/tablazo_motor.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
