"""M9 (2026-11-23): tabla de cargas por columna al proyecto (planta/tabla_cargas.py, /api/planta/tabla-cargas)."""
import pytest
from fastapi.testclient import TestClient

from api.server import app
from planta.tabla_cargas import CONVENCION, TablaInvalida, leer

IDS = ["C1", "C2", "C3"]


def _cargas(salida, id_):
    return {c["tipo"]: c for c in next(e for e in salida["elementos"] if e["id"] == id_)["cargas"]}


def test_tabla_copiada_de_excel_con_coma_decimal_y_convencion_del_programa():
    texto = ("id\tPD\tPL\tMDx\tMDy\tMLx\tPSx\tMSx\tPSy\tMSy\tMSXy\n"
             "C1\t20,33\t13,17\t1,5\t-0,4\t0,6\t3,1\t4,2\t2,0\t5,5\t0,7\n")
    s = leer(texto, IDS, sismo_resistencia_confirmado=True)
    c = _cargas(s, "C1")
    assert c["CM"]["P_kN"] == 20.33 and c["CM"]["Mx_kNm"] == 1.5 and c["CM"]["My_kNm"] == -0.4
    assert c["CV"]["P_kN"] == 13.17 and c["CV"]["Mx_kNm"] == 0.6 and c["CV"]["My_kNm"] == 0.0
    # Sismo sin componente: la de su dirección. MSXy, el cruzado del sismo X.
    assert c["SX"]["P_kN"] == 3.1 and c["SX"]["Mx_kNm"] == 4.2 and c["SX"]["My_kNm"] == 0.7
    assert c["SY"]["P_kN"] == 2.0 and c["SY"]["My_kNm"] == 5.5 and c["SY"]["Mx_kNm"] == 0.0
    assert s["casos"] == ["CM", "CV", "SX", "SY"]
    assert "MLy" in s["columnas_ausentes"] and "MSYx" in s["columnas_ausentes"]
    assert CONVENCION in s["avisos"] and s["sin_fila"] == ["C2", "C3"]


def test_sin_sismo_no_pide_confirmacion_y_solo_crea_cm_y_cv():
    s = leer("elemento;PD;PL\nC2;100;40\n", IDS, sismo_resistencia_confirmado=False)
    assert s["casos"] == ["CM", "CV"] and set(_cargas(s, "C2")) == {"CM", "CV"}


@pytest.mark.parametrize("texto, mensaje", [
    ("id,PD,PL,PSx\nC1,1,1,1\n", "confirme que está a nivel de RESISTENCIA"),
    ("id,PL\nC1,1\n", "Falta la columna PD"),
    ("id,PD,PL,MD\nC1,1,1,1\n", "diga la componente"),
    ("id,PD,PL,Mx\nC1,1,1,1\n", "no reconocida"),
    ("id,PD,PL\nC1,1,\n", "celda vacía"),
    ("id,PD,PL\nC1,1,1\nC1,2,2\n", "dos veces"),
    ("id,PD,PL,MSx,MSXx\nC1,1,1,1,1\n", "dicen lo mismo"),
    ("id,PD,PL\nZ9,1,1\n", "Ningún id"),
])
def test_lo_que_no_se_puede_leer_sin_suponer_se_rechaza(texto, mensaje):
    with pytest.raises(TablaInvalida, match=mensaje):
        leer(texto, IDS, sismo_resistencia_confirmado=False)


def _elemento(id_):
    return {"id": id_, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0.4, "by_m": 0.4},
            "x_m": 1.0, "y_m": 1.0,
            "cargas": [{"tipo": "CM", "P_kN": 9, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"}]}


def test_la_api_devuelve_las_cargas_y_avisa_de_ids_ajenos():
    r = TestClient(app).post("/api/planta/tabla-cargas", json={
        "texto": "id,PD,PL\nC1,50,20\nX7,1,1\n", "elementos": [_elemento("C1"), _elemento("C2")]})
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["elementos"][0]["id"] == "C1" and d["elementos"][0]["cargas"][0]["P_kN"] == 50
    assert d["ids_desconocidos"] == ["X7"] and d["sin_fila"] == ["C2"]
    r = TestClient(app).post("/api/planta/tabla-cargas", json={
        "texto": "id,PD,PL,PSy\nC1,1,1,1\n", "elementos": [_elemento("C1")]})
    assert r.status_code == 422 and "RESISTENCIA" in r.text
