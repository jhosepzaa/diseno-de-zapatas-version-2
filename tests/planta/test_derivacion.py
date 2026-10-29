"""Petición derivada de los elementos y del lote (C2, nota 1 de la revisión de C0).

Las holguras esperadas se calculan a mano: lote 12 × 10 m, columnas de 0,45 m."""

import copy
import json

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.server import app
from planta import derivacion, modelo, unidades

SUELO = {"qadm_kPa": 220.0, "gamma_kNm3": 18.0, "Df_m": 1.0}
MATERIALES = {"fc_MPa": 21.0, "fy_MPa": 420.0}
CARGAS = [{"tipo": "CM", "P_kN": 1000.0, "Mx_kNm": 80.0}, {"tipo": "CV", "P_kN": 600.0, "Mx_kNm": 50.0},
          {"tipo": "SX", "P_kN": 150.0, "Mx_kNm": 650.0}, {"tipo": "SY", "P_kN": 100.0, "My_kNm": 500.0}]
CONECTADA = {"analysis_model": "CUERPO_RIGIDO", "couple_transfer_mode": "EQUILIBRIO_EN_CIMENTACION",
             "beam": {"b_m": 0.35, "h_m": 1.0, "d_m": 0.9, "support_mode": "SIN_APOYO", "self_weight_mode": "DESPRECIADO"},
             "search": {"auto_ranges": True}}


def _col(i, x, y, theta=0.0, bx=0.45, by=0.45, cargas=True):
    forma = "cuadrada" if bx == by else "rectangular"
    return {"id": i, "tipo": "columna", "seccion": {"forma": forma, "bx_m": bx, "by_m": by},
            "x_m": x, "y_m": y, "theta_deg": theta, "cargas": copy.deepcopy(CARGAS) if cargas else []}


def _proyecto(elementos, grupos=()):
    return {
        "formato": "zapata-proyecto", "version": 2, "materiales": MATERIALES,
        "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 12, "y_m": 0},
                                          {"x_m": 12, "y_m": 10}, {"x_m": 0, "y_m": 10}]}, "suelo": SUELO},
        "elementos": elementos, "grupos": list(grupos),
    }


def _grupo(gid, tipologia, miembros, peticion):
    return {"id": gid, "tipologia": tipologia, "miembros": miembros,
            "propuesta": {"origen": "proyectista"}, "peticion": peticion}


def _efectiva(datos, tipologia, miembros, base):
    p = modelo.abrir(_proyecto(datos))
    return derivacion.peticion_efectiva(p, tipologia, miembros, base)


def test_combinada_linderos_desde_el_lote_a_mano():
    pet = _efectiva([_col("C2", 6.5, 5), _col("C3", 9.5, 5)], "combinada", ["C2", "C3"], {"search": {}})
    assert pet["site_limits"] == pytest.approx({
        "start_clearance_m": 6.5 - 0.225,          # cara izquierda de C2 a x = 0
        "end_clearance_m": 12 - 9.5 - 0.225,       # cara derecha de C3 a x = 12
        "side_neg_clearance_m": 5 - 0.225,         # caras inferiores a y = 0
        "side_pos_clearance_m": 10 - 5 - 0.225,
    })
    assert [c["distance_from_first_m"] for c in pet["columns"]] == [0.0, 3.0]
    assert [c["transverse_offset_m"] for c in pet["columns"]] == [0.0, 0.0]
    assert [c["label"] for c in pet["columns"]] == ["C2", "C3"]
    assert pet["combination_set"] == "E060_E030"
    assert [c["name"] for c in pet["columns"][0]["load_cases"]] == ["CM", "CV", "SX", "SY"]
    assert pet["soil"]["qadm_kPa"] == 220.0


def test_combinada_en_y_y_desalineada():
    pet = _efectiva([_col("A", 3, 2), _col("B", 3.4, 6)], "combinada", ["A", "B"],
                    {"search": {"longitudinal_direction": "Y"}})
    assert [c["distance_from_first_m"] for c in pet["columns"]] == pytest.approx([0.0, 4.0])
    assert [c["transverse_offset_m"] for c in pet["columns"]] == pytest.approx([0.0, 0.4])
    # Lindero lateral −X: el más restrictivo es el de A (x = 3 − 3 = 0); la cara más saliente
    # hacia −X es la de A, en 2,775. Holgura 2,775.
    assert pet["site_limits"]["side_neg_clearance_m"] == pytest.approx(2.775)
    # +X: lindero en 12; cara más saliente, la de B en 3,625 → 8,375.
    assert pet["site_limits"]["side_pos_clearance_m"] == pytest.approx(8.375)
    assert pet["site_limits"]["start_clearance_m"] == pytest.approx(2 - 0.225)


def test_conectada_a_mano_y_lindero_del_otro_lado():
    pet = _efectiva([_col("C1", 1.0, 5), _col("C2", 6.5, 5)], "conectada", ["C1", "C2"], CONECTADA)
    assert pet["longitudinal_axis"] == "X" and pet["axis_distance_m"] == pytest.approx(5.5)
    assert pet["anchor"] == pytest.approx({"edge": "X_MIN", "face_clearance_m": 1.0 - 0.225})
    assert pet["site_limits"]["end_clearance_m"] == pytest.approx(12 - 6.5 - 0.225)
    assert pet["site_limits"]["start_clearance_m"] is None
    assert pet["exterior"]["label"] == "C1" and pet["interior"]["label"] == "C2"
    # Lindero en x = 12: la interior queda a −X.
    pet = _efectiva([_col("C1", 11.0, 5), _col("C2", 5.5, 5)], "conectada", ["C1", "C2"], CONECTADA)
    assert pet["anchor"]["edge"] == "X_MAX"
    assert pet["anchor"]["face_clearance_m"] == pytest.approx(12 - 11 - 0.225)
    # Viga en Y.
    pet = _efectiva([_col("C1", 6, 0.5), _col("C2", 6, 6)], "conectada", ["C1", "C2"], CONECTADA)
    assert (pet["longitudinal_axis"], pet["anchor"]["edge"]) == ("Y", "Y_MIN")
    assert pet["anchor"]["face_clearance_m"] == pytest.approx(0.5 - 0.225)


@pytest.mark.parametrize("elementos,miembros,mensaje", [
    ([_col("C1", 1, 5), _col("C2", 6.5, 5.3)], ["C1", "C2"], "recta paralela"),
    ([_col("C1", 1, 5, theta=30), _col("C2", 6.5, 5)], ["C1", "C2"], "girada 30"),
    ([_col("C1", 1, 5), _col("C2", 6.5, 5, cargas=False)], ["C1", "C2"], "no tienen cargas"),
])
def test_conectada_fuera_de_alcance(elementos, miembros, mensaje):
    with pytest.raises(derivacion.DerivacionImposible, match=mensaje):
        _efectiva(elementos, "conectada", miembros, CONECTADA)


def test_columna_girada_90_intercambia_lados():
    pet = _efectiva([_col("C1", 5, 5, theta=90, bx=0.3, by=0.6)], "aislada", ["C1"], {})
    assert (pet["column"]["bx_m"], pet["column"]["by_m"]) == (0.6, 0.3)
    assert pet["column"]["shape"] == "rectangular"


def test_tipos_de_carga_distintos_en_un_grupo():
    b = _col("C3", 9.5, 5)
    b["cargas"] = b["cargas"][:2]
    with pytest.raises(derivacion.DerivacionImposible, match="mismos tipos"):
        _efectiva([_col("C2", 6.5, 5), b], "combinada", ["C2", "C3"], {"search": {}})


def test_orden_de_los_miembros_de_la_combinada():
    with pytest.raises(derivacion.DerivacionImposible, match="orden"):
        _efectiva([_col("C2", 6.5, 5), _col("C3", 9.5, 5)], "combinada", ["C3", "C2"], {"search": {}})


# --------------------------------------------- una sola fuente de verdad: 422


def _proyecto_con_grupo():
    elementos = [_col("C2", 6.5, 5), _col("C3", 9.5, 5)]
    p = modelo.abrir(_proyecto(elementos))
    pet = derivacion.peticion_efectiva(p, "combinada", ["C2", "C3"], {"search": {"auto_ranges": True}})
    return _proyecto(elementos, [_grupo("G1", "combinada", ["C2", "C3"], pet)])


def test_proyecto_coherente_abre():
    datos = _proyecto_con_grupo()
    p = modelo.abrir(datos)
    assert p.grupos[0].peticion == datos["grupos"][0]["peticion"]


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda d: d["elementos"][1].update(x_m=9.0), "distance_from_first_m"),
    (lambda d: d["elementos"][0]["cargas"][0].update(P_kN=999.0), "load_cases"),
    (lambda d: d["elementos"][0]["seccion"].update(forma="rectangular", bx_m=0.5), "bx_m"),
    (lambda d: [d["terreno"]["lote"]["vertices"][i].update(x_m=13) for i in (1, 2)], "site_limits"),
    (lambda d: d["elementos"][1].update(y_m=5.2), "transversales relativas"),
    (lambda d: d["grupos"][0]["peticion"]["columns"][0].update(label="X"), "label"),
])
def test_si_la_peticion_no_casa_con_los_elementos_422(cambio, mensaje):
    datos = _proyecto_con_grupo()
    cambio(datos)
    with pytest.raises(ValidationError, match=mensaje):
        modelo.abrir(datos)
    r = TestClient(app).post("/api/planta/proyecto/abrir", json=datos)
    assert r.status_code == 422 and "no casa" in json.dumps(r.json(), ensure_ascii=False)
    if mensaje != "label":
        # Regenerar escribe lo derivado encima y el proyecto vuelve a abrir.
        r = TestClient(app).post("/api/planta/proyecto/regenerar", json=datos)
        assert r.status_code == 200, r.json()
        modelo.abrir(r.json())


def test_regenerar_conserva_lo_que_es_del_grupo():
    datos = _proyecto_con_grupo()
    datos["grupos"][0]["peticion"]["search"]["h_max_m"] = 1.1
    datos["elementos"][1]["x_m"] = 9.0
    nuevo = unidades.regenerar_peticiones(datos)
    pet = nuevo["grupos"][0]["peticion"]
    assert pet["search"]["h_max_m"] == 1.1 and pet["search"]["auto_ranges"] is True
    assert pet["columns"][1]["distance_from_first_m"] == pytest.approx(2.5)


def test_regenerar_conserva_la_linea_de_referencia_transversal():
    """La recta de referencia de `transverse_offset_m` es del grupo, no de los elementos."""
    datos = _proyecto_con_grupo()
    for c in datos["grupos"][0]["peticion"]["columns"]:
        c["transverse_offset_m"] += 0.3
    modelo.abrir(datos)                     # solo cuenta la posición relativa
    datos["elementos"][1]["y_m"] = 5.1
    pet = unidades.regenerar_peticiones(datos)["grupos"][0]["peticion"]
    assert [c["transverse_offset_m"] for c in pet["columns"]] == pytest.approx([0.3, 0.4])
