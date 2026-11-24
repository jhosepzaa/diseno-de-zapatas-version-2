"""La memoria contextual no aprueba criterios ni modifica el proyecto."""

import copy

from agente.conocimiento import consultar
from agente.sesion import Sesion
from tests.planta.test_c2_motor import PLANTA, _datos


def test_investigaciones_siguen_pendientes_y_no_se_filtran_entre_sesiones():
    fichas = consultar()
    assert {f["id"] for f in fichas} == {
        "placa_columna_borde", "holgura_preliminar", "busqueda_vecinos",
        "P12-1", "P12-4", "P12-5", "P12-6", "P12-9", "cad_escala_y_lindero", 'P12-barra-supuesta', 'etabs_modos_identidad', 'fase14_planta_total', 'evaluacion_externa_m1_m10',
        'platea_ac7_solucion_a',
        *{f'D13-{i}' for i in range(1,9)}
    }
    # La holgura la decidió el proyectista el 2026-11-03 (0,10 m); las otras siguen pendientes.
    assert {f["id"]: f["estado"] for f in fichas} == {
        "placa_columna_borde": "pendiente", "holgura_preliminar": "decidido", "busqueda_vecinos": "pendiente",
        'cad_escala_y_lindero': 'decidido', 'etabs_modos_identidad': 'decidido', 'fase14_planta_total': 'decidido',
        'evaluacion_externa_m1_m10': 'decidido',
        'platea_ac7_solucion_a': 'decidido',
        'P12-barra-supuesta':'decidido', **{f'D13-{i}':'decidido' for i in range(1,9)},
        **{id_: "decidido" for id_ in ("P12-1", "P12-4", "P12-5", "P12-6", "P12-9")}}
    assert all(f["fuente"] for f in fichas)
    next(f for f in fichas if f['id'] == 'placa_columna_borde')["estado"] = "aprobada"
    assert next(f for f in consultar() if f['id'] == 'placa_columna_borde')["estado"] == "pendiente"
    cad = next(f for f in consultar() if f['id'] == 'cad_escala_y_lindero')
    assert 'no se transfieren' in cad['contenido']


def test_leer_contexto_no_escribir_holgura_ni_decisiones():
    sesion = Sesion(_datos(PLANTA))
    antes = copy.deepcopy(sesion.proyecto)
    salida = sesion.ejecutar("leer_proyecto", {})
    assert len(salida["conocimiento_contextual"]) == 22
    assert sesion.proyecto == antes
    assert sesion.proyecto["criterios"] == antes["criterios"]
