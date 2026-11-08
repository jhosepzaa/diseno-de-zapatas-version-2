"""Correspondencia de casos, asignación por coordenadas y vista previa (C1), con la lectura real
del modelo «MOD 01 1908 V1 PLACA 1a». Lo esperado se reconstruye a mano desde las reacciones
crudas, sin llamar a la conversión ni a la suma que se prueban."""

import json
from pathlib import Path

import pytest

from etabs import asignacion
from etabs import correspondencia as co
from etabs.conversion import CargaZapata
from etabs.lectura import desde_json
from planta import modelo

DATOS = json.loads((Path(__file__).parent / "datos" / "placa1a_lectura.json").read_text(encoding="utf-8"))
DECLARADA = co.Correspondencia(CM=["CM"], CV=["CV"], SX=["Sismox"], SY=["Sismoy"])


@pytest.fixture
def lectura():
    return desde_json(json.loads(json.dumps(DATOS)))


def _crudo(L, apoyo, caso):
    (v,) = L.reacciones[(apoyo, caso)]
    return v.reaccion


# ------------------------------------------------------------ correspondencia


def test_la_propuesta_es_la_del_proyectista(lectura):
    p = co.proponer(lectura)
    assert p["propuesta"] == {"CM": ["CM"], "CV": ["CV"], "SX": ["Sismox"], "SY": ["Sismoy"]}
    assert "Peso Propio" in p["motivos"]["CM"]
    assert co.validar(lectura, DECLARADA) == []


@pytest.mark.parametrize("corr,mensaje", [
    (co.Correspondencia(CM=["CM", "Carga Muerta"]), "dos veces"),
    (co.Correspondencia(CM=["CM"], SX=["SDX AMP"]), "envolvente"),
    (co.Correspondencia(CM=["Comb1"]), "factorizada"),
    (co.Correspondencia(CM=["CM"], SX=["ESPXX_Masa_Y+"]), "espectro"),
    (co.Correspondencia(CM=["NoExiste"]), "no existe"),
    (co.Correspondencia(CM=["CM"], CV=["CM"]), "dos veces"),
])
def test_correspondencias_invalidas(lectura, corr, mensaje):
    assert any(mensaje in e for e in co.validar(lectura, corr))
    with pytest.raises(ValueError):
        co.cargas_por_tipo(lectura, corr, "278")


def test_cm_es_muerta_mas_peso_propio_a_mano(lectura):
    c = co.cargas_por_tipo(lectura, DECLARADA, "278")["CM"]
    m, pp = _crudo(lectura, "278", "Carga Muerta"), _crudo(lectura, "278", "Peso Propio")
    assert c.P_kN == pytest.approx(m.F3 + pp.F3)
    assert c.Mx_kNm == pytest.approx(-(m.M2 + pp.M2))
    assert c.My_kNm == pytest.approx(m.M1 + pp.M1)
    s = co.cargas_por_tipo(lectura, DECLARADA, "278")["SX"]
    r = _crudo(lectura, "278", "Sismox")
    assert (s.P_kN, s.Mx_kNm, s.Hx_kN) == pytest.approx((r.F3, -r.M2, -r.F1))


# -------------------------------------------------------------- asignación

EN_X0 = lambda L: sorted(a.nombre for a in L.apoyos if abs(a.x_m) < 1e-6 and 21.1 - 1e-6 <= a.y_m <= 24.1 + 1e-6)


def _proyecto(elementos, criterios=None):
    return modelo.abrir({
        "formato": "zapata-proyecto", "version": 2, "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "terreno": {"lote": {"vertices": [{"x_m": -1, "y_m": -1}, {"x_m": 16, "y_m": -1},
                                          {"x_m": 16, "y_m": 29}, {"x_m": -1, "y_m": 29}]},
                    "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5}},
        "elementos": elementos, "criterios": criterios or {},
    })


def _col(i, x, y, cargas=(), b=0.4):
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": b, "by_m": b},
            "x_m": x, "y_m": y, "cargas": list(cargas)}


PLACA = {"id": "P1", "tipo": "placa", "seccion": {"bx_m": 0.25, "by_m": 3.0}, "x_m": 0.0, "y_m": 22.6}


def test_asignacion_tolerancia_y_lo_que_no_casa(lectura):
    p = _proyecto([_col("C1", 5.75, 27.35), _col("C2", 2.75, 24.14), _col("C3", 9.36, 20.35), PLACA])
    a = asignacion.asignar(p, lectura)
    assert a["tolerancia_m"] == 0.05
    assert a["por_elemento"]["C1"] == ["278"]
    assert a["por_elemento"]["C2"] == ["279"]                 # a 4 cm: casa
    assert "C3" in a["elementos_sin_apoyo"]                   # a 6 cm de 282: no casa
    assert "282" in a["apoyos_sin_elemento"]                  # y no se asigna al más cercano
    assert a["por_elemento"]["P1"] == EN_X0(lectura)
    assert len(a["por_elemento"]["P1"]) >= 7
    con_tol = asignacion.asignar(_proyecto([_col("C3", 9.36, 20.35)], {"tolerancia_asignacion_etabs_m": 0.07}), lectura)
    assert con_tol["por_elemento"]["C3"] == ["282"]


def test_apoyo_ambiguo_no_se_asigna(lectura):
    # Dos columnas pequeñas que no se tocan, a 3 cm a cada lado del apoyo 278 en (5,75; 27,35).
    p = _proyecto([_col("CA", 5.72, 27.35, b=0.05), _col("CB", 5.78, 27.35, b=0.05)])
    a = asignacion.asignar(p, lectura)
    assert a["ambiguos"]["278"] == ["CA", "CB"]
    assert a["por_elemento"] == {} and sorted(a["elementos_sin_apoyo"]) == ["CA", "CB"]


def test_suma_de_la_placa_respecto_de_su_punto_a_mano(lectura):
    p = _proyecto([PLACA])
    vista = asignacion.vista_previa(p, lectura, DECLARADA)
    (fila,) = vista["elementos"]
    cm = next(c for c in fila["cargas_nuevas"] if c["tipo"] == "CM")
    P = Mx = My = 0.0
    apoyos = {a.nombre: a for a in lectura.apoyos}
    for n in EN_X0(lectura):
        for caso in ("Carga Muerta", "Peso Propio"):
            r = _crudo(lectura, n, caso)
            P += r.F3
            Mx += -r.M2 + r.F3 * (apoyos[n].x_m - 0.0)
            My += r.M1 + r.F3 * (apoyos[n].y_m - 22.6)
    assert (cm["P_kN"], cm["Mx_kNm"], cm["My_kNm"]) == pytest.approx((P, Mx, My))
    assert fila["estado"] == "nuevo" and "P12-1" in fila["nota"]
    assert cm["etabs"] == {"version": "22", "archivo": DATOS["archivo"], "casos": ["CM"], "apoyos": EN_X0(lectura)}


def test_traslado_simple_a_mano():
    c = CargaZapata(P_kN=100, Mx_kNm=0, My_kNm=0, Hx_kN=1, Hy_kN=0, torsion_kNm=0)
    t = asignacion.trasladar([(1.0, 0.0, c), (3.0, 0.0, c)], 1.5, 0.0)
    # 100 a −0,5 y 100 a +1,5 del punto: Mx = 100·(−0,5) + 100·1,5 = 100.
    assert (t.P_kN, t.Mx_kNm, t.My_kNm, t.Hx_kN) == (200, 100, 0, 2)


def test_vista_previa_y_aplicar(lectura):
    manual = [{"tipo": "CM", "P_kN": 1.0}]
    datos = {
        "formato": "zapata-proyecto", "version": 2, "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "terreno": {"lote": {"vertices": [{"x_m": -1, "y_m": -1}, {"x_m": 16, "y_m": -1},
                                          {"x_m": 16, "y_m": 29}, {"x_m": -1, "y_m": 29}]},
                    "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5}},
        "elementos": [_col("C1", 5.75, 27.35, manual), _col("C2", 2.75, 24.1), _col("C3", 9.36, 20.35)],
    }
    vista = asignacion.vista_previa(modelo.abrir(datos), lectura, DECLARADA)
    estados = {f["elemento"]: f["estado"] for f in vista["elementos"]}
    assert estados == {"C1": "actualiza", "C2": "nuevo", "C3": "sin apoyo"}
    assert vista["elementos"][0]["cargas_actuales"][0]["P_kN"] == 1.0
    nuevo = asignacion.aplicar(datos, vista, ["C2"])
    c2 = next(e for e in nuevo["elementos"] if e["id"] == "C2")
    assert [c["tipo"] for c in c2["cargas"]] == ["CM", "CV", "SX", "SY"]
    assert all(c["origen"] == "etabs" for c in c2["cargas"])
    c1 = next(e for e in nuevo["elementos"] if e["id"] == "C1")
    assert c1["cargas"][0]["P_kN"] == 1.0          # no se tocó: no estaba en lo aceptado
    with pytest.raises(ValueError, match="sin cargas de ETABS"):
        asignacion.aplicar(datos, vista, ["C3"])
    modelo.abrir(nuevo)


def test_en_otras_unidades(lectura):
    datos = {
        "formato": "zapata-proyecto", "version": 2, "unidades": {"length": "cm", "force": "tonf", "moment": "tonf·m"},
        "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "terreno": {"lote": {"vertices": [{"x_m": -100, "y_m": -100}, {"x_m": 1600, "y_m": -100},
                                          {"x_m": 1600, "y_m": 2900}, {"x_m": -100, "y_m": 2900}]},
                    "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 150}},
        "elementos": [{"id": "C1", "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 40, "by_m": 40},
                       "x_m": 575, "y_m": 2735}],
    }
    (fila,) = asignacion.vista_previa(modelo.abrir(datos), lectura, DECLARADA)["elementos"]
    cm = next(c for c in fila["cargas_nuevas"] if c["tipo"] == "CM")
    P_kN = _crudo(lectura, "278", "Carga Muerta").F3 + _crudo(lectura, "278", "Peso Propio").F3
    assert cm["P_kN"] == pytest.approx(P_kN / 9.80665)     # tonf


def test_una_combinacion_envolvente_se_rechaza_por_su_tipo(lectura):
    """Aunque sus reacciones fueran de un solo valor: lo que manda es cómo la combina ETABS."""
    from dataclasses import replace
    lectura.casos = [replace(c, tipo_combinacion=1) if c.nombre == "CM" else c for c in lectura.casos]
    assert any("envolvente" in e for e in co.validar(lectura, DECLARADA))


def test_rutas_de_la_api_sin_abrir_etabs(lectura):
    from fastapi.testclient import TestClient

    from api.server import app
    from etabs.lectura import a_json
    from planta import herramientas as h

    c = TestClient(app)
    lect = a_json(lectura)
    r = c.post("/api/planta/etabs/correspondencia/propuesta", json={"lectura": lect})
    assert r.status_code == 200 and r.json()["propuesta"]["SX"] == ["Sismox"]
    datos = {
        "formato": "zapata-proyecto", "version": 2, "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "terreno": {"lote": {"vertices": [{"x_m": -1, "y_m": -1}, {"x_m": 16, "y_m": -1},
                                          {"x_m": 16, "y_m": 29}, {"x_m": -1, "y_m": 29}]},
                    "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5}},
        "elementos": [_col("C1", 5.75, 27.35)],
    }
    corr = DECLARADA.model_dump(mode="json")
    r = c.post("/api/planta/etabs/vista-previa", json={"proyecto": datos, "lectura": lect, "correspondencia": corr})
    assert r.status_code == 200 and r.json()["elementos"][0]["estado"] == "nuevo"
    r = c.post("/api/planta/etabs/aplicar", json={"proyecto": datos, "lectura": lect, "correspondencia": corr})
    assert r.status_code == 200 and r.json()["elementos"][0]["cargas"][0]["origen"] == "etabs"
    mala = {**corr, "SX": ["SDX AMP"]}
    r = c.post("/api/planta/etabs/vista-previa", json={"proyecto": datos, "lectura": lect, "correspondencia": mala})
    assert r.status_code == 422 and "envolvente" in r.text
    h.LeerEtabsSalida.model_validate({"lectura": lect, "resumen": lectura.resumen(), "propuesta": co.proponer(lectura)})
