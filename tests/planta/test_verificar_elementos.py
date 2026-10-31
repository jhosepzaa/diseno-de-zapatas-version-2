"""POST /api/planta/elementos/verificar: consulta de edición de la pestaña 02, sin 422."""

from fastapi.testclient import TestClient

from api.server import app

C = TestClient(app)
LOTE = [{"x_m": 0, "y_m": 0}, {"x_m": 10, "y_m": 0}, {"x_m": 10, "y_m": 5}, {"x_m": 5, "y_m": 5},
        {"x_m": 5, "y_m": 10}, {"x_m": 0, "y_m": 10}]          # en L: la muesca es [5, 10] × [5, 10]


def _col(i, x, y, b=0.4):
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": b, "by_m": b}, "x_m": x, "y_m": y}


def _post(lote, elementos):
    r = C.post("/api/planta/elementos/verificar", json={"lote": lote, "elementos": elementos, "unidades": {}})
    assert r.status_code == 200, r.text
    return {e["id"]: e for e in r.json()["elementos"]}


def test_dentro_fuera_y_superpuestos():
    r = _post(LOTE, [_col("A", 2, 2), _col("B", 7, 7), _col("C", 2.3, 2), _col("D", 9.9, 2)])
    assert r["A"] == {"id": "A", "dentro_del_lote": True, "superpuesto_con": ["C"]}
    assert r["B"]["dentro_del_lote"] is False                       # en la muesca
    assert r["C"]["superpuesto_con"] == ["A"]
    assert r["D"]["dentro_del_lote"] is False                       # asoma por x = 10


def test_sin_lote_o_con_lote_incompleto_no_hay_422():
    assert _post(None, [_col("A", 2, 2)])["A"]["dentro_del_lote"] is None
    assert _post(LOTE[:2], [_col("A", 2, 2)])["A"]["dentro_del_lote"] is None
    pajarita = [{"x_m": 0, "y_m": 0}, {"x_m": 10, "y_m": 10}, {"x_m": 10, "y_m": 0}, {"x_m": 0, "y_m": 10}]
    assert _post(pajarita, [_col("A", 2, 2)])["A"]["dentro_del_lote"] is None


def test_elemento_a_medio_escribir_se_informa_sin_romper_los_demas():
    malo = {"id": "X", "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0, "by_m": 0}, "x_m": 2, "y_m": 2}
    r = _post(LOTE, [malo, _col("A", 2, 2)])
    assert r["X"]["dentro_del_lote"] is None and r["X"]["error"]
    assert r["A"] == {"id": "A", "dentro_del_lote": True, "superpuesto_con": []}


def test_tocarse_no_es_superponerse_y_placa_en_l():
    placa = {"id": "P", "tipo": "placa_L", "x_m": 3, "y_m": 3, "seccion": {"forma": "L", "alas": [
        {"cx_m": 1.0, "bx_m": 2.0, "by_m": 0.25}, {"cy_m": 1.0, "bx_m": 0.25, "by_m": 2.0}]}}
    r = _post(LOTE, [_col("A", 2, 2), _col("B", 2.4, 2), placa])
    assert r["A"]["superpuesto_con"] == [] and r["P"]["dentro_del_lote"] is True
