"""Recorrido API real de los tres proyectos de demostración, sin UI paralela."""
from __future__ import annotations

import json
from html.parser import HTMLParser
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import schemas
from api.server import app
from engine.results.status import CheckStatus
from engine.results.vocabulary import status_label

EJEMPLOS = Path(__file__).resolve().parents[1] / "docs/contratos/ejemplos"
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined",
         "conectada": "/api/design-connected"}
SALIDAS = {"aislada": schemas.DesignResponse, "combinada": schemas.CombinedDesignResponse,
           "conectada": schemas.ConnectedDesignResponse}
UNIDADES = {"force": "tonf", "moment": "tonf·m", "pressure": "kgf/cm²",
            "strength": "kgf/cm²", "length": "cm", "unit_weight": "tonf/m³"}


@pytest.fixture(scope="module", params=RUTAS)
def ejemplo(request):
    tipo = request.param
    archivo = json.loads((EJEMPLOS / f"{tipo}.zapata.json").read_text(encoding="utf-8"))
    assert archivo["formato"] == "zapata-proyecto" and archivo["version"] == 1
    assert archivo["tipologia"] == tipo
    cliente = TestClient(app)
    respuesta = cliente.post(RUTAS[tipo], json=archivo["peticion"])
    assert respuesta.status_code == 200, respuesta.text
    return tipo, cliente, archivo["peticion"], respuesta.json()


def primera(tipo, respuesta):
    return respuesta["accepted" if tipo == "conectada" else "top"][0]


def test_respuesta_y_ejemplo_serializado_respetan_el_dto(ejemplo):
    tipo, _, _, respuesta = ejemplo
    SALIDAS[tipo].model_validate(respuesta)
    SALIDAS[tipo].model_validate(json.loads(
        (EJEMPLOS / f"{tipo}.respuesta.json").read_text(encoding="utf-8")))
    assert primera(tipo, respuesta)["id"]
    if tipo == "conectada":
        # Sin declarar rigidez, sobrevivir/Pareto conserva NO VERIFICADO.
        assert respuesta["accepted"] and not respuesta["can_claim_compliance"]
        assert primera(tipo, respuesta)["status_label"] == "NO VERIFICADA"
        assert "TBD-C1" in primera(tipo, respuesta)["open_tbds"]
        claves = [(e.get("scope"), e["id"]) for e in respuesta["trace"]]
        assert len(claves) == len(set(claves))
    if tipo != "aislada":
        assert respuesta["scene"]["alternative_id"] == primera(tipo, respuesta)["id"]
    if tipo in ("aislada", "combinada"):
        filas = respuesta["table" if tipo == "aislada" else "comparison"]
        for alternativa in [*respuesta["top"], *filas]:
            assert alternativa["status_label"] == status_label(CheckStatus(alternativa["status"]))


def test_aprovechamiento_gobernante_se_transporta_sin_sustituir_el_directo(ejemplo):
    tipo, _, _, respuesta = ejemplo
    alternativa = primera(tipo, respuesta)
    if tipo == "aislada":
        entrada = next(e for e in alternativa["trace"] if e["id"] == "punching")
        assert alternativa["punching_governing_ratio"] == entrada["result_value"]
        assert alternativa["punching_governing_ratio"] >= alternativa["punching_ratio"]
    elif tipo == "combinada":
        assert all(p["governing_ratio"] >= p["ratio"] for p in alternativa["punching"])
        trazas = {e["id"]: e for e in alternativa["trace"]}
        for punzonamiento in alternativa["punching"]:
            assert trazas[f"punching_{punzonamiento['column_label']}"]["result_value"] == punzonamiento["governing_ratio"]
    else:
        assert {e["scope"] for e in respuesta["trace"] if e["id"] == "punching"} == {"zap_ext", "zap_int"}


def test_abrir_proyecto_y_cambiar_unidades_conserva_geometria_y_estado(ejemplo):
    tipo, cliente, peticion, respuesta = ejemplo
    # El flujo de abrir usa exactamente /units/rewrite a las unidades originales.
    abierta = cliente.post("/api/units/rewrite", json={
        "typology": tipo, "units": peticion["units"], "request": peticion})
    assert abierta.status_code == 200, abierta.text
    assert abierta.json()["request"] == peticion
    convertida = cliente.post("/api/units/rewrite", json={
        "typology": tipo, "units": UNIDADES, "request": peticion})
    assert convertida.status_code == 200, convertida.text
    nuevo = cliente.post(RUTAS[tipo], json=convertida.json()["request"])
    assert nuevo.status_code == 200, nuevo.text
    antes, despues = primera(tipo, respuesta), primera(tipo, nuevo.json())
    dimensiones = {"aislada": ("B_m", "L_m", "h_m"),
                   "combinada": ("length_m", "width_m", "h_m"),
                   "conectada": ("exterior_B_m", "exterior_L_m", "exterior_h_m",
                                 "interior_B_m", "interior_L_m", "interior_h_m")}[tipo]
    for campo in dimensiones:
        assert despues[campo] == pytest.approx(antes[campo], abs=1e-9)
    estado = "overall_status" if tipo == "conectada" else "status"
    assert despues[estado] == antes[estado]


def test_memoria_corresponde_al_id_y_no_sustituye_un_id_inexistente(ejemplo):
    tipo, cliente, peticion, respuesta = ejemplo
    ruta = RUTAS[tipo].replace("design", "report")
    identificador = primera(tipo, respuesta)["id"]
    memoria = cliente.post(ruta, json={**peticion, "alternative_id": identificador})
    assert memoria.status_code == 200, memoria.text
    assert identificador in memoria.text
    assert "text/html" in memoria.headers["content-type"]
    imposible = cliente.post(ruta, json={**peticion, "alternative_id": "NO-EXISTE-PRIMER-ENTREGABLE"})
    assert imposible.status_code == (404 if tipo == "aislada" else 422)


def test_los_casos_y_combinaciones_no_se_mezclan(ejemplo):
    tipo, cliente, peticion, _ = ejemplo
    cruda = json.loads(json.dumps(peticion))
    columna = cruda if tipo == "aislada" else (
        cruda["columns"][0] if tipo == "combinada" else cruda["exterior"])
    columna["load_cases"] = [{"name": "CM", "kind": "CM", "P_kN": 1}]
    cruda["combination_definitions"] = [{"name": "S1", "type": "SERVICIO", "factors": {"CM": 1}}]
    respuesta = cliente.post(RUTAS[tipo], json=cruda)
    assert respuesta.status_code == 422, respuesta.text


@pytest.mark.parametrize("modo", ["campo", "varios_campos"])
def test_rewrite_devuelve_errores_json_con_ruta_de_campo(modo):
    peticion = json.loads((EJEMPLOS / "aislada.zapata.json").read_text(encoding="utf-8"))["peticion"]
    peticion["column"]["bx_m"] = "a"
    if modo == "varios_campos":
        peticion["soil"]["qadm_kPa"] = "a"
    respuesta = TestClient(app).post("/api/units/rewrite", json={
        "typology": "aislada", "units": peticion["units"], "request": peticion})
    assert respuesta.status_code == 422
    detalles = respuesta.json()["detail"]
    assert isinstance(detalles, list) and detalles
    assert all(e["loc"][:2] == ["body", "request"] and e["msg"] for e in detalles)
    if modo == "campo":
        assert detalles[0]["loc"] == ["body", "request", "column", "bx_m"]
    else:
        assert len(detalles) == 2


def test_traza_combinada_corresponde_a_la_misma_alternativa_en_memoria():
    class FilasTraza(HTMLParser):
        def __init__(self):
            super().__init__()
            self.claves = []

        def handle_starttag(self, tag, attrs):
            atributos = dict(attrs)
            if tag == "tr" and "data-check-id" in atributos:
                self.claves.append((atributos["data-scope"] or None, atributos["data-check-id"]))

    peticion = json.loads((EJEMPLOS / "combinada.zapata.json").read_text(encoding="utf-8"))["peticion"]
    peticion["search"]["width_max_m"] = peticion["search"]["width_min_m"] + 0.2
    peticion["top_n"] = 2
    cliente = TestClient(app)
    respuesta = cliente.post("/api/design-combined", json=peticion).json()
    assert len(respuesta["top"]) == 2
    for alternativa in respuesta["top"]:
        memoria = cliente.post("/api/report-combined", json={**peticion, "alternative_id": alternativa["id"]})
        assert memoria.status_code == 200
        filas = FilasTraza()
        filas.feed(memoria.text)
        claves = [(e["scope"], e["id"]) for e in alternativa["trace"]]
        assert claves and claves == filas.claves and len(claves) == len(set(claves))
    assert all("trace" not in fila for fila in respuesta["comparison"])
