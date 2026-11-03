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
    assert "fuera de alcance" in _crear(BASE, "aislada", ["P1"], esperado=422)["detail"]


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
