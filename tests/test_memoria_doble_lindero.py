"""Memoria conjunta del proyecto con un sistema de doble lindero (pedido de planta, 2026-11-09).

Usa el diseño real del motor por `planta.motor.disenar`, como la planta, y la petición de las pruebas del sistema.
"""

from api.memoria_proyecto import NOMBRE_TIPOLOGIA, construir_memoria, piezas_del_cuadro
from api.schemas import DoubleEdgeDesignRequest
from engine.reports.report_units import ReportUnits
from planta.evaluacion import Evaluacion
from planta.motor import disenar
from tests.test_fase13_doble_lindero_sistema import _peticion, _peticion_con_combinada


def _miembros(datos):
    return [c["label"] for linea in ("line_a", "line_b") for c in datos[linea]["columns"]]


def _elementos(datos):
    """Los elementos de las dos líneas en planta, como en la prueba del motor de la planta."""
    salida = []
    for nombre, traslacion in (("line_a", 0.0), ("line_b", 7.3)):
        for c in datos[nombre]["columns"]:
            nudo = c.get("element_type") == "APOYO_SIN_SECCION"
            salida.append(dict(
                id=c["label"], tipo="apoyo_sin_seccion" if nudo else "columna", linea_fuente=datos[nombre]["label"],
                x_m=c["transverse_offset_m"] + traslacion, y_m=c["distance_from_first_m"],
                seccion=dict(forma="sin_seccion" if nudo else "rectangular", bx_m=c["bx_m"], by_m=c["by_m"]),
            ))
    return salida


def _evaluacion(datos=None):
    datos = datos or _peticion()
    r = disenar("doble_lindero", DoubleEdgeDesignRequest.model_validate(datos))
    assert r.aceptadas, r.error
    return Evaluacion(clave="G1", tipologia="doble_lindero", miembros=_miembros(datos), peticion=datos,
                      resultado=r, elegida=r.aceptadas[0], posicion_en_orden_del_motor=0), datos


def test_el_cuadro_tiene_las_dos_corridas_y_cada_viga():
    ev, datos = _evaluacion()
    filas = piezas_del_cuadro(ev, ReportUnits())
    nombres = [f[0] for f in filas]
    assert nombres[:2] == ["Corrida A", "Corrida E"]
    assert [n for n in nombres if n.startswith("Viga")] == ["Viga 1", "Viga 2"]
    viga = ev.elegida.fila["beams"][0]
    assert f"As⁻ = {viga['As_negative_m2'] * 1e4:.2f} cm²" in filas[2][4]


def test_el_cuadro_lista_la_combinada_del_extremo_de_la_viga():
    ev, _ = _evaluacion(_peticion_con_combinada())
    filas = piezas_del_cuadro(ev, ReportUnits())
    z = ev.elegida.fila["far_lines"][0]
    fila = next(f for f in filas if f[0] == "Combinada Z")
    u = ReportUnits()
    assert fila[1:4] == [u.fmt(z["width_m"], "length", 2), u.fmt(z["length_m"], "length", 2), u.fmt(z["h_m"], "length", 2)]


def test_la_memoria_conjunta_acepta_un_grupo_de_doble_lindero_del_proyecto_real():
    """Por el flujo de la planta, con el proyecto importado. Antes de este pedido, la memoria fallaba con
    esta tipología. Con un solo sistema evaluado el grupo puede salir rechazado: lo que se exige es que la
    memoria lo presente con su nombre y su estado, no que lo apruebe."""
    from fastapi.testclient import TestClient

    from api.server import app
    from tests.planta.test_doble_lindero import declarada, proyecto

    c = TestClient(app)
    d = proyecto()
    pet = declarada(d)
    v = c.post("/api/planta/doble-lindero/vista-previa", json={"proyecto": d, "peticion": pet}).json()
    r = c.post("/api/planta/doble-lindero/crear", json=dict(
        proyecto=d, peticion=v["peticion"], revision_proyecto=v["revision_proyecto"],
        revision_peticion=v["revision_peticion"]))
    assert r.status_code == 200, r.text[:300]
    archivo = r.json()["proyecto"]
    archivo["grupos"][0]["aprobacion"] = {"estado": "aprobado", "decidido_en": "2026-11-09T00:00:00-05:00"}
    m = c.post("/api/proyecto-planta/memoria", json={"proyecto": archivo})
    assert m.status_code == 200, m.text[:500]
    assert NOMBRE_TIPOLOGIA["doble_lindero"] in m.text and "1 sistema de doble lindero" in m.text
