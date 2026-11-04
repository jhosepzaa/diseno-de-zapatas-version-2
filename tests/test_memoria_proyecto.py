"""Memoria de cálculo del proyecto en planta (fase 10, `api/memoria_proyecto.py`).

Lo que se exige:
- todo, salvo la sustitución de la traza, en las UNIDADES DEL PROYECTO (decisión del proyectista
  del 2026-11-02); los resultados del motor convertidos con el registro único y reconstruidos a
  mano aquí;
- solo lo que el programa usa, sin referencias a documentos internos;
- el estado del proyecto, el de la planta, sin presentar como conforme lo que no lo es.
"""

import copy
import re

import pytest
from fastapi.testclient import TestClient

from api.server import app

cliente = TestClient(app)
KGF_CM2_EN_KPA = 98.0665   # 1 kgf/cm² en kPa, para la reconstrucción a mano
TONF_EN_KN = 9.80665


def _col(i, x, y, P):
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0.4, "by_m": 0.4}, "x_m": x, "y_m": y,
            "cargas": [{"tipo": "CM", "P_kN": P, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"},
                       {"tipo": "CV", "P_kN": 0.4 * P, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"}]}


# Proyecto declarado en tonf, kgf/cm² y m, como en los apuntes.
BASE = {
    "formato": "zapata-proyecto", "version": 2, "nombre": "Edificio memoria",
    "unidades": {"force": "tonf", "moment": "tonf·m", "pressure": "kgf/cm²", "strength": "kgf/cm²",
                 "length": "m", "unit_weight": "tonf/m³"},
    "materiales": {"fc_MPa": 210.0, "fy_MPa": 4200.0},
    "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 14, "y_m": 0},
                                      {"x_m": 14, "y_m": 12}, {"x_m": 0, "y_m": 12}]},
                "perfil_suelo": "S2", "zona_sismica": 4,
                "suelo": {"qadm_kPa": 2.0, "gamma_kNm3": 1.8, "Df_m": 1.5, "source_notes": "EMS de prueba, cuadro 3"}},
    "elementos": [_col("C1", 4.0, 6.0, 90.0), _col("C2", 10.0, 6.0, 80.0)],
    "criterios": {"holgura_minima_m": 0.1},
    "plantillas": {"aislada": {"search": {"B_min_m": 2.4, "B_max_m": 3.6, "B_step_m": 0.1, "L_min_m": 2.4,
                                          "L_max_m": 3.6, "L_step_m": 0.1, "h_min_m": 0.4, "h_max_m": 1.0,
                                          "h_step_m": 0.05}}},
}


@pytest.fixture(scope="module")
def proyecto():
    p = copy.deepcopy(BASE)
    for m in ("C1", "C2"):
        r = cliente.post("/api/proyecto-planta/grupos/crear", json={"proyecto": p, "tipologia": "aislada", "miembros": [m]})
        assert r.status_code == 200, r.text[:400]
        p = r.json()["proyecto"]
    for g in p["grupos"]:
        g["aprobacion"] = {"estado": "aprobado", "decidido_en": "2026-11-02T00:00:00Z"}
    return p


@pytest.fixture(scope="module")
def memoria(proyecto):
    r = cliente.post("/api/proyecto-planta/memoria", json={"proyecto": proyecto})
    assert r.status_code == 200, r.text[:400]
    return r.text


@pytest.fixture(scope="module")
def diseno(proyecto):
    return cliente.post("/api/proyecto-planta/disenar", json={"proyecto": proyecto}).json()


def _texto(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", html))


def test_tiene_las_secciones_de_una_memoria_de_cimentaciones(memoria):
    titulos = re.findall(r"<h2>(.*?)</h2>", memoria)
    for t in ("1. Generalidades", "2. Normas aplicadas", "3. Materiales", "4. Parámetros del suelo", "5. Cargas",
              "6. Combinaciones de carga", "7. Planta de cimentaciones", "8. Cuadro de cimentaciones",
              "9. Diseño de cada cimentación", "10. Verificaciones del conjunto", "11. Metrado de concreto y acero",
              "12. Decisiones del proyecto", "13. Conclusiones", "Anexo A. Traza de cálculo"):
        assert t in titulos, t


def test_los_datos_van_tal_como_los_declaro_el_proyectista(memoria):
    t = _texto(memoria)
    assert "210.0 kgf/cm²" in t and "4200.0 kgf/cm²" in t
    assert "2.000 kgf/cm²" in t and "1.500 m" in t
    assert "EMS de prueba, cuadro 3" in t
    # Cargas del elemento, en tonf, sin factorizar.
    assert re.search(r"C1 Carga muerta 90\.00 0\.00 0\.00 0\.00 0\.00 Manual", t)


def test_los_resultados_del_motor_van_en_las_unidades_del_proyecto(memoria, diseno):
    """La presión de contacto de G1, convertida a mano de kPa a kgf/cm², está en el cuadro de verificaciones."""
    g1 = diseno["proyecto"]["grupos"][0]
    motor = cliente.post("/api/design", json=g1["peticion"]).json()
    fila = next(a for a in motor["top"] if a["id"] == diseno["grupos"]["G1"]["alternativa"])
    presion = next(e for e in fila["trace"] if e["id"] == "contact_pressure")
    assert presion["result_unit"] == "kPa"
    esperado = f"{presion['result_value'] / KGF_CM2_EN_KPA:.2f} kgf/cm²"
    seccion9 = memoria.split("<h2>9. Diseño de cada cimentación</h2>")[1].split("<h2>10. Verificaciones del conjunto</h2>")[0]
    assert esperado in _texto(seccion9)
    # El peso propio, de kN a tonf.
    peso = next(e for e in fila["trace"] if e["id"] == "self_weight")
    assert f"{peso['result_value'] / TONF_EN_KN:.2f} tonf" in _texto(seccion9)
    # Fuera del anexo, el cuadro de verificaciones no escribe resultados en kN ni en kPa.
    assert " kPa" not in _texto(seccion9) and " kN " not in _texto(seccion9)


def test_el_cuadro_de_cimentaciones_lleva_las_dimensiones_y_el_acero_del_motor(memoria, diseno):
    g1 = diseno["proyecto"]["grupos"][0]
    motor = cliente.post("/api/design", json=g1["peticion"]).json()
    fila = next(a for a in motor["top"] if a["id"] == diseno["grupos"]["G1"]["alternativa"])
    cuadro = _texto(memoria.split("<h2>8. Cuadro de cimentaciones</h2>")[1].split("<h2>9. Diseño de cada cimentación</h2>")[0])
    assert f"G1 C1 Zapata {fila['B_m']:.2f} {fila['L_m']:.2f} {fila['h_m']:.2f} {fila['rebar_x_label']} {fila['rebar_y_label']}" \
        in cuadro.replace("&quot;", '"')


def test_sin_referencias_internas_ni_normas_repetidas(memoria):
    t = _texto(memoria)
    assert not re.search(r"\.md\b", t)
    assert "E.050 E.050" not in t and "E.060 E.060" not in t


def test_el_estado_es_el_de_la_planta(memoria, diseno):
    assert f"Estado del proyecto: {diseno['status_label']}" in _texto(memoria)


def test_no_se_genera_sin_datos_ni_sin_grupos_aprobados(proyecto):
    a_medias = copy.deepcopy(proyecto)
    a_medias["materiales"]["fy_MPa"] = None
    r = cliente.post("/api/proyecto-planta/memoria", json={"proyecto": a_medias})
    assert r.status_code == 422 and "fy" in r.text
    sin = copy.deepcopy(proyecto)
    for g in sin["grupos"]:
        g["aprobacion"] = {"estado": "pendiente"}
    r = cliente.post("/api/proyecto-planta/memoria", json={"proyecto": sin})
    assert r.status_code == 422 and "aprobadas" in r.text


def test_la_estabilidad_que_no_aplica_no_se_escribe_como_cero(memoria):
    seccion9 = _texto(memoria.split("<h2>9. Diseño de cada cimentación</h2>")[1].split("<h2>10. Verificaciones del conjunto</h2>")[0])
    assert "No aplica" in seccion9
    assert not re.search(r"Volcamiento eje X — 0 FS", seccion9)


def test_el_mismo_proyecto_en_tonf_y_en_si_da_la_misma_cimentacion(proyecto, diseno):
    """DEFECTO CORREGIDO (2026-11-02): el peso del concreto no declarado se tomaba como 24 en las
    unidades del proyecto (24 tonf/m³ en un proyecto en tonf). Convertido a SI, el mismo proyecto
    tiene que dar la misma zapata y el mismo peso propio."""
    r = cliente.post("/api/proyecto-planta/archivo/unidades", json={"proyecto": proyecto, "unidades": {
        "force": "kN", "moment": "kN·m", "pressure": "kPa", "strength": "MPa", "length": "m", "unit_weight": "kN/m³"}})
    assert r.status_code == 200, r.text[:300]
    en_si = cliente.post("/api/proyecto-planta/disenar", json={"proyecto": r.json()["proyecto"]}).json()
    for g in ("G1", "G2"):
        a, b = diseno["grupos"][g], en_si["grupos"][g]
        assert a["alternativa"] is not None and a["alternativa"] == b["alternativa"]
        assert a["volumen_concreto_m3"] == pytest.approx(b["volumen_concreto_m3"], rel=1e-9)
    # El peso propio de G1, de la traza: 24 kN/m³ sobre la huella, igual en los dos.
    za = next(p for p in diseno["piezas"]["G1"] if p["pieza"] == "zapata")
    zb = next(p for p in en_si["piezas"]["G1"] if p["pieza"] == "zapata")
    assert [c for v in za["vertices_m"] for c in v] == pytest.approx([c for v in zb["vertices_m"] for c in v])
    assert za["z_sup_m"] - za["z_inf_m"] == pytest.approx(zb["z_sup_m"] - zb["z_inf_m"])


def test_el_proyecto_disenado_se_guarda_completo_como_lo_envia_la_pantalla(diseno):
    """DEFECTO CORREGIDO (2026-11-03, flujo completo de la fase 11). Los grupos llevan el peso
    del concreto en las unidades del proyecto (2,44732 tonf/m³); la pantalla guarda los materiales
    del proyecto tal como se declararon (f'c y fy). Al guardar, el modelo comparaba los grupos con
    los 24 de su valor por defecto (DI-1) y el proyecto quedaba como BORRADOR."""
    for g in diseno["proyecto"]["grupos"]:
        assert g["peticion"]["materials"]["concrete_unit_weight_kNm3"] == pytest.approx(2.44732)
    como_la_pantalla = {**diseno["proyecto"], "materiales": BASE["materiales"]}
    r = cliente.post("/api/proyecto-planta/archivo/preparar", json={"proyecto": como_la_pantalla})
    assert r.status_code == 200 and r.json()["completo"], r.json().get("problemas")
    assert r.json()["archivo"]["materiales"]["concrete_unit_weight_kNm3"] == pytest.approx(2.44732)
    # Y se vuelve a abrir completo.
    r = cliente.post("/api/proyecto-planta/archivo/abrir", json=r.json()["archivo"])
    assert r.status_code == 200 and r.json()["borrador"] is False
