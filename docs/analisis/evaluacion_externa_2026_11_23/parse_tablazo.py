"""Lee las cuatro cimentaciones corridas del expediente Tablazo Norte (texto ya extraído) a JSON."""
import json
import re
import sys

D = "C:/Users/ACER/AppData/Local/Temp/claude/9ceccb97a2895296/17ee09b3-e3fa-41b7-a6db-61799b0fa8ca/scratchpad/expedientes/tablazo"
OUT = "C:/Users/ACER/AppData/Local/Temp/claude/9ceccb97a2895296/17ee09b3-e3fa-41b7-a6db-61799b0fa8ca/scratchpad/eval/tablazo.json"
NUM = r"(-?\d+(?:\.\d+)?)"


def fila(t, etiqueta, desde=0):
    m = re.compile(re.escape(etiqueta) + r"[^\n]*?" + r"\s+".join([NUM] * 6)).search(t, desde)
    return [float(x) for x in m.groups()], m.end()


def uno(t, patron, desde=0):
    m = re.compile(patron).search(t, desde)
    return (float(m.group(1)), m.end()) if m else (None, desde)


def lee(nombre):
    t = open(f"{D}/{nombre}.txt", encoding="utf-8").read()
    r = {"archivo": nombre}
    r["qadm_kgcm2"], _ = uno(t, r"adm = " + NUM + r" Kg/cm2")
    r["hf_m"], _ = uno(t, r"hf= " + NUM + r" m")
    r["x_m"] = [0.0] + [uno(t, rf"x{i}= " + NUM + r" m")[0] for i in range(1, 6)]
    r["b_m"] = [uno(t, rf"b{i}= " + NUM + r" m")[0] for i in range(1, 7)]
    r["h_m"] = [uno(t, rf"h{i}= " + NUM + r" m")[0] for i in range(1, 7)]
    p = 0
    r["PD"], p = fila(t, "PD (Tn)", p)
    r["PL"], p = fila(t, "PL (Tn)", p)
    r["MD_long"], p = fila(t, "MD Tn-m)", p)
    r["ML_long"], p = fila(t, "ML Tn-m)", p)
    r["MS_long"], p = fila(t, "MS (Tn-m)", p)
    r["PS_long"], p = fila(t, "PS (Tn)", p)
    r["MD_trans"], p = fila(t, "MD (Tn-m)", p)
    r["ML_trans"], p = fila(t, "ML Tn-m)", p)
    r["MS_trans"], p = fila(t, "MS (Tn-m)", p)
    r["PS_trans"], p = fila(t, "PS (Tn)", p)
    m = re.search(r"Dimensiones Finales\s*L= " + NUM + r" m\s*B= " + NUM + r" m", t)
    r["L_final_m"], r["B_final_m"] = float(m.group(1)), float(m.group(2))
    r["presion_servicio_max_tm2"] = [float(x) for x in re.findall(r"máx= " + NUM + r" Tn/m2 <", t)]
    m = re.search(r"Presión de Diseño u= " + NUM + r" Tn/m2 " + NUM, t)
    r["sigma_u_tm2"], r["w_u_tm"] = float(m.group(1)), float(m.group(2))
    r["M_apoyos_tm"] = [float(x) for x in re.findall(r"M2=" + NUM, t)]
    r["M_tramos_tm"] = [float(x) for x in re.findall(r"M12=" + NUM, t)]
    r["viga_bw_m"], _ = uno(t, r"bw= " + NUM + r" m")
    r["viga_h_m"], _ = uno(t, r"h= " + NUM + r" m\nDIMENSIONAMIENTO")
    r["ala_h_cm"], _ = uno(t, r"h= " + NUM + r" cm\nb=")
    r["corte_ala_Vu_kg"], _ = uno(t, r"Vu= " + NUM + r" Kg\nLa fuerza de corte")
    r["acero_long"] = re.findall(r"Usar (\d+)\s+Nº\s*6\s*\(3/4\"\)\s*\(As=([\d.]+) cm2\)", t)
    m = re.search(r"DIRECCION TRANSVERSAL.*?Mu = " + NUM + r" Tn-m.*?As = " + NUM + r" cm².*?Asmín = " + NUM
                  + r" cm2.*?Usar 1\s+Nº 5 \(5/8\"\)@ " + NUM + " cm", t, re.S)
    r["transversal"] = dict(Mu_tm=float(m.group(1)), As_cm2=float(m.group(2)), Asmin_cm2=float(m.group(3)),
                            barra='5/8"', s_cm=float(m.group(4)))
    m = re.search(r"Vu= " + NUM + r" Kg \( a una distancia d", t)
    r["viga_Vu_kg"] = float(m.group(1))
    m = re.search(r"Usar Estribos ([^\n]+)", t)
    r["estribos"] = m.group(1).strip()
    return r


def main():
    datos = {n: lee(n) for n in ("b01cc", "b01cc2", "b02aa", "b02cc")}
    json.dump(datos, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for k, v in datos.items():
        print(k, v["qadm_kgcm2"], v["L_final_m"], v["B_final_m"], v["sigma_u_tm2"], v["M_tramos_tm"], v["transversal"],
              v["estribos"][:40], v["acero_long"][:1])


if __name__ == "__main__":
    main()
