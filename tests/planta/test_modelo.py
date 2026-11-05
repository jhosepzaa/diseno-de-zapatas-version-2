"""Modelo de proyecto v2 (C0, DI-1): validaciones, migración v1 y ida y vuelta."""

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.server import app
from planta import modelo

RAIZ = Path(__file__).resolve().parents[2]
ARCHIVOS_V1 = sorted((RAIZ / "proyectos").glob("*.zapata.json"))

SUELO = {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5}
MATERIALES = {"fc_MPa": 21.0, "fy_MPa": 420.0}
CARGAS = [
    {"name": "CM", "kind": "CM", "P_kN": 500.0},
    {"name": "CV", "kind": "CV", "P_kN": 200.0},
    {"name": "SX", "kind": "CS", "level": "RESISTENCIA", "P_kN": 50.0, "Mx_kNm": 30.0},
    {"name": "SY", "kind": "CS", "level": "RESISTENCIA", "P_kN": 40.0, "My_kNm": 25.0},
]


def _peticion_aislada(**extra):
    return copy.deepcopy({"project_name": "P", "column": {"shape": "cuadrada", "bx_m": 0.4, "by_m": 0.4},
                          "materials": MATERIALES, "soil": SUELO, "load_cases": CARGAS,
                          "combination_set": "E060_E030", **extra})


def _columna(id_, x, y, b=0.4):
    return {"id": id_, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": b, "by_m": b}, "x_m": x, "y_m": y}


def _proyecto(**cambios):
    datos = {
        "formato": "zapata-proyecto", "version": 2, "nombre": "Planta",
        "materiales": MATERIALES,
        "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 20, "y_m": 0},
                                          {"x_m": 20, "y_m": 15}, {"x_m": 0, "y_m": 15}]},
                    "perfil_suelo": "S2", "zona_sismica": 4, "suelo": SUELO},
        "elementos": [_columna("C1", 2, 2), _columna("C2", 8, 2)],
        "grupos": [{"id": "G1", "tipologia": "aislada", "miembros": ["C1"],
                    "propuesta": {"origen": "proyectista"}, "peticion": _peticion_aislada()}],
    }
    datos.update(cambios)
    return copy.deepcopy(datos)


def test_proyecto_valido_ida_y_vuelta():
    p = modelo.abrir(_proyecto())
    guardado = modelo.guardar(p)
    assert modelo.guardar(modelo.abrir(json.loads(json.dumps(guardado)))) == guardado


def test_la_peticion_se_guarda_literal_y_no_expandida():
    """Los validadores de la API expanden `combination_set`. Si se guardara la versión
    expandida, el archivo ya no volvería a abrirse ("no declare combination_definitions")."""
    p = modelo.abrir(_proyecto())
    assert "combination_definitions" not in p.grupos[0].peticion
    assert p.grupos[0].peticion == _peticion_aislada()
    validada = p.grupos[0].peticion_validada()
    assert validada.combination_definitions  # la copia validada sí la tiene
    assert "combination_definitions" not in p.grupos[0].peticion


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda d: d["terreno"]["lote"].update(vertices=[{"x_m": 0, "y_m": 0}, {"x_m": 10, "y_m": 10},
                                                       {"x_m": 10, "y_m": 0}, {"x_m": 0, "y_m": 10}]), "no es simple"),
    (lambda d: d["terreno"]["lote"].update(vertices=[{"x_m": 0, "y_m": 0}, {"x_m": 1, "y_m": 0}]), "at least 3"),
    (lambda d: d["elementos"].append(_columna("C3", 19.9, 5)), "fuera del lote"),
    (lambda d: d["elementos"].append(_columna("C3", 2.3, 2)), "se superponen"),
    (lambda d: d["elementos"].append(_columna("C1", 12, 12)), "repetidos"),
    (lambda d: d["terreno"].pop("lote"), "polígono del lote"),
    (lambda d: d["grupos"][0].update(miembros=["C9"]), "no existen"),
    (lambda d: d["grupos"][0].update(miembros=["C1", "C2"]), "necesita 1 miembros"),
    (lambda d: d["grupos"][0]["peticion"]["soil"].update(qadm_kPa=150.0), "otros suelo"),
    (lambda d: d["grupos"][0]["peticion"].update(materials={"fc_MPa": 28.0, "fy_MPa": 420.0}), "otros materiales"),
    (lambda d: d["grupos"][0]["peticion"].update(units={"length": "cm"}), "otros unidades"),
    (lambda d: d["grupos"][0]["peticion"].pop("soil"), "soil"),
    (lambda d: d["grupos"][0].update(tipologia="conectada"), "conectada"),
    (lambda d: d["grupos"][0].update(aprobacion={"estado": "aprobado"}), "fecha"),
    (lambda d: d["grupos"][0]["propuesta"].update(origen="regla"), "regla"),
    (lambda d: d.update(criterios={"holgura_minima_m": -1}), "greater than or equal"),
])
def test_validaciones_422(cambio, mensaje):
    datos = _proyecto()
    cambio(datos)
    with pytest.raises((ValidationError, ValueError), match=mensaje):
        modelo.abrir(datos)
    r = TestClient(app).post("/api/planta/proyecto/abrir", json=datos)
    assert r.status_code == 422
    assert mensaje in json.dumps(r.json(), ensure_ascii=False)


def test_un_elemento_en_dos_grupos_aprobados():
    datos = _proyecto()
    fecha = "2026-10-29T10:00:00Z"
    datos["grupos"] = [
        {"id": f"G{i}", "tipologia": "aislada", "miembros": ["C1"], "propuesta": {"origen": "proyectista"},
         "aprobacion": {"estado": "aprobado", "decidido_en": fecha}, "peticion": _peticion_aislada()}
        for i in (1, 2)
    ]
    with pytest.raises(ValidationError, match="más de un grupo aprobado"):
        modelo.abrir(datos)
    datos["grupos"][1]["aprobacion"] = {"estado": "pendiente"}  # candidatas: sí pueden coexistir
    modelo.abrir(datos)


def test_placa_rectangular_admitida_en_un_grupo():
    datos = _proyecto()
    datos["elementos"][0] = {"id": "C1", "tipo": "placa", "seccion": {"bx_m": 3.0, "by_m": 0.25}, "x_m": 3, "y_m": 2}
    datos['grupos'][0]['peticion']['column'] = {
        'shape': 'rectangular', 'bx_m': 3.0, 'by_m': 0.25, 'element_type': 'PLACA'}
    assert not modelo.abrir(datos).elementos[0].fuera_de_alcance
    datos["grupos"] = []  # dibujada, sin diseñar: válido
    assert not modelo.abrir(datos).elementos[0].fuera_de_alcance


def test_placa_en_l_girada_dentro_y_fuera():
    placa = {"id": "P1", "tipo": "placa_L", "x_m": 10, "y_m": 10, "theta_deg": 90,
             "seccion": {"forma": "L", "alas": [{"cx_m": 1.0, "bx_m": 2.0, "by_m": 0.25},
                                               {"cy_m": 1.0, "bx_m": 0.25, "by_m": 2.0}]}}
    datos = _proyecto()
    datos["elementos"].append(placa)
    p = modelo.abrir(datos)
    # Girada 90°: el ala de x local (2 × 0,25) pasa a +y, centrada en (10, 11), y ocupa
    # x ∈ [9,875; 10,125]; la de y local (0,25 × 2) pasa a −x, centrada en (9, 10), y ocupa x ∈ [8; 10].
    xs = sorted({round(x, 9) for h in p.elementos[-1].huellas() for x, _ in h})
    assert xs == [8.0, 9.875, 10.0, 10.125]
    placa["x_m"] = 0.9  # el ala en −x sale del lote por x = 0
    with pytest.raises(ValidationError, match="fuera del lote"):
        modelo.abrir(datos)


def test_seccion_en_l_con_alas_separadas():
    with pytest.raises(ValidationError, match="deben tocarse"):
        modelo.Seccion(forma="L", alas=[{"cx_m": 0, "bx_m": 1, "by_m": 0.2}, {"cx_m": 3, "bx_m": 0.2, "by_m": 1}])


def test_carga_de_etabs_conserva_su_origen():
    with pytest.raises(ValidationError, match="origen"):
        modelo.CargaPorTipo(tipo="CM", origen="etabs")
    c = modelo.CargaPorTipo(tipo="CM", origen="etabs", etabs={"version": "22", "casos": ["Dead", "SDL"], "apoyos": ["12"]})
    assert c.etabs.casos == ["Dead", "SDL"]
    with pytest.raises(ValidationError, match="repite"):
        modelo.Elemento(**_columna("C1", 0, 0), cargas=[{"tipo": "CM"}, {"tipo": "CM"}])


def test_criterios_sin_valores_por_defecto():
    c = modelo.Criterios()
    assert c.holgura_minima_m is None and c.distancia_busqueda_vecino_m is None


# ----------------------------------------------------------------- migración v1


@pytest.mark.parametrize("archivo", ARCHIVOS_V1, ids=lambda p: p.name)
def test_migracion_v1_ida_y_vuelta_sin_perder_un_campo(archivo):
    original = json.loads(archivo.read_text(encoding="utf-8"))
    p = modelo.abrir(copy.deepcopy(original))
    assert len(p.grupos) == 1 and p.grupos[0].tipologia == original["tipologia"]
    assert p.grupos[0].peticion == original["peticion"]
    assert modelo.exportar_v1(p) == original
    # Y el v2 guardado se vuelve a abrir y vuelve al mismo v1.
    v2 = json.loads(json.dumps(modelo.guardar(p)))
    assert modelo.exportar_v1(modelo.abrir(v2)) == original


def test_migracion_v1_posiciones_relativas_y_cargas_por_tipo():
    # Aragón 3.5: combinada con la segunda columna a 5,00 m en X.
    combinada = modelo.abrir(json.loads((RAIZ / "proyectos/Aragon-CR2-3.5-combinada.zapata.json").read_text(encoding="utf-8")))
    c1, c2 = combinada.elementos
    pet = combinada.grupos[0].peticion["columns"][1]
    assert (c1.x_m, c1.y_m) == (0.0, 0.0)
    assert (c2.x_m, c2.y_m) == (pet["distance_from_first_m"], pet["transverse_offset_m"])
    caso_cm = next(c for c in pet["load_cases"] if c["name"] == "CM")
    assert next(c for c in c2.cargas if c.tipo == "CM").P_kN == caso_cm["P_kN"]
    assert combinada.terreno.lote is None and combinada.origen_v1 is not None


def test_migracion_v1_no_reinterpreta_casos_ajenos():
    """Aragón P2 declara un sismo «CS» sin dirección: no se adivina SX ni SY."""
    p = modelo.abrir(json.loads((RAIZ / "proyectos/Aragon-CR2-problema-2-conectada.zapata.json").read_text(encoding="utf-8")))
    assert all(e.cargas == [] for e in p.elementos)
    assert any("«CS»" in n for n in p.origen_v1.notas)


def test_migracion_v1_conectada_con_lindero_en_el_lado_mayor():
    original = json.loads((RAIZ / "proyectos/Aragon-CR2-problema-1-conectada.zapata.json").read_text(encoding="utf-8"))
    original["peticion"]["anchor"]["edge"] = "X_MAX"
    p = modelo.abrir(original)
    assert p.elementos[1].x_m == -original["peticion"]["axis_distance_m"]


def test_migracion_v1_rechaza_viga_y_peticion_invalida():
    with pytest.raises(ValueError, match="viga"):
        modelo.abrir({"formato": "zapata-proyecto", "version": 1, "tipologia": "viga", "peticion": {}})
    with pytest.raises(ValueError, match="no es válida"):
        modelo.abrir({"formato": "zapata-proyecto", "version": 1, "tipologia": "aislada", "peticion": {"soil": SUELO}})
    with pytest.raises(ValueError, match="formato"):
        modelo.abrir({"version": 2})


def test_un_v1_migrado_puede_recibir_su_lote():
    original = json.loads(ARCHIVOS_V1[0].read_text(encoding="utf-8"))
    v2 = modelo.guardar(modelo.abrir(original))
    v2["terreno"]["lote"] = {"vertices": [{"x_m": -5, "y_m": -5}, {"x_m": 5, "y_m": -5}, {"x_m": 5, "y_m": 5}, {"x_m": -5, "y_m": 5}]}
    assert modelo.abrir(v2).terreno.lote is not None


def test_esquema_del_proyecto_por_api():
    r = TestClient(app).get("/api/planta/proyecto/esquema")
    assert r.status_code == 200
    assert {"terreno", "elementos", "grupos", "criterios", "registro"} <= set(r.json()["properties"])
