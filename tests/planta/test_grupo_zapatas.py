"""Sistema de zapatas y vigas de la propuesta total (T5, 2026-11-15): reglas, derivación y enlace con el motor.

Sobre el edificio de 4 niveles importado. La búsqueda completa (varios minutos) no se corre aquí: se comprueban las
reglas que arman el sistema, que la petición derivada es la que el motor valida, que derivar es idempotente y que una
geometría fijada se VERIFICA sin volver a buscar.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from engine.results.status import CheckStatus
from planta import grupo_zapatas, motor, total

RAIZ = Path(__file__).resolve().parents[2]
PROYECTO = RAIZ / "proyectos/Edificio-4-niveles/proyecto-importado.zapata.json"


@pytest.fixture(scope="module")
def proyecto():
    datos = json.loads(PROYECTO.read_text(encoding="utf-8"))
    datos["grupos"] = []
    return total.preparar(datos)


@pytest.fixture(scope="module")
def sistema(proyecto):
    sistemas, fuera = grupo_zapatas.sistemas(proyecto)
    assert fuera == {}
    assert len(sistemas) == 1
    return sistemas[0]


def test_un_solo_sistema_cubre_todos_los_elementos(proyecto, sistema):
    assert sistema.miembros == sorted(e.id for e in proyecto.elementos)
    assert len(sistema.zapatas) == 21 and len(sistema.vigas) == 28


def test_zapata_bajo_muro_en_las_lineas_de_un_solo_pano(sistema):
    piezas = {z["label"]: z["miembros"] for z in sistema.zapatas if z["pieza"]}
    assert piezas == {"linea_3_P1": ["95", "linea_3_P1", "96"], "linea_4_P1": ["105", "linea_4_P1", "106"],
                      "linea_5_P1": ["115", "linea_5_P1", "116"]}
    # Sus columnas son cargas sobre esa zapata, en su posición real.
    en_pieza = {c["label"]: c["footing"] for c in sistema.cargas if c.get("footing")}
    assert en_pieza == {"95": "linea_3_P1", "96": "linea_3_P1", "105": "linea_4_P1", "106": "linea_4_P1",
                        "115": "linea_5_P1", "116": "linea_5_P1"}


def test_muros_de_lindero_y_escalera_descansan_en_vigas(sistema):
    sobre = {c["label"]: (c["beam"], c["kind"]) for c in sistema.cargas if c.get("beam")}
    assert sobre["linea_1_P5"] == ("V 16-6", "UNIFORME") and sobre["linea_2_P1"] == ("V 61-51", "UNIFORME")
    assert sobre["125"] == ("V 105-115", "PUNTUAL")              # la escalera, entre las dos zapatas bajo muro
    assert len(sobre) == 11                                      # diez paños de las líneas 1 y 2, y la escalera


def test_reglas_de_las_vigas(sistema):
    por = {v["label"]: v for v in sistema.vigas}
    assert "R-L" in por["V 16-66"]["regla"]                      # lindero: hacia la columna interior de su eje
    assert "R-T" in por["V 96-66"]["regla"] or "R-L" in por["V 96-66"]["regla"]   # la del muro corto, atada a la 66
    assert {"V 79-84", "V 89-94"} <= set(por)                    # E1: el eje se une entero entre los dos linderos
    assert all(v["rigid"] for v in sistema.vigas)                # aquí todas atan: las del muro también son de lindero
    # Entre dos zapatas, una sola viga: las dos piezas del núcleo quedan unidas por la que carga la escalera.
    assert sum(1 for v in sistema.vigas if {v["a"], v["b"]} == {"linea_4_P1", "linea_5_P1"}) == 1
    assert set(sistema.reglas) >= {"D13-1", "R-A", "R-L", "R-M", "R-T"}


def test_la_peticion_derivada_es_la_del_motor_y_derivar_es_idempotente(proyecto, sistema):
    base = grupo_zapatas.base_de_sistema(proyecto, sistema)
    pet = grupo_zapatas.derivar(proyecto, sistema.miembros, base)
    dto, faltan = motor.validar_peticion("grupo_zapatas", pet)
    assert faltan == [] and dto is not None
    assert len(dto.footings) == 21 and len(dto.beams) == 28 and len(dto.extra_loads) == 17
    assert dto.search.grow_beams and dto.search.prune
    assert dto.beam.stiffness_declaration == "NO_EVALUADA"       # nunca se supone la declaración de §15.2.6
    assert all(not f.tension_punching_declared for f in dto.footings)
    assert dto.uplift_rejection == "TODAS"                       # el criterio estricto, mientras nadie declare otro
    pieza = next(f for f in dto.footings if f.label == "linea_4_P1")
    assert pieza.element_type == "MURO_ALBANILERIA" and not pieza.beam_takes_flexure
    assert pieza.by_m == pytest.approx(2.50) and pieza.bx_m == pytest.approx(0.24)
    # Esquina del lote: al ras en X y en Y.
    esquina = next(f for f in dto.footings if f.label == "6")
    assert (esquina.edge_x, esquina.edge_y) == ("MIN", "MAX")
    # Derivar otra vez desde la petición guardada da lo mismo: así se detecta un proyecto que cambió.
    from planta.derivacion import diferencias
    assert grupo_zapatas.derivar(proyecto, sistema.miembros, pet) == pet
    assert diferencias(proyecto, "grupo_zapatas", sistema.miembros, pet, dto) == []


def test_las_declaraciones_salen_de_la_plantilla_del_proyecto(proyecto, sistema):
    base = grupo_zapatas.base_de_sistema(proyecto, sistema)
    base["plantilla"].update(stiffness_declared=True, tension_punching_declared=True, factored_uplift_declared=True,
                             supuestos_confirmados=True)
    pet = grupo_zapatas.derivar(proyecto, sistema.miembros, base)
    dto, _ = motor.validar_peticion("grupo_zapatas", pet)
    assert dto.beam.stiffness_declaration == "DECLARADA_POR_PROYECTISTA"
    assert all(f.tension_punching_declared for f in dto.footings)
    assert dto.uplift_rejection == "SERVICIO"
    supuestos = grupo_zapatas.trazas(proyecto, pet, "T")
    assert supuestos and all(t.status is CheckStatus.INFO for t in supuestos)
    assert all(t.hypotheses for t in supuestos)


def test_sin_declarar_los_supuestos_cuentan_como_pendientes(proyecto, sistema):
    base = grupo_zapatas.base_de_sistema(proyecto, sistema)
    base["despegue_en_resistencia"] = True                       # la propuesta relajada, sin la declaración
    pet = grupo_zapatas.derivar(proyecto, sistema.miembros, base)
    por = {t.id.rsplit("_", 1)[-1]: t for t in grupo_zapatas.trazas(proyecto, pet, "T")}
    assert por["despegue"].status is CheckStatus.NOT_VERIFIED    # decisión del proyectista: no se da por tomada
    assert por["apoyo"].status is CheckStatus.NOT_VERIFIED and por["ganchos"].status is CheckStatus.NOT_VERIFIED
    assert por["viga"].status is CheckStatus.INFO                # la sección la verifica el motor
    dto, _ = motor.validar_peticion("grupo_zapatas", pet)
    assert dto.uplift_rejection == "SERVICIO"


def test_geometria_fijada_se_verifica_sin_buscar(proyecto, sistema):
    """Con las dimensiones guardadas, el motor recibe B, L y h de todas las zapatas y la sección de cada viga."""
    base = grupo_zapatas.base_de_sistema(proyecto, sistema)
    pet = grupo_zapatas.derivar(proyecto, sistema.miembros, base)
    fila = {"footings": [{"label": z["label"], "B_m": 1.5, "L_m": 1.6, "h_m": 0.7} for z in pet["sistema"]["zapatas"]],
            "beams": [{"label": v["label"], "b_m": 0.30, "h_m": 0.80} for v in pet["sistema"]["vigas"]]}
    fijada = grupo_zapatas.fijar_geometria(pet, fila)
    otra = grupo_zapatas.derivar(proyecto, sistema.miembros, fijada)
    dto, faltan = motor.validar_peticion("grupo_zapatas", otra)
    assert faltan == []
    assert all((f.B_m, f.L_m, f.h_m) == (1.5, 1.6, 0.7) for f in dto.footings)
    assert all(v.beam is not None and (v.beam.b_m, v.beam.h_m) == (0.30, 0.80) for v in dto.beams)
    assert all(v.beam.d_m == pytest.approx(0.80 - 0.0925, abs=1e-3) for v in dto.beams)
    assert grupo_zapatas.derivar(proyecto, sistema.miembros, otra) == otra


def test_huellas_de_zapatas_y_vigas():
    fila = {"footings": [{"label": "A", "center_x_m": 1.0, "center_y_m": 2.0, "B_m": 2.0, "L_m": 1.0}],
            "beams": [{"label": "V", "axis": "X", "b_m": 0.25, "start_x_m": 2.0, "start_y_m": 2.0, "end_x_m": 5.0, "end_y_m": 2.0},
                      {"label": "W", "axis": "Y", "b_m": 0.25, "start_x_m": 1.0, "start_y_m": 3.0, "end_x_m": 1.0, "end_y_m": 3.0}]}
    hs = grupo_zapatas.huellas(None, fila)
    assert [h.pieza for h in hs] == ["zapata_A", "viga_V"]        # la viga sin vano no añade huella
    xs = [p[0] for p in hs[1].vertices]
    ys = [p[1] for p in hs[1].vertices]
    assert (min(xs), max(xs)) == (2.0, 5.0) and (min(ys), max(ys)) == (pytest.approx(1.875), pytest.approx(2.125))


def _como_etabs(datos):
    """Los muros como llegan de ETABS antes de declararlos: placas sin línea de origen, partidas «MY1-1», «MY1-2»."""
    for e in datos["elementos"]:
        if e["tipo"] == "muro":
            linea, pano = e["id"].split("_P")
            e.update(tipo="placa", id=f"MY{linea.split('_')[1]}-{pano}", confinado=None, linea_fuente=None,
                     vertical_bar=None, vertical_bar_hooked=None, vertical_bar_origin=None, vertical_bar_hooked_origin=None)
    return datos


def test_placas_de_etabs_se_tratan_como_muros_y_forman_lineas():
    """Defecto del 2026-11-16: «MY1-1: la columna no cabe en la zapata 4.00 × 4.00 m». La placa larga entraba como
    columna con zapata cuadrada propia. Ahora una placa esbelta entre dos columnas es un muro para las reglas."""
    datos = json.loads(PROYECTO.read_text(encoding="utf-8"))
    datos["grupos"] = []
    p = total.preparar(_como_etabs(datos))
    sistemas, fuera = grupo_zapatas.sistemas(p)
    assert fuera == {} and len(sistemas) == 1
    s = sistemas[0]
    assert {z["label"] for z in s.zapatas if z["pieza"]} == {"MY3-1", "MY4-1", "MY5-1"}
    sobre = {c["label"]: c["beam"] for c in s.cargas if c.get("beam")}
    assert sobre["MY1-1"] == "V 56-46" and sobre["MY2-5"] == "V 21-11"     # los tramos de una recta forman la línea
    assert not any(z["label"].startswith(("MY1", "MY2")) for z in s.zapatas)
    pet = grupo_zapatas.derivar(p, s.miembros, grupo_zapatas.base_de_sistema(p, s))
    dto, faltan = motor.validar_peticion("grupo_zapatas", pet)
    assert faltan == []
    assert next(f for f in dto.footings if f.label == "MY4-1").element_type == "PLACA"


def test_la_zapata_de_partida_nunca_es_mas_chica_que_su_elemento():
    from engine.foundation.footing_group import FootingGroupSearch, initial_group_geometry, maximum_sides, minimum_sides
    from tests.test_fase14_grupo_zapatas import COL, SUELO, VIGA, _cargas
    from engine.foundation.footing_group import FootingGroupLayout, GroupBeam, GroupFooting

    placa = COL.model_copy(update={"bx_m": 0.15, "by_m": 4.6})
    lay = FootingGroupLayout(label="p", footings=[
        GroupFooting(label="P", column=placa, loads=_cargas(300.0), x_m=0.0, y_m=0.0, edge_y="MAX", clearance_y_m=0.05),
        GroupFooting(label="C", column=COL, loads=_cargas(200.0), x_m=5.0, y_m=0.0)],
        beams=[GroupBeam(label="V", a="P", b="C", spec=VIGA)])
    s = FootingGroupSearch(side_max_m=4.0)
    g = initial_group_geometry(lay, s, SUELO)["P"]
    assert g.L_m >= 4.6 + 0.1 - 1e-9 and g.B_m < g.L_m                      # alargada, y la placa cabe con su holgura
    assert minimum_sides(lay.footings[0], s)[1] == pytest.approx(4.7)
    assert maximum_sides(lay.footings[0], s)[1] == pytest.approx(4.7)       # el tope no deja la placa fuera
