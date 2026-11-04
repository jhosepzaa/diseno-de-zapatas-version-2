"""La memoria contextual no aprueba criterios ni modifica el proyecto."""

import copy

from agente.conocimiento import consultar
from agente.sesion import Sesion
from tests.planta.test_c2_motor import PLANTA, _datos


def test_investigaciones_siguen_pendientes_y_no_se_filtran_entre_sesiones():
    fichas = consultar()
    assert {f["id"] for f in fichas} == {
        "placa_columna_borde", "holgura_preliminar", "busqueda_vecinos"
    }
    # La holgura la decidió el proyectista el 2026-11-03 (0,10 m); las otras siguen pendientes.
    assert {f["id"]: f["estado"] for f in fichas} == {
        "placa_columna_borde": "pendiente", "holgura_preliminar": "decidido", "busqueda_vecinos": "pendiente"}
    assert all(f["fuente"] for f in fichas)
    fichas[0]["estado"] = "aprobada"
    assert consultar()[0]["estado"] == "pendiente"


def test_leer_contexto_no_escribir_holgura_ni_decisiones():
    sesion = Sesion(_datos(PLANTA))
    antes = copy.deepcopy(sesion.proyecto)
    salida = sesion.ejecutar("leer_proyecto", {})
    assert len(salida["conocimiento_contextual"]) == 3
    assert sesion.proyecto == antes
    assert sesion.proyecto["criterios"] == antes["criterios"]
