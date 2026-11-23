"""C2 con el motor real: evaluación, comparador, lotes y candidatas.

Datos de cargas, suelo y materiales: los del ejemplo 3.4.1 de Aragón (proyectos/), en sus
unidades. Rangos de búsqueda MANUALES y estrechos alrededor de la solución que el motor
encuentra con rangos automáticos (3,90 × 2,70 m), para que cada diseño tarde menos de un
segundo (encargo §4, C2: plantas pequeñas y rangos manuales hasta la fase 7).

Comprobación independiente de las huellas: la ESCENA 3D que entrega el motor, en su propio
marco, sitúa la columna respecto de la zapata. La huella reconstruida por la planta tiene
que dar las mismas posiciones relativas sin haber leído la escena.
"""

import copy
import json
from pathlib import Path

import pytest

from engine.results.status import CheckStatus
from engine.results.vocabulary import status_label
from planta import candidatas, comparador, modelo
from planta.evaluacion import evaluar

RAIZ = Path(__file__).resolve().parents[2]
AR = json.loads((RAIZ / "proyectos/Aragon-CR2-3.4.1-aislada.zapata.json").read_text(encoding="utf-8"))["peticion"]
CARGAS = [{"tipo": c["name"], "P_kN": c["P_kN"], "Mx_kNm": c["Mx_kNm"], "My_kNm": c["My_kNm"]} for c in AR["load_cases"]]
PLANTILLAS = {
    "aislada": {"search": {"B_min_m": 3.7, "B_max_m": 4.3, "B_step_m": 0.1, "L_min_m": 2.7, "L_max_m": 2.9,
                           "L_step_m": 0.1, "h_min_m": 0.6, "h_max_m": 0.7, "h_step_m": 0.05}},
    "combinada": {"search": {"length_min_m": 6.5, "length_max_m": 7.5, "length_step_m": 0.2, "width_min_m": 2.5,
                             "width_max_m": 3.3, "width_step_m": 0.2, "h_min_m": 0.6, "h_max_m": 0.9, "h_step_m": 0.1,
                             "first_column_edge_distance_m": None},
                  "top_cover": {"explicit_mm": 50}},
    "conectada": {"analysis_model": "CUERPO_RIGIDO", "couple_transfer_mode": "EQUILIBRIO_EN_CIMENTACION",
                  "beam": {"b_m": 0.35, "h_m": 1.0, "d_m": 0.9, "support_mode": "SIN_APOYO", "self_weight_mode": "DESPRECIADO"},
                  "exterior": {"hook_type_x": "90", "hook_type_y": "90"},
                  "search": {"ext_long_min_m": 2.5, "ext_long_max_m": 2.5, "ext_transv_min_m": 4.0, "ext_transv_max_m": 4.0,
                             "int_long_min_m": 4.0, "int_long_max_m": 4.0, "int_transv_min_m": 2.5, "int_transv_max_m": 2.5,
                             "h_min_m": 0.5, "h_max_m": 1.2, "h_step_m": 0.1}},
}


def _col(i, x, y):
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": 0.45, "by_m": 0.45},
            "x_m": x, "y_m": y, "cargas": copy.deepcopy(CARGAS)}


def _datos(elementos, plantillas=PLANTILLAS, criterios=None, grupos=()):
    suelo = {k: v for k, v in AR["soil"].items() if k != "allow_seismic_reduction_80pct"}
    return {
        "formato": "zapata-proyecto", "version": 2, "nombre": "C2", "unidades": AR["units"], "materiales": AR["materials"],
        "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 12, "y_m": 0}, {"x_m": 12, "y_m": 10}, {"x_m": 0, "y_m": 10}]},
                    "perfil_suelo": "S3", "zona_sismica": 4, "suelo": suelo},
        "elementos": elementos, "plantillas": copy.deepcopy(plantillas),
        "criterios": {"holgura_minima_m": 0.3, "distancia_busqueda_vecino_m": 6.0} if criterios is None else criterios,
        "grupos": list(grupos),
    }


# C1 junto al lindero x = 0; C2 y C3 a 3 m: sus aisladas de 3,90 m se superponen.
PLANTA = [_col("C1", 1.0, 5), _col("C2", 6.5, 5), _col("C3", 9.5, 5)]


@pytest.fixture(scope="module")
def proyecto():
    return modelo.abrir(_datos(PLANTA))


@pytest.fixture(scope="module")
def aisladas(proyecto):
    return {e.id: evaluar(proyecto, e.id, "aislada", [e.id]) for e in proyecto.elementos}


def _relativa(huella, columna_xy):
    xs, ys = [p[0] for p in huella.vertices], [p[1] for p in huella.vertices]
    return (columna_xy[0] - (min(xs) + max(xs)) / 2, columna_xy[1] - (min(ys) + max(ys)) / 2,
            max(xs) - min(xs), max(ys) - min(ys))


def test_aislada_que_cabe_y_rotulo_del_motor_sin_reescribir(aisladas):
    ev = aisladas["C2"]
    assert ev.elegida is not None and ev.posicion_en_orden_del_motor == 0
    assert all(t.status is (CheckStatus.INFO if t.id.endswith(('.barra_vertical', '.ganchos_supuestos')) else CheckStatus.PASS) for t in ev.traza)
    # Geometría PASS y procedencia INFO: el rótulo es el del motor, sin reescribir el mapa.
    assert ev.rotulo == ev.elegida.status_label == status_label(ev.elegida.status, ev.elegida.open_tbds)
    escena = ev.resultado.respuesta["top"][0]["scene"]
    assert escena["alternative_id"] == ev.elegida.id
    dx, dy, B, L = _relativa(ev.huellas[0], (6.5, 5.0))
    assert (dx, dy) == pytest.approx((escena["column"]["center"]["x"] - escena["footing"]["center"]["x"],
                                      escena["column"]["center"]["y"] - escena["footing"]["center"]["y"]))
    assert (B, L) == pytest.approx((escena["footing"]["size"]["x"], escena["footing"]["size"]["y"]))


def test_aislada_que_no_cabe_queda_rechazada_con_su_traza(aisladas):
    ev = aisladas["C1"]
    assert ev.elegida is None and ev.estado is CheckStatus.FAIL and ev.rotulo == "RECHAZADA"
    assert ev.descartadas_por_planta == len(ev.resultado.aceptadas) > 0
    assert "Ninguna de las" in ev.motivos[0]


def test_combinada_huella_frente_a_la_escena(proyecto):
    ev = evaluar(proyecto, "G", "combinada", ["C3", "C2"])        # el orden lo pone la planta
    assert ev.miembros == ["C2", "C3"] and ev.elegida is not None
    escena = ev.resultado.respuesta["top"][0]["scene"]
    assert escena["alternative_id"] == ev.elegida.id
    zapata = escena["footing"]["center"]
    for etiqueta, xy in (("C2", (6.5, 5.0)), ("C3", (9.5, 5.0))):
        col = next(c for c in escena["columns"] if c["label"] == etiqueta)
        dx, dy, largo, ancho = _relativa(ev.huellas[0], xy)
        assert (dx, dy) == pytest.approx((col["x_m"] - zapata["x"], col["y_m"] - zapata["y"]))
    assert (largo, ancho) == pytest.approx((escena["footing"]["size"]["x"], escena["footing"]["size"]["y"]))


def test_conectada_huellas_frente_a_la_escena(proyecto):
    ev = evaluar(proyecto, "G", "conectada", ["C1", "C2"])
    assert ev.elegida is not None and ev.elegida.open_tbds
    assert ev.rotulo == "NO VERIFICADA"           # TBD-C1 sin declarar: nunca conforme
    escena = ev.resultado.respuesta["accepted"][0]["scene"]
    assert escena["alternative_id"] == ev.elegida.id
    piezas = {h.pieza: h for h in ev.huellas}
    for pieza, caja, columna, xy in (("zapata_exterior", "exterior_footing", "exterior_column", (1.0, 5.0)),
                                     ("zapata_interior", "interior_footing", "interior_column", (6.5, 5.0))):
        dx, dy, sx, sy = _relativa(piezas[pieza], xy)
        assert (dx, dy) == pytest.approx((escena[columna]["center"]["x"] - escena[caja]["center"]["x"],
                                          escena[columna]["center"]["y"] - escena[caja]["center"]["y"]))
        assert (sx, sy) == pytest.approx((escena[caja]["size"]["x"], escena[caja]["size"]["y"]))
    dx, _, sx, sy = _relativa(piezas["viga"], (1.0, 5.0))
    assert dx == pytest.approx(escena["exterior_column"]["center"]["x"] - escena["beam"]["center"]["x"])
    assert (sx, sy) == pytest.approx((escena["beam"]["size"]["x"], escena["beam"]["size"]["y"]))
    # La exterior queda al ras del lindero x = 0, que es lo que la planta le pasó al motor.
    assert min(p[0] for p in piezas["zapata_exterior"].vertices) == pytest.approx(0.0)


def test_comparador_aisladas_que_se_pisan_frente_a_combinada(proyecto):
    r = comparador.comparar(proyecto, [
        [{"tipologia": "aislada", "miembros": ["C2"]}, {"tipologia": "aislada", "miembros": ["C3"]}],
        [{"tipologia": "combinada", "miembros": ["C2", "C3"]}],
    ])
    dos_aisladas, combinada = r["opciones"]
    assert [i["status"] for i in dos_aisladas["interferencias"]] == ["FAIL"]
    assert dos_aisladas["status_label"] == "RECHAZADA"
    assert combinada["status_label"] == "CONFORME" and combinada["interferencias"] == []
    assert combinada["volumen_concreto_m3"] == combinada["grupos"][0]["volumen_concreto_m3"]
    vol = [o["volumen_concreto_m3"] for o in r["opciones"]]
    assert r["orden_del_motor"] == sorted([1, 2], key=lambda n: vol[n - 1])


def test_comparador_dice_lo_que_falta_y_no_lo_completa():
    p = modelo.abrir(_datos(PLANTA, plantillas={k: v for k, v in PLANTILLAS.items() if k != "conectada"}))
    r = comparador.comparar(p, [[{"tipologia": "conectada", "miembros": ["C1", "C2"]}]])
    g = r["opciones"][0]["grupos"][0]
    faltan = " ".join(g["datos_faltantes"])
    for dato in ("analysis_model", "couple_transfer_mode", "beam"):
        assert dato in faltan
    assert g["estado"] is None and r["opciones"][0]["status_label"] is None and r["sin_orden"] == [1]


def _aprobado(gid, tipologia, miembros, p):
    from planta import derivacion
    base = copy.deepcopy(PLANTILLAS[tipologia])
    if tipologia == "combinada":
        base["search"]["longitudinal_direction"] = "X"
    return {"id": gid, "tipologia": tipologia, "miembros": miembros, "propuesta": {"origen": "proyectista"},
            "aprobacion": {"estado": "aprobado", "decidido_en": "2026-10-29T12:00:00Z"},
            "peticion": derivacion.peticion_efectiva(p, tipologia, miembros, base)}


def test_lotes_interferencia_entre_grupos_aprobados(proyecto):
    grupos = [_aprobado("G1", "conectada", ["C1", "C2"], proyecto), _aprobado("G2", "aislada", ["C3"], proyecto)]
    p = modelo.abrir(_datos(PLANTA, grupos=grupos))
    r = comparador.disenar_planta(p)
    # Interior de la conectada [4,5; 8,5] y aislada de C3 [7,55; 11,45]: se superponen.
    assert [i["status"] for i in r["interferencias"]] == ["FAIL"]
    assert r["estado_proyecto"] == "FAIL" and r["status_label"] == "RECHAZADA"
    assert r["pendientes"] == []
    # E.030 art. 65.1: S3 en zona 4 → aplica, y solo informa.
    assert r["aviso_e030_65_1"]["aplica"] is True


def test_lotes_elemento_sin_cimentacion_impide_conforme(proyecto):
    p = modelo.abrir(_datos(PLANTA, grupos=[_aprobado("G1", "combinada", ["C2", "C3"], proyecto)]))
    r = comparador.disenar_planta(p)
    assert r["grupos"]["G1"]["status_label"] == "CONFORME"  # Barra supuesta aprobada, anclaje verificado.
    assert r["estado_proyecto"] == "NO VERIFICADO" and r["status_label"] == "NO VERIFICADA"
    assert "C1" in r["pendientes"][0]


def test_aviso_e030_no_cambia_estados(proyecto):
    datos = _datos(PLANTA, grupos=[_aprobado("G1", "combinada", ["C2", "C3"], proyecto)])
    datos["terreno"]["perfil_suelo"], datos["terreno"]["zona_sismica"] = "S1", 2
    sin = comparador.disenar_planta(modelo.abrir(datos))
    con = comparador.disenar_planta(modelo.abrir(_datos(PLANTA, grupos=[_aprobado("G1", "combinada", ["C2", "C3"], proyecto)])))
    assert sin["aviso_e030_65_1"]["aplica"] is False and con["aviso_e030_65_1"]["aplica"] is True
    assert (sin["estado_proyecto"], sin["status_label"]) == (con["estado_proyecto"], con["status_label"])


def test_alternativa_elegida_inexistente_no_se_sustituye(proyecto):
    grupo = _aprobado("G1", "combinada", ["C2", "C3"], proyecto)
    grupo["alternativa_elegida"] = "COMB-999"
    r = comparador.disenar_planta(modelo.abrir(_datos(PLANTA, grupos=[grupo])))
    g = r["grupos"]["G1"]
    assert g["alternativa"] is None and "no se sustituye" in g["motivos"][0]


def test_candidatas_r1_y_r2(proyecto, aisladas):
    r = candidatas.listar(proyecto, aisladas)
    reglas = {(c["regla"], c["tipologia"], tuple(c["miembros"])) for c in r["candidatas"]}
    assert ("R1", "combinada", ("C2", "C3")) in reglas
    assert ("R2", "conectada", ("C1", "C2")) in reglas and ("R2", "combinada", ("C1", "C2")) in reglas
    assert all(c["fuera_de_alcance"] is None for c in r["candidatas"])
    assert r["umbrales_faltantes"] == []


def test_candidatas_r3_esquina_y_umbrales_faltantes():
    datos = _datos([_col("C1", 1.0, 1.0), _col("C2", 6.5, 1.0)], criterios={})
    p = modelo.abrir(datos)
    evs = {e.id: evaluar(p, e.id, "aislada", [e.id]) for e in p.elementos}
    sin = candidatas.listar(p, evs)
    # Sin holgura declarada, R1 usa la del programa, 0,10 m (decisión del proyectista,
    # 2026-11-03), y lo dice; solo falta la distancia de búsqueda.
    assert sin["candidatas"] == []
    assert sin["umbrales_faltantes"] == ["criterios.distancia_busqueda_vecino_m (R2 y R3 no buscan vecino)"]
    assert any("0,10 m, criterio del programa" in n for n in sin["notas"])
    datos["criterios"] = {"holgura_minima_m": 0.3, "distancia_busqueda_vecino_m": 6.0}
    p = modelo.abrir(datos)
    r = candidatas.listar(p, evs)
    (k,) = [c for c in r["candidatas"] if c["regla"] == "R3"]
    assert k["tipologia"] == "combinada" and k["miembros"] == ["C1", "C2"]
    assert "un solo lindero" in k["motivo"]
    assert not any(c["tipologia"] == "conectada" for c in r["candidatas"])


def test_las_salidas_casan_con_los_esquemas_del_agente(proyecto, aisladas):
    """Lo que ve el agente (planta/herramientas.py) es exactamente lo que devuelven las herramientas."""
    from planta import herramientas as h

    r = comparador.comparar(proyecto, [[{"tipologia": "combinada", "miembros": ["C2", "C3"]}]])
    h.CompararAlternativasSalida.model_validate(r)
    h.ListarCandidatasSalida.model_validate(candidatas.listar(proyecto, aisladas))
    grupo = _aprobado("G1", "combinada", ["C2", "C3"], proyecto)
    h.DisenarPlantaSalida.model_validate(comparador.disenar_planta(modelo.abrir(_datos(PLANTA, grupos=[grupo]))))
