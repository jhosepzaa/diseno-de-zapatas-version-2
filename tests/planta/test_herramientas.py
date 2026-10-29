"""Esquemas de las herramientas del agente (C0)."""

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.server import app
from planta import herramientas as h

ENCARGO = {"leer_proyecto", "leer_etabs", "listar_candidatas", "comparar_alternativas",
           "disenar_planta", "leer_pendientes", "explicar_rechazo", "proponer"}


def test_son_exactamente_las_ocho_del_encargo():
    assert {x.nombre for x in h.HERRAMIENTAS} == ENCARGO
    assert len(h.HERRAMIENTAS) == len(ENCARGO)
    assert [x.nombre for x in h.HERRAMIENTAS if x.nivel == "tarjeta"] == ["proponer"]


def _objetos(esquema):
    if isinstance(esquema, dict):
        if esquema.get("type") == "object" and "properties" in esquema:
            yield esquema
        for v in esquema.values():
            yield from _objetos(v)
    elif isinstance(esquema, list):
        for v in esquema:
            yield from _objetos(v)


def test_formato_anthropic_y_objetos_cerrados():
    defs = h.definiciones_para_anthropic()
    for d in defs:
        assert set(d) == {"name", "description", "input_schema"}
        assert d["input_schema"]["type"] == "object"
        for obj in _objetos(d["input_schema"]):
            assert obj["additionalProperties"] is False, d["name"]
    assert TestClient(app).get("/api/planta/herramientas").json() == defs


@pytest.mark.parametrize("ruta", [
    "terreno.suelo.qadm_kPa", "terreno.suelo.mu_friction_soil_concrete", "terreno.suelo.FS_sliding_required",
    "criterios.holgura_minima_m", "grupos.G1.peticion.beam.stiffness_declaration",
    "grupos.G1.peticion.analysis_model", "grupos.G1.peticion.couple_transfer_mode",
    "grupos.G1.peticion.exterior.hook_type_x", "grupos.G1.peticion.search.hook_type_y",
    "grupos.G1.peticion.soil.qadm_kPa", "elementos.C1.cargas.0.P_kN", "materiales.fc_MPa",
    "grupos.G1.aprobacion.estado",
])
def test_el_agente_nunca_propone_datos_del_proyectista(ruta):
    with pytest.raises(ValidationError, match="dato del proyectista"):
        h.ProponerEntrada(accion="cambiar_dato", resumen="r", justificacion="j",
                          cambios=[{"ruta": ruta, "valor": 1.0}])


def test_propuestas_permitidas_y_completas():
    h.ProponerEntrada(accion="cambiar_dato", resumen="r", justificacion="j",
                      cambios=[{"ruta": "grupos.G1.peticion.search.h_max_m", "valor": 1.2}])
    h.ProponerEntrada(accion="crear_grupo", resumen="r", justificacion="j", tipologia="combinada", miembros=["C1", "C2"])
    with pytest.raises(ValidationError, match="necesita"):
        h.ProponerEntrada(accion="elegir_alternativa", resumen="r", justificacion="j", grupo="G1")
    with pytest.raises(ValidationError):
        h.ProponerEntrada(accion="borrar_todo", resumen="r", justificacion="j")
