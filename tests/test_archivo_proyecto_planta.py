"""Guardar y abrir el proyecto en planta como archivo (2026-11-02, `api/proyecto_planta.py`).

Decisiones del proyectista:
- se guarda SIEMPRE: completo y válido, como v2; si no, como borrador v2 con lo que falta;
- un archivo de una sola cimentación (v1) se puede convertir en un proyecto de un grupo;
- el guardado es manual (eso es de la interfaz).
"""

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.server import app

cliente = TestClient(app)


def _col(i, x, y, P=900):
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0.4, "by_m": 0.4},
            "x_m": x, "y_m": y, "cargas": [
                {"tipo": "CM", "P_kN": P, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"}]}


COMPLETO = {
    "formato": "zapata-proyecto", "version": 2, "nombre": "Edificio A",
    "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
    "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 14, "y_m": 0},
                                      {"x_m": 14, "y_m": 12}, {"x_m": 0, "y_m": 12}]},
                "perfil_suelo": "S2", "zona_sismica": 4,
                "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5}},
    "elementos": [_col("C1", 5, 6), _col("C2", 9, 6)],
    "criterios": {"holgura_minima_m": 0.1},
    "plantillas": {"combinada": {"top_cover": {"case": "no_expuesto", "explicit_mm": None}}},
}

A_MEDIAS = {
    "formato": "zapata-proyecto", "version": 2, "nombre": "Edificio B",
    "materiales": {"fc_MPa": None, "fy_MPa": None},
    "terreno": {"lote": {"vertices": []}, "perfil_suelo": None, "zona_sismica": 2,
                "suelo": {"qadm_kPa": None, "gamma_kNm3": 18.0, "Df_m": 1.5, "pressure_basis": "BRUTA"}},
    "elementos": [_col("C1", 5, 6)],
}


def _preparar(p, esperado=200):
    r = cliente.post("/api/proyecto-planta/archivo/preparar", json={"proyecto": p})
    assert r.status_code == esperado, r.text[:400]
    return r.json()


def _abrir(archivo, esperado=200):
    r = cliente.post("/api/proyecto-planta/archivo/abrir", json=archivo)
    assert r.status_code == esperado, r.text[:400]
    return r.json()


def test_un_proyecto_completo_se_guarda_como_v2_y_se_abre_igual():
    r = _preparar(COMPLETO)
    assert r["completo"] and r["faltantes"] == [] and r["problemas"] == []
    archivo = r["archivo"]
    assert "borrador" not in archivo and archivo["version"] == 2 and archivo["guardado_en"]
    a = _abrir(json.loads(json.dumps(archivo)))
    assert a["borrador"] is False and a["faltantes"] == [] and not a["convertido_de_v1"]
    assert [e["id"] for e in a["proyecto"]["elementos"]] == ["C1", "C2"]
    assert a["proyecto"]["plantillas"] == archivo["plantillas"]


def test_un_proyecto_a_medias_se_guarda_como_borrador_con_lo_que_falta():
    r = _preparar(A_MEDIAS)
    assert r["completo"] is False
    assert r["faltantes"] == ["límite del lote", "qa", "f'c", "fy"]
    archivo = r["archivo"]
    assert archivo["borrador"] is True and archivo["faltantes"] == r["faltantes"]
    a = _abrir(archivo)
    assert a["borrador"] is True and a["faltantes"] == r["faltantes"]
    assert a["proyecto"]["terreno"]["zona_sismica"] == 2
    assert a["proyecto"]["terreno"]["suelo"]["gamma_kNm3"] == 18.0
    assert "borrador" not in a["proyecto"]


def test_completo_pero_con_un_elemento_fuera_del_lote_no_se_pierde():
    p = copy.deepcopy(COMPLETO)
    p["elementos"].append(_col("C3", 20, 6))
    r = _preparar(p)
    assert r["completo"] is False and r["faltantes"] == []
    assert any("C3" in m for m in r["problemas"]), r["problemas"]
    assert _abrir(r["archivo"])["problemas"] == r["problemas"]


def test_un_borrador_editado_a_mano_vuelve_a_contar_lo_que_falta():
    archivo = _preparar(A_MEDIAS)["archivo"]
    archivo["materiales"] = {"fc_MPa": 21.0, "fy_MPa": 420.0}
    assert _abrir(archivo)["faltantes"] == ["límite del lote", "qa"]


def test_un_archivo_de_una_cimentacion_se_convierte_en_proyecto_de_un_grupo():
    v1 = json.loads(Path("docs/contratos/ejemplos/aislada.zapata.json").read_text(encoding="utf-8"))
    a = _abrir(v1)
    assert a["convertido_de_v1"] is True and a["borrador"] is False
    assert len(a["proyecto"]["grupos"]) == 1 and a["proyecto"]["grupos"][0]["tipologia"] == "aislada"
    # Un v1 no tiene lote: el proyecto lo pide antes de diseñar.
    assert a["faltantes"] == ["límite del lote"]


def test_lo_que_no_es_un_proyecto_se_rechaza_con_su_motivo():
    assert "marca de formato" in _abrir({"hola": 1}, 422)["detail"]
    malo = copy.deepcopy(COMPLETO)
    malo["elementos"][0]["seccion"] = {"forma": "L"}
    assert "no se abrió" in _abrir(malo, 422)["detail"]
    # Un elemento imposible tampoco se guarda como borrador: no es un dato a medias.
    _preparar(malo, 422)


@pytest.mark.parametrize("p", [COMPLETO, A_MEDIAS], ids=["completo", "a_medias"])
def test_cambiar_de_unidades_no_cambia_el_valor_fisico(p):
    r = cliente.post("/api/proyecto-planta/archivo/unidades", json={"proyecto": p, "unidades": {"length": "cm"}})
    assert r.status_code == 200, r.text[:400]
    q = r.json()["proyecto"]
    assert q["unidades"]["length"] == "cm"
    assert q["elementos"][0]["x_m"] == pytest.approx(500)
    assert q["elementos"][0]["seccion"]["bx_m"] == pytest.approx(40)
    assert q["terreno"]["suelo"]["Df_m"] == pytest.approx(150)
    # Lo vacío sigue vacío.
    if p is A_MEDIAS:
        assert q["terreno"]["suelo"]["qadm_kPa"] is None
