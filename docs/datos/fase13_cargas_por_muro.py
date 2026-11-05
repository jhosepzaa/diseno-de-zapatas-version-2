"""Orden de magnitud de cargas por línea de muro y por columna aislada (fase 13). Solo lee."""
import json, re, sys, zipfile
import xml.etree.ElementTree as ET
from collections import defaultdict

# Uso: py -3 -I docs/datos/fase13_cargas_por_muro.py [ruta.F2K] [ruta.xlsx]
XLSX = (sys.argv[2] if len(sys.argv) > 2 else
        "D:/Usuarios/Documents/etabs/S17_MATERIAL UTILIZADO/S17_MATERIAL UTILIZADO/CORRECCIÓN SIGNOS X-Y.xlsx")


def leer_xlsx(ruta):
    """Lector mínimo de .xlsx (zip + XML), sin dependencias: {hoja: {celda: (valor, None, None)}}."""
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
          "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships"}
    z = zipfile.ZipFile(ruta)
    ss = [("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])))
          for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
    rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
    out = {}
    for s_ in ET.fromstring(z.read("xl/workbook.xml")).find("m:sheets", ns):
        t = rels[s_.get("{%s}id" % ns["r"])].lstrip("/")
        t = t if t.startswith("xl/") else "xl/" + t
        celdas = {}
        for c in ET.fromstring(z.read(t)).iter("{%s}c" % ns["m"]):
            v = c.find("m:v", ns)
            val = v.text if v is not None else None
            if c.get("t") == "s" and val is not None:
                val = ss[int(val)]
            celdas[c.get("r")] = (val, None, None)
        out[s_.get("name")] = celdas
    return out

G = 9.80665
F2K = sys.argv[1] if len(sys.argv) > 1 else "D:/Modelo para el programa/ARCHIVO EXPORTACIÓN.F2K"
pts, carga, dim = {}, defaultdict(lambda: defaultdict(lambda: [0.0]*6)), {}
for l in open(F2K, encoding="latin-1"):
    t = re.findall(r'"[^"]*"|\S+', l.strip())
    if t and t[0] == "POINT": pts[t[1].strip('"')] = (float(t[2])/1000, float(t[3])/1000)
    if t and t[0] == "POINTLOAD":
        q = {t[i]: float(t[i+1]) for i in range(3, len(t)-1, 2)}
        u = t[2].strip('"'); pat = t[1].strip('"')
        # F2K -> motor: P=FZ, Mx=+MY, My=-MX, Hx=FX, Hy=FY (kN, kN·m)
        carga[u][pat] = [q.get("FZ",0)/1e3, q.get("MY",0)/1e6, -q.get("MX",0)/1e6, q.get("FX",0)/1e3, q.get("FY",0)/1e3, -q.get("MZ",0)/1e6]
        if "XDIM" in q: dim[u] = (q["XDIM"]/1000, q["YDIM"]/1000)
# sismo del Excel (reacciones corregidas) -> motor con reaccion_a_carga
xl = leer_xlsx(XLSX)
def filas(h):
    rows = defaultdict(dict)
    for ref, (v, f, fa) in xl[h].items():
        m = re.match(r"([A-Z]+)(\d+)", ref); rows[int(m.group(2))][m.group(1)] = v
    return [r for k, r in sorted(rows.items()) if k >= 3]
for h, nom in (("SIGNO X", "SX"), ("SIGNO Y", "SY")):
    for r in filas(h):
        F1, F2, F3, M1, M2, M3 = (float(r[c])*G for c in ["AJ","AK","AL","AM","AN","AO"])
        carga[r["C"]][nom] = [F3, -M2, M1, -F1, -F2, -M3]
muros = {"A": (0.0, 0.0, 18.25), "E": (6.9, 0.0, 18.25), "B": (2.30, 5.65, 7.90), "D": (4.60, 5.65, 7.90), "C": (3.45, 15.85, 18.25)}
asig = {}
for u, (x, y) in pts.items():
    for m, (xm, y0, y1) in muros.items():
        if abs(x - xm) < 0.02 and y0 - 0.02 <= y <= y1 + 0.02: asig[u] = m
res = {}
for m, (xm, y0, y1) in muros.items():
    us = sorted([u for u in asig if asig[u] == m], key=lambda u: pts[u][1])
    L = y1 - y0
    cm = sum(carga[u]["CM_ABOVE"][0] for u in us); cv = sum(carga[u]["CV_ABOVE"][0] for u in us)
    sy = [carga[u]["SY"][0] for u in us]; sx = [carga[u]["SX"][0] for u in us]
    cols = [u for u in us if u in dim]
    print(f"Muro {m}: x={xm} y=[{y0},{y1}] L={L:.2f} m, {len(us)} puntos ({len(cols)} columnas)")
    print(f"   servicio CM={cm:7.1f} CV={cv:6.1f} kN -> {(cm+cv)/L:6.1f} kN/m;  ΣP(SY)={sum(sy):7.1f}  extremos SY: {sy[0]:+7.1f} / {sy[-1]:+7.1f} kN; mayor |P| SY {max(map(abs,sy)):6.1f}; mayor |P| SX {max(map(abs,sx)):6.1f}")
    pc = [(u, pts[u][1], carga[u]["CM_ABOVE"][0]+carga[u]["CV_ABOVE"][0], carga[u]["CM_ABOVE"][1]+carga[u]["CV_ABOVE"][1], carga[u]["SX"][1], carga[u]["SX"][3]) for u in cols]
    for u, y, p, mx, mxs, hxs in pc:
        print(f"     col {u:>4} y={y:5.2f} {dim[u]} P(CM+CV)={p:6.1f} kN  Mx(CM+CV)={mx:+6.2f}  Mx(SX)={mxs:+6.2f} kN·m  Hx(SX)={hxs:+6.2f} kN")
    res[m] = {"L": L, "w_serv": (cm+cv)/L}
print("Columnas fuera de muros y la escalera:")
for u in pts:
    if u not in asig:
        c = carga[u]; p = c["CM_ABOVE"][0] + c["CV_ABOVE"][0]
        print(f"   {u:>4} ({pts[u][0]:.2f};{pts[u][1]:.2f}) {dim.get(u,'escalera')} P={p:6.1f} kN  SX: P={c['SX'][0]:+6.1f} Mx={c['SX'][1]:+6.2f} Hx={c['SX'][3]:+6.1f} | SY: P={c['SY'][0]:+6.1f} My={c['SY'][2]:+6.2f} Hy={c['SY'][4]:+6.1f}")
