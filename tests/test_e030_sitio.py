"""E.030 (2026), parámetros de sitio para la pestaña Terreno (fase 4, DI-6).

Los valores esperados están copiados A MANO del PDF de `docs/normativa/fuentes/` (págs. 9 y 13,
contrastados el 2026-10-27). No se leen del módulo que se prueba."""

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.codes.peru.e030_site import VsFueraDelPerfil, parametros_sitio

# (zona, perfil): S impreso en la Tabla N° 4. Un par es un intervalo tal como se imprime.
TABLA_4 = {
    (4, "S0"): 0.80, (4, "S1"): 1.00, (4, "S2"): (1.00, 1.10), (4, "S3"): (1.10, 1.20), (4, "S4"): None,
    (3, "S0"): 0.80, (3, "S1"): 1.00, (3, "S2"): (1.00, 1.15), (3, "S3"): (1.15, 1.20), (3, "S4"): 1.30,
    (2, "S0"): 0.80, (2, "S1"): 1.00, (2, "S2"): (1.00, 1.30), (2, "S3"): (1.30, 1.40), (2, "S4"): 1.70,
    (1, "S0"): 0.80, (1, "S1"): 1.00, (1, "S2"): (1.00, 1.30), (1, "S3"): (1.30, 1.60), (1, "S4"): 2.40,
}
TABLA_1 = {4: 0.45, 3: 0.35, 2: 0.25, 1: 0.10}
# Sin V̄s, la nota (*): el mayor S, TP = 0,6 s y TL = 2,0 s en S2; TP = 0,9 s y TL = 1,60 s en S3.
SIN_VS_TP_TL = {"S0": (0.3, 3.0), "S1": (0.4, 2.5), "S2": (0.6, 2.0), "S3": (0.9, 1.6), "S4": (1.2, 1.6)}


@pytest.mark.parametrize("zona,perfil", sorted(TABLA_4))
def test_sin_vs_reproduce_la_tabla_y_la_nota(zona, perfil):
    p = parametros_sitio(zona, perfil)
    esperado = TABLA_4[(zona, perfil)]
    assert p.Z == TABLA_1[zona]
    if esperado is None:
        assert p.S is None
        assert "Requiere un análisis de respuesta de sitio" in p.nota
    else:
        assert p.S == pytest.approx(max(esperado) if isinstance(esperado, tuple) else esperado)
    assert (p.TP_s, p.TL_s) == pytest.approx(SIN_VS_TP_TL[perfil])
    assert "Solo informa" in p.nota


def test_con_vs_se_interpola_entre_los_extremos_del_perfil():
    # S2 en Z2: 350–550 m/s, S de 1,00 (rígido, 550) a 1,30 (blando, 350). A 450 m/s, la mitad.
    p = parametros_sitio(2, "S2", 450.0)
    assert p.origen == "interpolado"
    assert p.S == pytest.approx(1.15)
    assert p.TP_s == pytest.approx(0.5)   # 0,4–0,6
    assert p.TL_s == pytest.approx(2.25)  # 2,5–2,0
    # S3 en Z1, 200–350 m/s, S de 1,30 a 1,60. A 250 m/s: fracción blanda (350−250)/150 = 2/3.
    q = parametros_sitio(1, "S3", 250.0)
    assert q.S == pytest.approx(1.30 + (2 / 3) * 0.30)
    assert q.TP_s == pytest.approx(0.6 + (2 / 3) * 0.3)


def test_los_intervalos_empalman_entre_perfiles():
    """Sostén de la interpretación declarada: en el borde de 350 m/s, S2 (blando) y S3
    (rígido) dan lo mismo; a 550 m/s, S2 (rígido) da lo de S1."""
    for zona in (1, 2, 3, 4):
        s2_blando = parametros_sitio(zona, "S2", 350.0)
        s3_rigido = parametros_sitio(zona, "S3", 349.999999)
        assert s2_blando.S == pytest.approx(s3_rigido.S, abs=1e-5)
        assert s2_blando.TP_s == pytest.approx(s3_rigido.TP_s, abs=1e-5)
        assert parametros_sitio(zona, "S2", 549.999999).S == pytest.approx(parametros_sitio(zona, "S1").S, abs=1e-5)


def test_una_vs_fuera_del_perfil_se_rechaza_sin_reclasificar():
    with pytest.raises(VsFueraDelPerfil):
        parametros_sitio(4, "S2", 600.0)
    with pytest.raises(VsFueraDelPerfil):
        parametros_sitio(4, "S3", 350.0)  # 350 ya es S2: el máximo de S3 está excluido
    with pytest.raises(ValueError):
        parametros_sitio(5, "S1")


@pytest.fixture(scope="module")
def cliente():
    return TestClient(app)


def test_la_ruta_entrega_los_parametros_y_el_aviso_del_art_65_1(cliente):
    r = cliente.post("/api/e030/sitio", json={"zona": 4, "perfil": "S3", "qadm": 2.2, "unidad_presion": "kgf/cm²"})
    assert r.status_code == 200, r.text
    j = r.json()
    assert (j["Z"], j["S"], j["TP_s"], j["TL_s"]) == (0.45, 1.20, 0.9, 1.6)
    assert j["art_65_1"]["aplica"] is True  # S3 en Zona 4
    assert "Solo informa" in j["art_65_1"]["efecto"]


def test_el_criterio_de_0_10_mpa_usa_la_qadm_convertida(cliente):
    # 0,9 kgf/cm² = 88,3 kPa < 100 kPa: aplica aunque el perfil y la zona no lo disparen.
    r = cliente.post("/api/e030/sitio", json={"zona": 2, "perfil": "S1", "qadm": 0.9, "unidad_presion": "kgf/cm²"})
    assert r.json()["art_65_1"]["aplica"] is True
    r = cliente.post("/api/e030/sitio", json={"zona": 2, "perfil": "S1", "qadm": 1.2, "unidad_presion": "kgf/cm²"})
    assert r.json()["art_65_1"]["aplica"] is False
    r = cliente.post("/api/e030/sitio", json={"zona": 2, "perfil": "S1"})
    assert "No se declaró qadm" in r.json()["art_65_1"]["motivo"]


def test_errores_de_entrada_dan_422(cliente):
    assert cliente.post("/api/e030/sitio", json={"zona": 4, "perfil": "S2", "vs30_m_s": 700}).status_code == 422
    assert cliente.post("/api/e030/sitio", json={"zona": 4, "perfil": "S2", "qadm": 1, "unidad_presion": "psi?"}).status_code == 422
    assert cliente.get("/api/e030/tablas").json()["factor_S"]["4"]["S4"] is None


def test_s5_no_tiene_parametros_y_se_dice_por_que():
    with pytest.raises(ValueError, match="estudio específico para el sitio"):
        parametros_sitio(4, "S5")


def test_los_nombres_de_los_perfiles_son_los_de_la_tabla_2_de_2026(cliente):
    # Copiados a mano de la Tabla Nº 2 (2026). El prototipo traía los de la versión anterior.
    nombres = cliente.get("/api/e030/tablas").json()["nombre_perfil"]
    assert nombres == {"S0": "Roca", "S1": "Suelos muy rígidos", "S2": "Suelos rígidos",
                       "S3": "Suelos intermedios", "S4": "Suelos blandos", "S5": "Suelos excepcionales"}
