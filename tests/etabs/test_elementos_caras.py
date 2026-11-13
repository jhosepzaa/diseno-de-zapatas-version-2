"""Muros entre caras en la importación de ETABS (decisión del proyectista, 2026-11-12).

En ETABS un muro llega al EJE de la columna o del muro que lo recibe, y en planta eso los superpone. Reglas:
columna en el extremo → el muro empieza en su cara; muro en T → empieza en la cara del muro continuo; esquina en
L → el más largo conserva la esquina (con igual largo, el de nombre anterior); columna en medio → el muro se parte
en dos tramos. Los valores esperados se escriben a mano con la geometría de cada caso, sin llamar al código.
"""

import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app
from etabs import asignacion
from etabs import elementos as el
from etabs.lectura import a_json, desde_json
from planta import geometria, modelo
from tests.etabs.test_elementos import _proyecto

DATOS = json.loads((Path(__file__).parent / "datos" / "placa1a_lectura.json").read_text(encoding="utf-8"))
MATRIZ_0 = (1, 0, 0, 0, 1, 0, 0, 0, 1)        # eje 2 local a lo largo de +Y: θ = 90°, bx = T3 va en Y
MATRIZ_X = (0, 1, 0, -1, 0, 0, 0, 0, 1)       # eje 2 local a lo largo de +X: θ = 0°, bx = T3 va en X


def _col(nombre, x, y, en_x, en_y):
    """Columna rectangular con en_x a lo largo de X y en_y a lo largo de Y."""
    return el.ColumnaEtabs(nombre, nombre, nombre, x, y, "R", "Rectangular", en_x, en_y, MATRIZ_X)


def _muro(pier, a, b, t):
    return el.BordeMuro(pier, pier + "-1", t, a, b)


def _proponer(columnas=(), muros=()):
    r = el.proponer_elementos(el.GeometriaEtabs(columnas=list(columnas), bordes=list(muros)), "22")
    return r, {f["elemento"]["id"]: f for f in r["elementos"]}


def _placa(por_id, k):
    e = por_id[k]["elemento"]
    return round(e["x_m"], 9), round(e["y_m"], 9), round(e["seccion"]["bx_m"], 9), e["seccion"]["by_m"]


def test_la_regla_de_columna_esta_confirmada_para_estas_pruebas():
    # La propuesta no importa columnas sin la orientación confirmada; con ETABS 22 lo está.
    c = _col("C1", 0.0, 0.0, 0.5, 0.3)
    _, por_id = _proponer([c])
    e = modelo.Elemento.model_validate(por_id["C1"]["elemento"])
    xs = [p[0] for p in e.huellas()[0]]
    assert max(xs) - min(xs) == pytest.approx(0.5)


def test_muro_que_termina_en_el_eje_de_una_columna_empieza_en_su_cara():
    # Columna 0,40 × 0,40 en (0; 0) y muro de 0,20 de (0; 0) a (5; 0): empieza en x = 0,20.
    r, por_id = _proponer([_col("C1", 0.0, 0.0, 0.4, 0.4)], [_muro("P1", (0.0, 0.0), (5.0, 0.0), 0.2)])
    assert _placa(por_id, "P1") == (2.6, 0.0, 4.8, 0.2)
    assert por_id["P1"]["origen"]["caras"] == {"inicio": "C1", "fin": None}
    assert por_id["P1"]["origen"]["largo_entre_nodos_m"] == pytest.approx(5.0)
    assert r["superposiciones"] == []
    # Por el otro extremo, y con la columna más larga en el sentido del muro: x = 5 − 0,60/2.
    r, por_id = _proponer([_col("C2", 5.0, 0.0, 0.6, 0.3)], [_muro("P1", (0.0, 0.0), (5.0, 0.0), 0.2)])
    assert _placa(por_id, "P1") == (2.35, 0.0, 4.7, 0.2) and r["superposiciones"] == []


def test_muro_en_t_empieza_en_la_cara_del_muro_continuo():
    # A vertical de 0,30 de (0; −3) a (0; 3); B de 0,20 de (0; 0) a (4; 0) termina dentro de A.
    r, por_id = _proponer(muros=[_muro("A", (0.0, -3.0), (0.0, 3.0), 0.3), _muro("B", (0.0, 0.0), (4.0, 0.0), 0.2)])
    assert _placa(por_id, "A") == (0.0, 0.0, 6.0, 0.3)               # el continuo no cambia
    assert _placa(por_id, "B") == (2.075, 0.0, 3.85, 0.2)             # de x = 0,15 a 4
    assert por_id["B"]["origen"]["caras"] == {"inicio": "A", "fin": None} and "caras" not in por_id["A"]["origen"]
    assert r["superposiciones"] == []


def test_esquina_en_l_la_conserva_el_muro_mas_largo():
    # A de (0; 0) a (0; 6), 0,30; B de (0; 0) a (3; 0), 0,25. A es más largo: B empieza en x = 0,15.
    r, por_id = _proponer(muros=[_muro("A", (0.0, 0.0), (0.0, 6.0), 0.3), _muro("B", (0.0, 0.0), (3.0, 0.0), 0.25)])
    assert _placa(por_id, "A") == (0.0, 3.0, 6.0, 0.3)
    assert _placa(por_id, "B") == (1.575, 0.0, 2.85, 0.25)
    assert r["superposiciones"] == []
    # Al revés: B de 8 m es más largo, y A empieza en y = 0,125 (medio espesor de B).
    r, por_id = _proponer(muros=[_muro("A", (0.0, 0.0), (0.0, 6.0), 0.3), _muro("B", (0.0, 0.0), (8.0, 0.0), 0.25)])
    assert _placa(por_id, "A") == (0.0, 3.0625, 5.875, 0.3) and _placa(por_id, "B") == (4.0, 0.0, 8.0, 0.25)
    assert r["superposiciones"] == []


def test_esquina_en_l_con_igual_largo_la_conserva_el_de_nombre_anterior():
    r, por_id = _proponer(muros=[_muro("M2", (0.0, 0.0), (0.0, 4.0), 0.2), _muro("M1", (0.0, 0.0), (4.0, 0.0), 0.2)])
    assert _placa(por_id, "M1") == (2.0, 0.0, 4.0, 0.2)
    assert _placa(por_id, "M2") == (0.0, 2.05, 3.9, 0.2)
    assert r["superposiciones"] == []


def test_columna_en_medio_parte_el_muro_en_dos_tramos():
    # Muro de 0,20 de (0; 0) a (6; 0); columna 0,50 (en X) × 0,30 en (2; 0): x de 1,75 a 2,25.
    r, por_id = _proponer([_col("C1", 2.0, 0.0, 0.5, 0.3)], [_muro("P1", (0.0, 0.0), (6.0, 0.0), 0.2)])
    assert "P1" not in por_id
    assert _placa(por_id, "P1-1") == (0.875, 0.0, 1.75, 0.2)
    assert _placa(por_id, "P1-2") == (4.125, 0.0, 3.75, 0.2)
    assert por_id["P1-1"]["origen"]["tramo"] == "1 de 2" and por_id["P1-2"]["origen"]["tramo"] == "2 de 2"
    assert por_id["P1-1"]["origen"]["caras"] == {"inicio": None, "fin": "C1"}
    assert por_id["P1-2"]["origen"]["caras"] == {"inicio": "C1", "fin": None}
    assert r["superposiciones"] == []


def test_muro_entero_dentro_de_una_columna_no_se_importa_y_se_dice():
    r, por_id = _proponer([_col("C1", 0.0, 0.0, 1.0, 1.0)], [_muro("P1", (-0.2, 0.0), (0.2, 0.0), 0.2)])
    assert "P1" not in por_id
    (n,) = [n for n in r["no_importados"] if n["etabs"] == "P1"]
    assert "C1" in n["motivo"]


def test_muros_que_se_cruzan_sin_terminar_uno_en_otro_siguen_superpuestos():
    r, _ = _proponer(muros=[_muro("A", (-2.0, 0.0), (2.0, 0.0), 0.2), _muro("B", (0.0, -2.0), (0.0, 2.0), 0.2)])
    assert r["superposiciones"] == [["A", "B"]]


def test_columna_girada_respecto_del_muro_queda_justo_en_contacto():
    """Con piezas giradas, «la cara» es lo justo para dejar de superponerse: se tocan sin solaparse."""
    girada = el.ColumnaEtabs("C1", "C1", "C1", 0.0, 0.0, "R", "Rectangular", 0.6, 0.3,
                             (math.cos(math.radians(30)), -math.sin(math.radians(30)), 0,
                              math.sin(math.radians(30)), math.cos(math.radians(30)), 0, 0, 0, 1))
    r, por_id = _proponer([girada], [_muro("P1", (0.0, 0.0), (4.0, 0.0), 0.25)])
    col = modelo.Elemento.model_validate(por_id["C1"]["elemento"]).huellas()[0]
    muro = modelo.Elemento.model_validate(por_id["P1"]["elemento"]).huellas()[0]
    assert r["superposiciones"] == []
    assert not geometria.convexos_se_superponen(col, muro)
    assert geometria.distancia_entre_convexos(col, muro) == pytest.approx(0.0, abs=1e-9)


# ------------------------------------------------------------- modelo real «PLACA 1a»


@pytest.fixture
def real():
    lectura = desde_json(json.loads(json.dumps(DATOS)))
    r = el.proponer_elementos(lectura.geometria, "22")
    return lectura, r, {f["elemento"]["id"]: f for f in r["elementos"]}


def test_modelo_real_solo_queda_la_columna_dentro_de_la_placa_en_l(real):
    """Antes 13 pares superpuestos; queda C18 dentro del ala de P8, una placa en L (fuera de alcance)."""
    _, r, por_id = real
    assert r["superposiciones"] == [["C18", "P8"]]
    assert len(r["elementos"]) == 30                      # P6A pasa a P6A-1 y P6A-2


def test_modelo_real_a_mano(real):
    _, _, por_id = real
    # P1C: de (0; 24,1) a (2,75; 24,1). Empieza en la cara de P1A (x = 0,30/2) y termina en la de C3, que con
    # θ = 90° lleva T2 = 0,25 a lo largo de X: x = 2,75 − 0,125.
    assert _placa(por_id, "P1C") == (round((0.15 + 2.625) / 2, 9), 24.1, round(2.625 - 0.15, 9), 0.25)
    # P1B: esquina en L con P1A (6,25 m contra 2,75 m): P1A la conserva y P1B empieza en x = 0,15.
    assert _placa(por_id, "P1B") == (1.45, 27.35, 2.6, 0.3)
    assert _placa(por_id, "P1A") == (0.0, 24.225, 6.25, 0.3)


def test_modelo_real_piezas_giradas_en_contacto_y_tramos_sobre_el_eje(real):
    lectura, r, por_id = real
    huella = {k: modelo.Elemento.model_validate(f["elemento"]).huellas()[0] for k, f in por_id.items()
              if f["elemento"]["tipo"] != "placa_L"}
    for muro, otro in [("P4", "C21"), ("P4", "C22"), ("P6A-1", "C19"), ("P6A-2", "C19"), ("P6A-2", "C20"),
                       ("P6B", "P6A-1")]:
        assert not geometria.convexos_se_superponen(huella[muro], huella[otro]), (muro, otro)
        assert geometria.distancia_entre_convexos(huella[muro], huella[otro]) == pytest.approx(0.0, abs=1e-9)
    # Los dos tramos de P6A están sobre el eje original, de (11,35; 0) a (≈12,253; 6,45): los extremos se toman
    # de los bordes de muro que da ETABS.
    puntos = sorted({p for br in lectura.geometria.bordes if br.pier == "P6A" for p in (br.a, br.b)}, key=lambda p: p[1])
    a, b = puntos[0], puntos[-1]
    largo = math.dist(a, b)
    for k in ("P6A-1", "P6A-2"):
        e = por_id[k]["elemento"]
        assert abs((e["x_m"] - a[0]) * (b[1] - a[1]) - (e["y_m"] - a[1]) * (b[0] - a[0])) / largo < 1e-9
        assert por_id[k]["origen"]["largo_entre_nodos_m"] == pytest.approx(largo, abs=2e-3)
    assert por_id["P6A-1"]["origen"]["caras"] == {"inicio": None, "fin": "C19"}
    assert por_id["P6A-2"]["origen"]["caras"] == {"inicio": "C19", "fin": "C20"}


def test_modelo_real_cada_apoyo_va_a_una_sola_pieza(real):
    """El nudo del eje de la columna queda dentro de UNA pieza: ya no hay apoyos ambiguos."""
    lectura, r, _ = real
    ids = [f["elemento"]["id"] for f in r["elementos"] if f["elemento"]["id"] != "P8"]
    p = modelo.abrir(el.aplicar_elementos(_proyecto(), r, ids))
    a = asignacion.asignar(p, lectura)
    assert a["ambiguos"] == {} and a["elementos_sin_apoyo"] == []
    assert a["por_elemento"]["C3"] == ["279"]                        # (2,75; 24,1): el nudo del eje de C3
    assert a["por_elemento"]["C19"] == ["295"]                       # (11,854; 3,6), en medio de P6A
    assert "299" in a["por_elemento"]["P1A"]                         # (0; 24,1): el nudo de la T, del muro continuo
    assert "293" in a["por_elemento"]["P6A-1"]                       # (11,35; 0): la esquina, del muro más largo


def test_rutas_importan_lo_que_antes_se_superponia(real):
    lectura, _, _ = real
    c = TestClient(app)
    lect = a_json(lectura)
    r = c.post("/api/planta/etabs/elementos/aplicar",
               json={"proyecto": _proyecto(), "lectura": lect, "elementos": ["C3", "P1A", "P1C", "C19", "P6A-1", "P6A-2"]})
    assert r.status_code == 200, r.text[:300]
    r = c.post("/api/planta/etabs/elementos/aplicar", json={"proyecto": _proyecto(), "lectura": lect, "elementos": ["C18", "P8"]})
    assert r.status_code == 422 and "superponen" in r.text
