"""Importación de columnas y placas desde la geometría de ETABS 22, con la lectura real del modelo
«MOD 01 1908 V1 PLACA 1a». Las medidas esperadas se reconstruyen a mano desde los datos crudos
(T3, T2, matriz de ejes locales, bordes de muro)."""

import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from etabs import elementos as el
from etabs.lectura import a_json, desde_json
from planta import modelo

DATOS = json.loads((Path(__file__).parent / "datos" / "placa1a_lectura.json").read_text(encoding="utf-8"))


@pytest.fixture
def lectura():
    return desde_json(json.loads(json.dumps(DATOS)))


@pytest.fixture
def propuesta(lectura):
    r = el.proponer_elementos(lectura.geometria, "22")
    return r, {f["elemento"]["id"]: f["elemento"] for f in r["elementos"]}


def test_orientacion_confirmada_con_fisica():
    ok, motivo = el.orientacion_confirmada("22")
    assert ok and "22.0.0" in motivo
    assert not el.orientacion_confirmada("16")[0]


def test_una_regla_de_orientacion_equivocada_no_se_confirma(monkeypatch):
    monkeypatch.setattr(el, "seccion_columna", lambda T3, T2, m: (T2, T3, math.degrees(math.atan2(m[4], m[1])) % 360))
    ok, motivo = el.orientacion_confirmada("22")
    assert not ok and "U1" in motivo


def test_columna_girada_a_mano(lectura, propuesta):
    _, por_id = propuesta
    c3 = next(c for c in lectura.geometria.columnas if c.etiqueta == "C3")
    assert (c3.T3_m, c3.T2_m) == (0.4, 0.25)
    # Eje 2 local = columna 2 de la matriz: (0, 1, 0) → +Y, θ = 90°.
    assert (c3.matriz[1], c3.matriz[4]) == pytest.approx((0.0, 1.0), abs=1e-12)
    e = por_id["C3"]
    assert (e["theta_deg"], e["seccion"]["bx_m"], e["seccion"]["by_m"]) == (90.0, 0.4, 0.25)
    xs = [p[0] for h in modelo.Elemento.model_validate(e).huellas() for p in h]
    assert max(xs) - min(xs) == pytest.approx(0.25)          # a lo largo de X va T2


def test_placas_a_mano(propuesta):
    _, por_id = propuesta
    # De (0; 24,1) a (2,75; 24,1), PL25. Entre caras (2026-11-12): de la de P1A (x = 0,15) a la de C3
    # (x = 2,75 − 0,25/2); el detalle de esa regla está en test_elementos_caras.py.
    p1c = por_id["P1C"]
    assert (p1c["x_m"], p1c["y_m"], p1c["theta_deg"]) == pytest.approx((1.3875, 24.1, 0.0))
    assert (p1c["seccion"]["bx_m"], p1c["seccion"]["by_m"]) == pytest.approx((2.475, 0.25))
    # Inclinada: de (11,35; 0) a (12,253; 6,45). C19 en medio la parte en P6A-1 y P6A-2; el largo entre nodos
    # se conserva en el origen.
    origen = next(f["origen"] for f in propuesta[0]["elementos"] if f["elemento"]["id"] == "P6A-1")
    assert origen["largo_entre_nodos_m"] == pytest.approx(math.hypot(12.253 - 11.35, 6.45), abs=2e-3)
    assert por_id["P6A-1"]["theta_deg"] == pytest.approx(math.degrees(math.atan2(6.45, 12.253 - 11.35)), abs=0.05)
    p8 = por_id["P8"]                                         # en L: esquina (0; 0), 1,50 en X y 6,45 en Y
    assert p8["tipo"] == "placa_L" and (p8["x_m"], p8["y_m"]) == pytest.approx((0.0, 0.0))
    alas = sorted((round(a["bx_m"], 9), round(a["by_m"], 9)) for a in p8["seccion"]["alas"])
    assert alas == [(0.3, 6.45), (1.5, 0.3)]


def test_lo_que_no_se_importa_lleva_su_motivo(propuesta):
    r, por_id = propuesta
    motivos = {n["etabs"]: n["motivo"] for n in r["no_importados"]}
    assert {"C2", "C6", "P3"} <= set(motivos) and "C2" not in por_id
    assert "rectangulares" in motivos["C2"] and "no la convierte" in motivos["C2"]


def test_superposiciones_reales_del_edificio(propuesta):
    """Muros entre caras (2026-11-12): de los 13 pares solo queda C18 dentro del ala de P8, placa en L."""
    r, _ = propuesta
    assert r["superposiciones"] == [["C18", "P8"]]


def _proyecto(unidades=None, escala=1.0):
    v = [(-1, -1), (16, -1), (16, 29), (-1, 29)]
    datos = {"formato": "zapata-proyecto", "version": 2, "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
             "terreno": {"lote": {"vertices": [{"x_m": x * escala, "y_m": y * escala} for x, y in v]},
                         "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5 * escala}},
             "elementos": []}
    if unidades:
        datos["unidades"] = unidades
    return datos


def test_aplicar_columnas_y_negarse_a_superponer(propuesta):
    r, _ = propuesta
    columnas = [f["elemento"]["id"] for f in r["elementos"] if f["elemento"]["tipo"] == "columna"]
    p = el.aplicar_elementos(_proyecto(), r, columnas)
    assert sorted(e["id"] for e in p["elementos"]) == sorted(columnas)
    with pytest.raises(Exception, match="se superponen"):
        el.aplicar_elementos(_proyecto(), r, ["C18", "P8"])
    with pytest.raises(ValueError, match="no se reemplazan"):
        el.aplicar_elementos(p, r, ["C3"])


def test_aplicar_en_centimetros(propuesta):
    r, _ = propuesta
    p = el.aplicar_elementos(_proyecto({"length": "cm"}, escala=100), r, ["C3"])
    (c3,) = p["elementos"]
    assert (c3["x_m"], c3["y_m"], c3["seccion"]["bx_m"]) == pytest.approx((275.0, 2410.0, 40.0))


def test_rutas(lectura):
    c = TestClient(app)
    lect = a_json(lectura)
    r = c.post("/api/planta/etabs/elementos/propuesta", json={"lectura": lect})
    assert r.status_code == 200 and len(r.json()["elementos"]) == 30
    r = c.post("/api/planta/etabs/elementos/aplicar", json={"proyecto": _proyecto(), "lectura": lect, "elementos": ["C18", "P8"]})
    assert r.status_code == 422 and "superponen" in r.text
    r = c.post("/api/planta/etabs/elementos/aplicar", json={"proyecto": _proyecto(), "lectura": lect, "elementos": ["C10", "C11"]})
    assert r.status_code == 200 and len(r.json()["elementos"]) == 2


def test_placa_en_l_con_el_ala_hacia_menos_y_a_mano():
    """Esquina en (5; 5), un tramo hasta (7; 5) y el otro hasta (5; 2): el ala va hacia −Y."""
    geo = el.GeometriaEtabs(bordes=[
        el.BordeMuro("PX", "a1", 0.2, (5.0, 5.0), (6.0, 5.0)), el.BordeMuro("PX", "a2", 0.2, (6.0, 5.0), (7.0, 5.0)),
        el.BordeMuro("PX", "a3", 0.2, (5.0, 5.0), (5.0, 3.5)), el.BordeMuro("PX", "a4", 0.2, (5.0, 3.5), (5.0, 2.0))])
    ((f,),) = [el.proponer_elementos(geo, "22")["elementos"]]
    e = modelo.Elemento.model_validate(f["elemento"])
    ys = [p[1] for h in e.huellas() for p in h]
    xs = [p[0] for h in e.huellas() for p in h]
    assert (min(ys), max(ys)) == pytest.approx((2.0, 5.1)) and (min(xs), max(xs)) == pytest.approx((4.9, 7.0))


def test_seccion_no_rectangular_no_se_importa_aunque_traiga_medidas():
    c = el.ColumnaEtabs("1", "CX", "9", 1.0, 1.0, "CL", "Concrete_L", 0.7, 0.7, (0, 1, 0, 0, 0, 1, 1, 0, 0))
    r = el.proponer_elementos(el.GeometriaEtabs(columnas=[c]), "22")
    assert r["elementos"] == [] and r["no_importados"][0]["etabs"] == "CX"
