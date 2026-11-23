"""Evaluación con documentos externos: zapatas aisladas de Pachitea (expediente) y Aguilar (memoria privada).

Por cada zapata: (1) VERIFICAR la geometría del documento (B, L, h fijos) y (2) BUSCAR libremente.
Los datos de entrada son los del documento; lo que se dedujo se marca en 'supuestos'.
"""
import json
import sys

sys.path.insert(0, "D:/Programa diseño de zapata")
from fastapi.testclient import TestClient

from api.server import app

OUT = "C:/Users/ACER/AppData/Local/Temp/claude/9ceccb97a2895296/17ee09b3-e3fa-41b7-a6db-61799b0fa8ca/scratchpad/eval"
UNITS = dict(force="tonf", moment="tonf·m", pressure="kgf/cm²", strength="kgf/cm²", length="m", unit_weight="tonf/m³")
DEFS = [dict(name="S1", type="SERVICIO", factors={"CM": 1.0, "CV": 1.0}),
        dict(name="U1", type="FACTORIZADA", factors={"CM": 1.4, "CV": 1.7})]

CASOS = {
    # Pachitea: P servicio y Pu del documento; CM/CV deducidos de Pu = 1.4 CM + 1.7 CV (supuesto).
    "PACH_Z1": dict(PD=20.33, PL=13.17, bx=0.50, by=0.40, B=1.75, L=1.65, h=0.50,
                    soil=dict(qadm_kPa=1.41, gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05)),
    "PACH_Z2": dict(PD=23.20, PL=11.07, bx=1.05, by=0.40, B=2.10, L=1.40, h=0.50,
                    soil=dict(qadm_kPa=1.41, gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05)),
    "PACH_Z3": dict(PD=7.77, PL=9.53, bx=0.50, by=0.40, B=1.30, L=1.30, h=0.50,
                    soil=dict(qadm_kPa=1.41, gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05)),
    # Aguilar: PD y PL deducidos de los esfuerzos últimos por tipo (σcmu, σcvu) y del peso propio (supuesto).
    # Df no se da: se toma igual a h (sin relleno), como hace la memoria al sumar solo el peso de la zapata.
    "AGUILAR_P1": dict(PD=364.4, PL=90.9, bx=0.55, by=0.50, B=2.80, L=4.10, h=1.00,
                       soil=dict(qadm_kPa=6.0, gamma_kNm3=1.80, Df_m=1.00, surcharge_kPa=0.0)),
}


def peticion(c, fijar):
    search = dict(max_LB_ratio=2.0, h_step_m=0.05, B_step_m=0.05, L_step_m=0.05)
    if fijar:
        search.update(B_min_m=c["B"], B_max_m=c["B"], L_min_m=c["L"], L_max_m=c["L"], h_min_m=c["h"], h_max_m=c["h"])
    return dict(project_name="eval", units=UNITS,
                column=dict(shape="rectangular", bx_m=c["bx"], by_m=c["by"]),
                materials=dict(fc_MPa=210.0, fy_MPa=4200.0, concrete_unit_weight_kNm3=2.40),
                soil=dict(pressure_basis="BRUTA", **c["soil"]), search=search,
                load_cases=[dict(name="CM", kind="CM", P_kN=c["PD"]), dict(name="CV", kind="CV", P_kN=c["PL"])],
                combination_definitions=DEFS, top_n=3)


def main():
    cli = TestClient(app)
    salida = {}
    for k, c in CASOS.items():
        for modo in ("verificar", "buscar"):
            r = cli.post("/api/design", json=peticion(c, modo == "verificar"))
            salida[f"{k}:{modo}"] = dict(status=r.status_code, body=r.json())
            print(k, modo, r.status_code)
    json.dump(salida, open(OUT + "/aisladas.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
