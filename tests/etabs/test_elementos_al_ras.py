"""Al ras del lindero en la importación de ETABS (decisión del proyectista, 2026-11-13).

En ETABS la columna o el muro del borde se modela con el eje SOBRE el lindero; la pieza real está hacia adentro,
con su cara al ras. Con el lote declarado, la pieza se desplaza perpendicularmente al lindero lo justo para caber.
La carga no se mueve: se traslada desde el nudo de ETABS con M + P·Δ. Valores esperados escritos a mano.
"""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from etabs import asignacion
from etabs import elementos as el
from etabs.correspondencia import Correspondencia, cargas_por_tipo
from etabs.lectura import a_json, desde_json
from planta import geometria, modelo

REAL = json.loads((Path(__file__).parent / "datos" / "proyecto_final_modos.json").read_text(encoding="utf-8"))
MATRIZ_X = (0, 1, 0, -1, 0, 0, 0, 0, 1)       # eje 2 local a lo largo de +X: θ = 0°, bx = T3 va en X
LOTE = [(0.0, 0.0), (10.0, 0.0), (10.0, 8.0), (0.0, 8.0)]
EJES = [(0.0, 0.0), (6.9, 0.0), (6.9, 18.25), (0.0, 18.25)]   # el lote del edificio dibujado sobre sus ejes


def _col(nombre, x, y, en_x, en_y, apoyo=None):
    return el.ColumnaEtabs(nombre, nombre, apoyo or nombre, x, y, "R", "Rectangular", en_x, en_y, MATRIZ_X)


def _proponer(columnas=(), muros=(), lote=LOTE):
    r = el.proponer_elementos(el.GeometriaEtabs(columnas=list(columnas), bordes=list(muros)), "22", lote)
    return r, {f["elemento"]["id"]: f for f in r["elementos"]}


def _xy(f):
    return round(f["elemento"]["x_m"], 9), round(f["elemento"]["y_m"], 9)


def test_columna_con_el_eje_sobre_el_lindero_queda_al_ras():
    # Columna 0,40 (en X) × 0,25 con el eje en x = 0: sobresale 0,20 m y entra 0,20 m.
    _, por_id = _proponer([_col("C1", 0.0, 5.0, 0.4, 0.25, apoyo="17")])
    assert _xy(por_id["C1"]) == (0.2, 5.0)
    assert por_id["C1"]["origen"]["al_ras"] == {"dx_m": 0.2, "dy_m": 0.0, "punto_etabs_m": [0.0, 5.0]}
    assert por_id["C1"]["elemento"]["clave_importacion"] == "etabs:apoyo:17"
    # Por los otros tres lados.
    _, por_id = _proponer([_col("D", 10.0, 5.0, 0.4, 0.25), _col("F", 4.0, 0.0, 0.4, 0.25), _col("T", 4.0, 8.0, 0.4, 0.25)])
    assert [_xy(por_id[k]) for k in ("D", "F", "T")] == [(9.8, 5.0), (4.0, 0.125), (4.0, 7.875)]


def test_columna_de_esquina_entra_por_los_dos_linderos():
    _, por_id = _proponer([_col("C1", 0.0, 0.0, 0.4, 0.25), _col("C2", 10.0, 8.0, 0.4, 0.25)])
    assert _xy(por_id["C1"]) == (0.2, 0.125) and _xy(por_id["C2"]) == (9.8, 7.875)
    assert por_id["C1"]["origen"]["al_ras"]["dx_m"] == 0.2 and por_id["C1"]["origen"]["al_ras"]["dy_m"] == 0.125


def test_lo_que_ya_cabe_no_se_toca_ni_lleva_clave():
    _, por_id = _proponer([_col("C1", 3.0, 3.0, 0.4, 0.25), _col("C2", 0.2, 5.0, 0.4, 0.25)])
    assert _xy(por_id["C1"]) == (3.0, 3.0) and _xy(por_id["C2"]) == (0.2, 5.0)        # C2 ya está al ras
    for k in ("C1", "C2"):
        assert "al_ras" not in por_id[k]["origen"] and "clave_importacion" not in por_id[k]["elemento"]


def test_sin_lote_la_propuesta_es_la_de_siempre():
    con, _ = _proponer([_col("C1", 0.0, 5.0, 0.4, 0.25)], lote=None)
    assert _xy(con["elementos"][0]) == (0.0, 5.0) and "al_ras" not in con["elementos"][0]["origen"]
    assert not any("Al ras del lindero" in h for h in con["hipotesis"])


def test_con_el_punto_de_etabs_fuera_del_lote_no_se_adivina():
    """El eje 0,30 m fuera del lote no es «modelado sobre el lindero»: no se toca, y el proyecto lo rechazará."""
    _, por_id = _proponer([_col("C1", -0.3, 5.0, 0.4, 0.25)])
    assert _xy(por_id["C1"]) == (-0.3, 5.0) and "al_ras" not in por_id["C1"]["origen"]


def test_muro_sobre_el_lindero_entra_medio_espesor_y_el_perpendicular_no_se_mueve():
    a_lo_largo = el.BordeMuro("M1", "M1-1", 0.13, (0.0, 1.0), (0.0, 5.0))          # sobre x = 0
    perpendicular = el.BordeMuro("M2", "M2-1", 0.2, (0.0, 7.0), (3.0, 7.0))         # termina en el lindero
    _, por_id = _proponer(muros=[a_lo_largo, perpendicular])
    assert _xy(por_id["M1"]) == (0.065, 3.0) and por_id["M1"]["origen"]["al_ras"] == {"dx_m": 0.065, "dy_m": 0.0}
    assert _xy(por_id["M2"]) == (1.5, 7.0) and "al_ras" not in por_id["M2"]["origen"]


def test_primero_al_ras_y_despues_entre_caras():
    """Columna de esquina y muro sobre el lindero: la columna entra 0,20 y 0,125; el muro, 0,065, y empieza en la
    cara de la columna YA desplazada (y = 0,25), no en la de su posición de ETABS (y = 0,125)."""
    r, por_id = _proponer([_col("C1", 0.0, 0.0, 0.4, 0.25)], [el.BordeMuro("M1", "M1-1", 0.13, (0.0, 0.0), (0.0, 4.0))])
    e = por_id["M1"]["elemento"]
    assert (round(e["x_m"], 9), round(e["y_m"], 9), round(e["seccion"]["bx_m"], 9)) == (0.065, 2.125, 3.75)
    assert por_id["M1"]["origen"]["caras"] == {"inicio": "C1", "fin": None}
    assert r["superposiciones"] == []


def test_lindero_inclinado_la_pieza_queda_dentro_y_tocando():
    lote = [(0.0, 0.0), (10.0, 0.0), (10.0, 4.0), (6.0, 8.0), (0.0, 8.0)]          # chaflán a 45°
    _, por_id = _proponer([_col("C1", 8.0, 6.0, 0.4, 0.4)], lote=lote)              # el eje sobre el chaflán
    huella = modelo.Elemento.model_validate(por_id["C1"]["elemento"]).huellas()[0]
    assert geometria.convexo_dentro_de_poligono(huella, lote)
    # La esquina más saliente toca la recta x + y = 14 del chaflán.
    assert max(x + y for x, y in huella) == pytest.approx(14.0, abs=1e-9)
    d = por_id["C1"]["origen"]["al_ras"]
    assert d["dx_m"] == pytest.approx(-0.2) and d["dy_m"] == pytest.approx(-0.2)


# ------------------------------------------------------------- modelo real «Proyecto final»


def _proyecto(lote=EJES):
    return {"formato": "zapata-proyecto", "version": 2, "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
            "terreno": {"lote": {"vertices": [{"x_m": x, "y_m": y} for x, y in lote]},
                        "suelo": {"qadm_kPa": 235.0, "gamma_kNm3": 18.0, "Df_m": 1.5}}, "elementos": []}


@pytest.fixture
def real():
    return desde_json(json.loads(json.dumps(REAL)))


def test_modelo_real_sin_la_regla_no_se_podia_importar(real):
    r = el.proponer_elementos(real.geometria, "22")
    with pytest.raises(Exception, match="queda fuera del lote"):
        el.aplicar_elementos(_proyecto(), r, [f["elemento"]["id"] for f in r["elementos"]])


def test_modelo_real_con_el_lote_sobre_los_ejes_se_importa_entero(real):
    r = el.proponer_elementos(real.geometria, "22", EJES)
    ids = [f["elemento"]["id"] for f in r["elementos"]]
    por_id = {f["elemento"]["id"]: f for f in r["elementos"]}
    assert len(ids) == 37 and r["superposiciones"] == []
    p = modelo.abrir(el.aplicar_elementos(_proyecto(), r, ids))                      # el proyecto lo acepta
    # A mano: C2 (0,40 en X) en el eje A entra 0,20; C6, de esquina, además 0,125 en Y; C14, interior, no se mueve.
    assert _xy(por_id["C2"]) == (0.2, 4.4) and _xy(por_id["C6"]) == (0.2, 18.125) and _xy(por_id["C14"]) == (3.45, 14.05)
    assert _xy(por_id["C8"]) == (6.7, 4.4)
    # Los muros de 0,13 del eje A entran 0,065 y siguen entre las caras de sus columnas.
    assert por_id["MY1-2"]["elemento"]["x_m"] == pytest.approx(0.065)
    assert por_id["MY1-2"]["origen"]["caras"] == {"inicio": "C2", "fin": "C3"}
    a = asignacion.asignar(p, real)
    assert a["ambiguos"] == {} and a["elementos_sin_apoyo"] == []
    assert a["apoyos_sin_elemento"] == ["216"]                                      # el apoyo de la escalera
    assert a["por_elemento"]["C2"] == ["9"] and a["por_elemento"]["C6"] == ["29"]


def test_la_carga_se_traslada_desde_el_nudo_de_etabs_conservando_la_resultante(real):
    r = el.proponer_elementos(real.geometria, "22", EJES)
    p = modelo.abrir(el.aplicar_elementos(_proyecto(), r, [f["elemento"]["id"] for f in r["elementos"]]))
    corr = Correspondencia(CM=["Dead"], CV=["Live"])
    vista = asignacion.vista_previa(p, real, corr)
    fila = next(f for f in vista["elementos"] if f["elemento"] == "C6")
    cm = next(c for c in fila["cargas_nuevas"] if c["tipo"] == "CM")
    nudo = cargas_por_tipo(real, corr, "29")["CM"]                                   # en (0; 18,25)
    # C6 quedó en (0,20; 18,125): Mx = Mx_nudo + P·(0 − 0,20) y My = My_nudo + P·(18,25 − 18,125).
    assert cm["P_kN"] == pytest.approx(nudo.P_kN, rel=1e-12)
    assert cm["Mx_kNm"] == pytest.approx(nudo.Mx_kNm + nudo.P_kN * (0.0 - 0.2), rel=1e-9)
    assert cm["My_kNm"] == pytest.approx(nudo.My_kNm + nudo.P_kN * (18.25 - 18.125), rel=1e-9)
    assert (cm["Hx_kN"], cm["Hy_kN"]) == pytest.approx((nudo.Hx_kN, nudo.Hy_kN), rel=1e-12)


def test_rutas_la_propuesta_recibe_el_lote_en_sus_unidades(real):
    c = TestClient(app)
    lect = a_json(real)
    lote_cm = [{"x_m": x * 100, "y_m": y * 100} for x, y in EJES]
    r = c.post("/api/planta/etabs/elementos/propuesta", json={"lectura": lect, "lote": lote_cm, "unidad_longitud": "cm"})
    assert r.status_code == 200, r.text[:300]
    por_id = {f["elemento"]["id"]: f for f in r.json()["elementos"]}
    assert _xy(por_id["C2"]) == (0.2, 4.4)                                          # la propuesta va en m
    assert any("Al ras del lindero" in h for h in r.json()["hipotesis"])
    # Sin lote, la ruta responde como antes.
    r = c.post("/api/planta/etabs/elementos/propuesta", json={"lectura": lect})
    assert r.status_code == 200 and _xy(next(f for f in r.json()["elementos"] if f["elemento"]["id"] == "C2")) == (0.0, 4.4)
    # Al aplicar, el lote sale del proyecto y lo importado queda registrado con su corrimiento.
    r = c.post("/api/planta/etabs/elementos/aplicar", json={"proyecto": _proyecto(), "lectura": lect, "elementos": ["C2", "C14"]})
    assert r.status_code == 200, r.text[:300]
    c2 = next(e for e in r.json()["elementos"] if e["id"] == "C2")
    assert (c2["x_m"], c2["clave_importacion"]) == (pytest.approx(0.2), "etabs:apoyo:9")
    assert "al ras del lindero" in r.json()["registro"][-1]["justificacion"] and "C2" in r.json()["registro"][-1]["justificacion"]
