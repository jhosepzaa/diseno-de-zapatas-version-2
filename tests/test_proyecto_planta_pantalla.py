"""Rutas de la pantalla «Proyecto en planta» (`api/proyecto_planta.py`, fase 8).

Envuelven las herramientas de planta sin reescribirlas. Se prueba lo que añaden:
- crear un grupo con su petición derivada, pendiente de aprobación;
- regenerar las peticiones antes de usar el proyecto;
- las piezas 3D, cuyas cotas se reconstruyen a mano desde la alternativa del motor y la Df.
"""

import copy

import pytest
from fastapi.testclient import TestClient

from api.server import app

cliente = TestClient(app)


def _cargas(P):
    return [{"tipo": "CM", "P_kN": P, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"},
            {"tipo": "CV", "P_kN": 0.4 * P, "Mx_kNm": 0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"}]


def _col(i, x, y, P, b=0.4):
    return {"id": i, "tipo": "columna", "seccion": {"forma": "cuadrada", "bx_m": b, "by_m": b},
            "x_m": x, "y_m": y, "cargas": _cargas(P)}


BASE = {
    "formato": "zapata-proyecto", "version": 2, "nombre": "pantalla f8",
    "materiales": {"fc_MPa": 21.0, "fy_MPa": 420.0},
    "terreno": {"lote": {"vertices": [{"x_m": 0, "y_m": 0}, {"x_m": 14, "y_m": 0},
                                      {"x_m": 14, "y_m": 12}, {"x_m": 0, "y_m": 12}]},
                "suelo": {"qadm_kPa": 200.0, "gamma_kNm3": 18.0, "Df_m": 1.5}},
    "elementos": [_col("C1", 0.25, 6, 600), _col("C2", 5.0, 6, 900), _col("C3", 9.0, 6, 800),
                  {"id": "P1", "tipo": "placa", "seccion": {"bx_m": 2.0, "by_m": 0.25}, "x_m": 7, "y_m": 10}],
    "criterios": {"holgura_minima_m": 0.1},
    # Rango estrecho alrededor de la solución, para que la prueba no espere al barrido completo.
    "plantillas": {"aislada": {"search": {"B_min_m": 2.6, "B_max_m": 3.0, "B_step_m": 0.1,
                                          "L_min_m": 2.6, "L_max_m": 3.0, "L_step_m": 0.1,
                                          "h_min_m": 0.5, "h_max_m": 0.8, "h_step_m": 0.05}},
                   "combinada": {"top_cover": {"case": "contacto_suelo_barras_grandes", "explicit_mm": None}}},
}


def _crear(proyecto, tipologia, miembros, esperado=200):
    r = cliente.post("/api/proyecto-planta/grupos/crear",
                     json={"proyecto": proyecto, "tipologia": tipologia, "miembros": miembros})
    assert r.status_code == esperado, r.text[:400]
    return r.json()


def _aprobar(proyecto):
    p = copy.deepcopy(proyecto)
    for g in p["grupos"]:
        g["aprobacion"] = {"estado": "aprobado", "decidido_en": "2026-10-31T00:00:00Z"}
    return p


def test_crear_un_grupo_lo_deja_pendiente_con_la_peticion_derivada_de_sus_elementos():
    r = _crear(BASE, "aislada", ["C2"])
    g = r["proyecto"]["grupos"][0]
    assert (r["grupo"], g["id"], g["tipologia"], g["miembros"]) == ("G1", "G1", "aislada", ["C2"])
    assert g["aprobacion"]["estado"] == "pendiente"
    assert g["propuesta"]["origen"] == "proyectista"
    # Lo derivado sale del elemento (sección y cargas) y del proyecto; lo del grupo, de la plantilla.
    assert g["peticion"]["column"]["bx_m"] == 0.4
    assert {c["kind"]: c["P_kN"] for c in g["peticion"]["load_cases"]} == {"CM": 900, "CV": 360}
    assert g["peticion"]["search"]["B_max_m"] == 3.0


def test_la_combinada_ordena_sus_miembros_a_lo_largo_de_su_eje():
    g = _crear(BASE, "combinada", ["C3", "C2"])["proyecto"]["grupos"][0]
    assert g["miembros"] == ["C2", "C3"]


def test_sin_los_datos_de_grupo_no_se_crea_y_se_dice_que_falta():
    r = _crear(BASE, "conectada", ["C1", "C2"], esperado=422)
    assert "Faltan datos de grupo de la conectada" in r["detail"]
    assert "analysis_model" in r["detail"]


def test_un_elemento_no_puede_estar_en_dos_grupos_vivos_ni_una_placa_en_ninguno():
    p = _crear(BASE, "aislada", ["C2"])["proyecto"]
    assert "Ya tienen grupo: C2 en G1" in _crear(p, "combinada", ["C2", "C3"], esperado=422)["detail"]
    # Rechazado, el elemento queda libre.
    p["grupos"][0]["aprobacion"] = {"estado": "rechazado", "decidido_en": "2026-10-31T00:00:00Z"}
    assert _crear(p, "aislada", ["C2"])["grupo"] == "G2"
    # P12-1 A: la placa rectangular se diseña como una columna alargada, así que entra en un grupo.
    # La placa en L sigue fuera de alcance (decisión del proyectista, 2026-11-05).
    assert _crear(BASE, "aislada", ["P1"])["grupo"] == "G1"
    con_l = copy.deepcopy(BASE)
    con_l["elementos"].append({"id": "PL", "tipo": "placa_L", "x_m": 3, "y_m": 3, "seccion": {"forma": "L", "alas": [
        {"cx_m": 0.0, "cy_m": 0.0, "bx_m": 1.0, "by_m": 0.25}, {"cx_m": 0.4, "cy_m": 0.5, "bx_m": 0.25, "by_m": 1.0}]}})
    assert "fuera de alcance" in _crear(con_l, "aislada", ["PL"], esperado=422)["detail"]


def test_disenar_da_el_estado_y_las_piezas_3d_reconstruidas_a_mano():
    p = _aprobar(_crear(BASE, "aislada", ["C2"])["proyecto"])
    r = cliente.post("/api/proyecto-planta/disenar", json={"proyecto": p})
    assert r.status_code == 200, r.text[:400]
    j = r.json()
    g = j["grupos"]["G1"]
    assert g["alternativa"] is not None
    # La alternativa elegida, pedida al motor por su cuenta con la misma petición.
    motor = cliente.post("/api/design", json=j["proyecto"]["grupos"][0]["peticion"]).json()
    fila = next(f for f in motor["table"] if f["id"] == g["alternativa"])
    zapata, columna = j["piezas"]["G1"]
    assert zapata["pieza"] == "zapata" and columna["pieza"] == "columna"
    # Fondo en −Df y cara superior en −Df + h.
    assert zapata["z_inf_m"] == pytest.approx(-1.5, abs=1e-12)
    assert zapata["z_sup_m"] - zapata["z_inf_m"] == pytest.approx(fila["h_m"], abs=1e-12)
    # Columna concéntrica: la huella B × L centrada en (5, 6).
    xs = [v[0] for v in zapata["vertices_m"]]
    ys = [v[1] for v in zapata["vertices_m"]]
    assert (min(xs) + max(xs)) / 2 == pytest.approx(5.0) and (min(ys) + max(ys)) / 2 == pytest.approx(6.0)
    assert max(xs) - min(xs) == pytest.approx(fila["B_m"]) and max(ys) - min(ys) == pytest.approx(fila["L_m"])
    # La columna arranca en la cara superior de su zapata.
    assert columna["elemento"] == "C2" and columna["z_inf_m"] == pytest.approx(zapata["z_sup_m"])
    # Quedan C1, C3 sin cimentación y la placa: el proyecto no puede ser conforme.
    assert j["status_label"] != "CONFORME"
    assert any("C1" in t and "C3" in t for t in j["pendientes"])


def test_un_elemento_movido_despues_de_agrupar_no_rompe_el_diseno():
    """La petición guardada del grupo queda vieja al editar el elemento: se regenera antes."""
    p = _aprobar(_crear(BASE, "aislada", ["C2"])["proyecto"])
    p["elementos"][1]["x_m"] = 5.5
    j = cliente.post("/api/proyecto-planta/disenar", json={"proyecto": p}).json()
    xs = [v[0] for v in j["piezas"]["G1"][0]["vertices_m"]]
    assert (min(xs) + max(xs)) / 2 == pytest.approx(5.5)


def test_las_piezas_van_en_si_aunque_el_proyecto_este_en_centimetros():
    p = _aprobar(_crear(BASE, "aislada", ["C2"])["proyecto"])
    r = cliente.post("/api/planta/proyecto/unidades", json={"proyecto": p, "unidades": {"length": "cm"}})
    assert r.status_code == 200, r.text[:300]
    j = cliente.post("/api/proyecto-planta/disenar", json={"proyecto": r.json()}).json()
    zapata = j["piezas"]["G1"][0]
    assert zapata["z_inf_m"] == pytest.approx(-1.5, abs=1e-9)
    xs = [v[0] for v in zapata["vertices_m"]]
    assert (min(xs) + max(xs)) / 2 == pytest.approx(5.0)


def test_comparar_y_candidatas_aceptan_un_proyecto_con_grupos_viejos():
    p = _crear(BASE, "aislada", ["C2"])["proyecto"]
    p["elementos"][1]["x_m"] = 5.5
    r = cliente.post("/api/proyecto-planta/comparar", json={"proyecto": p, "opciones": [
        [{"tipologia": "aislada", "miembros": ["C3"]}]]})
    assert r.status_code == 200, r.text[:300]
    assert r.json()["opciones"][0]["grupos"][0]["miembros"] == ["C3"]
    r = cliente.post("/api/proyecto-planta/candidatas", json={"proyecto": p})
    assert r.status_code == 200 and "candidatas" in r.json()


def test_la_posicion_de_la_combinada_la_elige_el_programa_salvo_que_se_declare():
    """Decisión A del proyectista (2026-11-03): sin declararla, la posición es None y el motor
    centra la resultante; el 0,25 m del contrato no se usa en la planta. Lo declarado se respeta."""
    g = _crear(BASE, "combinada", ["C2", "C3"])["proyecto"]["grupos"][0]
    assert g["peticion"]["search"]["first_column_edge_distance_m"] is None
    declarada = copy.deepcopy(BASE)
    declarada["plantillas"]["combinada"]["search"] = {"first_column_edge_distance_m": 0.6}
    g = _crear(declarada, "combinada", ["C2", "C3"])["proyecto"]["grupos"][0]
    assert g["peticion"]["search"]["first_column_edge_distance_m"] == 0.6
    # Un grupo guardado antes, sin el campo, lo recibe al regenerarse.
    from api.proyecto_planta import con_defectos_en_unidades
    p = _crear(BASE, "combinada", ["C2", "C3"])["proyecto"]
    p["grupos"][0]["peticion"]["search"].pop("first_column_edge_distance_m")
    regenerado = con_defectos_en_unidades(p)
    assert regenerado["grupos"][0]["peticion"]["search"]["first_column_edge_distance_m"] is None


def test_la_combinada_sin_recubrimiento_superior_no_se_crea():
    """Sin el recubrimiento de la cara superior el motor no diseña la combinada (E.060 §7.7.1
    depende de la exposición). El grupo no se crea, y se dice qué falta (fase 11, 2026-11-03)."""
    sin = copy.deepcopy(BASE)
    del sin["plantillas"]["combinada"]
    r = _crear(sin, "combinada", ["C2", "C3"], esperado=422)
    assert "recubrimiento de la cara superior (top_cover)" in r["detail"]


def test_columnas_con_distintos_casos_de_carga_dicen_como_completarlos():
    """F11-1 (A + B, 2026-11-03): una columna con sismo y otra sin él no se agrupan, y el 422 no
    dice «fuera de alcance» sino qué falta y cómo declararlo. Declarado en cero, se agrupan."""
    p = copy.deepcopy(BASE)
    sismo = [{"tipo": t, "P_kN": 10.0, "Mx_kNm": 5.0, "My_kNm": 0, "Hx_kN": 0, "Hy_kN": 0, "origen": "manual"}
             for t in ("SX", "SY")]
    p["elementos"][2]["cargas"] += sismo                       # C3 con sismo, C2 sin él
    r = _crear(p, "combinada", ["C2", "C3"], esperado=422)
    assert r["detail"].startswith("Faltan casos de carga")
    assert "Completar con cero los casos que faltan" in r["detail"]
    for c in sismo:                                             # lo que hace el botón de la pestaña 02
        p["elementos"][1]["cargas"].append({**c, "P_kN": 0.0, "Mx_kNm": 0.0})
    g = _crear(p, "combinada", ["C2", "C3"])["proyecto"]["grupos"][0]
    assert [k["name"] for k in g["peticion"]["columns"][0]["load_cases"]] == ["CM", "CV", "SX", "SY"]


# ----------------------------------------------------------- F11-4: rechazos del motor


def test_sin_aceptadas_el_grupo_dice_por_que_con_el_reparto_del_propio_motor():
    """Zapata imposible (B, L ≤ 1,0 m para 1260 kN con qa 200 kPa): el motor descarta todo, y la
    planta pasa su reparto tal cual, sin recontar ni reescribir."""
    p = copy.deepcopy(BASE)
    p["plantillas"]["aislada"]["search"].update({"B_min_m": 0.8, "B_max_m": 1.0, "L_min_m": 0.8, "L_max_m": 1.0})
    p = _aprobar(_crear(p, "aislada", ["C2"])["proyecto"])
    j = cliente.post("/api/proyecto-planta/disenar", json={"proyecto": p}).json()
    g = j["grupos"]["G1"]
    assert g["alternativa"] is None and g["estado"] == "FAIL"
    motor = cliente.post("/api/design", json=j["proyecto"]["grupos"][0]["peticion"]).json()
    assert motor["discarded"], "la prueba necesita descartes del motor"
    r = g["rechazos"]
    assert r["evaluadas"] == motor["summary"]["n_evaluated"]
    esperado = sorted(((d["reason"], d["count"], d["example_explanation"]) for d in motor["discarded"]),
                      key=lambda t: -t[1])
    assert [(m["motivo"], m["cuenta"], m["ejemplo"]) for m in r["motivos"]] == esperado
    assert r["busqueda_automatica"] is False and r["varias_causas_por_geometria"] is False

    # El comparador lleva lo mismo en cada grupo de cada opción.
    c = cliente.post("/api/proyecto-planta/comparar",
                     json={"proyecto": p, "opciones": [[{"tipologia": "aislada", "miembros": ["C2"]}]]}).json()
    assert c["opciones"][0]["grupos"][0]["rechazos"]["motivos"] == r["motivos"]


def test_con_alternativa_aceptada_no_se_listan_rechazos():
    p = _aprobar(_crear(BASE, "aislada", ["C2"])["proyecto"])
    g = cliente.post("/api/proyecto-planta/disenar", json={"proyecto": p}).json()["grupos"]["G1"]
    assert g["alternativa"] is not None and g["rechazos"] is None


def _evaluacion(tipologia, respuesta, busqueda):
    from planta.evaluacion import Evaluacion
    from planta.motor import Resultado
    ev = Evaluacion("G1", tipologia, ["C1", "C2"], peticion={"search": busqueda})
    ev.resultado = Resultado(tipologia, evaluadas=10, nota="nota", respuesta=respuesta)
    return ev


def test_rechazos_de_la_conectada_y_la_combinada_desde_su_respuesta():
    from api.proyecto_planta import rechazos_del_motor
    conectada = {
        "headline": "Ninguna terna aceptada. Diagnóstico: …",
        "rejections_by_reason": {"GEOMETRIA_IMPOSIBLE": 3, "NO_CUMPLE": 7},
        "rejected": [{"reason": "NO_CUMPLE", "detail": "primero"}, {"reason": "NO_CUMPLE", "detail": "segundo"},
                     {"reason": "GEOMETRIA_IMPOSIBLE", "detail": "no cabe"}],
    }
    r = rechazos_del_motor(_evaluacion("conectada", conectada, {"auto_ranges": True}))
    assert r["titular"] == conectada["headline"] and r["evaluadas"] == 10 and r["nota_busqueda"] == "nota"
    assert [(m["motivo"], m["cuenta"], m["ejemplo"]) for m in r["motivos"]] == [
        ("NO_CUMPLE", 7, "primero"), ("GEOMETRIA_IMPOSIBLE", 3, "no cabe")]
    assert r["busqueda_automatica"] is True
    # Un motivo sin ejemplo en la muestra de `rejected` queda sin ejemplo: no se inventa.
    conectada["rejections_by_reason"]["DESPEGUE"] = 1
    assert rechazos_del_motor(_evaluacion("conectada", conectada, {}))["motivos"][-1] == {
        "motivo": "DESPEGUE", "cuenta": 1, "causa_principal": None, "ejemplo": "", "referencias": []}

    # Con todos los rangos en planta declarados, la búsqueda no es automática.
    rangos = {f"{z}_{d}_{m}_m": 1.0 for z in ("ext", "int") for d in ("long", "transv") for m in ("min", "max")}
    assert rechazos_del_motor(_evaluacion("conectada", conectada, rangos))["busqueda_automatica"] is False
    del rangos["int_transv_max_m"]
    assert rechazos_del_motor(_evaluacion("conectada", conectada, rangos))["busqueda_automatica"] is True

    combinada = {
        "discard_groups": [
            {"label": "Presión", "aspect": "qmax > qadm", "count": 4, "primary_count": 2,
             "example": {"length_m": 3, "width_m": 2, "h_m": 0.5, "texts": ["a.", "b."]},
             "code_references": ["E.060 §15.2.3"]},
            {"label": "Punzonamiento", "aspect": "C2", "count": 6, "primary_count": 6, "example": None,
             "code_references": []}],
        "unresolved_groups": [{"reason": "La carga vertical total debe ser positiva", "count": 1}],
    }
    r = rechazos_del_motor(_evaluacion("combinada", combinada, {"length_min_m": 3.0}))
    assert [(m["motivo"], m["cuenta"], m["causa_principal"], m["ejemplo"]) for m in r["motivos"]] == [
        ("Punzonamiento — C2", 6, 6, ""), ("Presión — qmax > qadm", 4, 2, "a. b."),
        ("La carga vertical total debe ser positiva", 1, None, "")]
    assert r["motivos"][1]["referencias"] == ["E.060 §15.2.3"]
    assert r["varias_causas_por_geometria"] is True and r["busqueda_automatica"] is True
    assert r["titular"] == ""


def test_sin_resultado_o_con_aceptadas_no_hay_rechazos():
    from api.proyecto_planta import rechazos_del_motor
    from planta.evaluacion import Evaluacion
    from planta.motor import Aceptada
    from engine.results.status import CheckStatus
    assert rechazos_del_motor(Evaluacion("G1", "aislada", ["C1"])) is None
    ev = _evaluacion("aislada", {"discarded": []}, {})
    ev.resultado.aceptadas.append(Aceptada("A", CheckStatus.PASS, "CONFORME", [], 1.0, 10.0, {}))
    assert rechazos_del_motor(ev) is None
    ev = _evaluacion("aislada", {}, {})
    ev.resultado.error = "422"
    assert rechazos_del_motor(ev) is None
