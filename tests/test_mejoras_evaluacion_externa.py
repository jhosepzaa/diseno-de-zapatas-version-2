"""Mejoras M1 a M10 de la evaluación con documentos externos (docs/evaluacion_documentos_externos_2026_11_23.md).

Cada prueba reconstruye su valor a mano con los datos del documento externo, sin llamar al código que se prueba para
obtener el esperado.
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from api.server import app

G = 9.80665
UNITS = dict(force="tonf", moment="tonf·m", pressure="kgf/cm²", strength="kgf/cm²", length="m", unit_weight="tonf/m³")
DEFS = [dict(name="S1", type="SERVICIO", factors={"CM": 1.0, "CV": 1.0}),
        dict(name="U1", type="FACTORIZADA", factors={"CM": 1.4, "CV": 1.7})]


@pytest.fixture(scope="module")
def cli():
    return TestClient(app)


def pachitea_z1(**extra):
    """Expediente de Pachitea, zapata Z-1: 1,75 × 1,65 × 0,50 m, columna 0,50 × 0,40 m, Pu = 50,85 t."""
    req = dict(units=UNITS, column=dict(shape="rectangular", bx_m=0.50, by_m=0.40),
               materials=dict(fc_MPa=210.0, fy_MPa=4200.0, concrete_unit_weight_kNm3=2.40),
               soil=dict(qadm_kPa=1.41, pressure_basis="NETA", gamma_kNm3=1.80, Df_m=1.80, surcharge_kPa=0.05),
               search=dict(B_min_m=1.75, B_max_m=1.75, L_min_m=1.65, L_max_m=1.65, h_min_m=0.50, h_max_m=0.50,
                           hook_type_x="90", hook_type_y="90"),
               load_cases=[dict(name="CM", kind="CM", P_kN=20.33), dict(name="CV", kind="CV", P_kN=13.17)],
               combination_definitions=DEFS, top_n=1)
    for k, v in extra.items():
        req[k] = {**req[k], **v} if isinstance(v, dict) else v
    return req


# ------------------------------------------------------------------ M8 · flexión por metro de ancho

def test_m8_flexion_por_metro_reproduce_la_memoria_de_pachitea(cli):
    t = cli.post("/api/design", json=pachitea_z1()).json()["top"][0]
    # Memoria: Wu = Pu/Az = 50,85/(1,75·1,65) = 17,61 t/m²; Lv = (1,75 − 0,50)/2 = 0,625 m; Mu = 17,61·0,625²/2.
    qu = (1.4 * 20.33 + 1.7 * 13.17) / (1.75 * 1.65)
    mu_x = qu * 0.625 ** 2 / 2
    assert t["Mu_x_kNm_per_m"] / G == pytest.approx(mu_x, rel=2e-3)
    assert mu_x == pytest.approx(3.44, abs=0.01)                       # el valor que escribe la memoria
    assert t["flexure_width_x_m"] == pytest.approx(1.65) and t["cantilever_x_m"] == pytest.approx(0.625)
    assert t["Mu_x_kNm_per_m"] == pytest.approx(t["Mu_x_kNm"] / 1.65)
    assert t["As_min_y_cm2_per_m"] == pytest.approx(t["As_min_y_cm2"] / 1.75)


def test_m8_la_memoria_de_la_aislada_trae_la_tabla_por_metro(cli):
    r = cli.post("/api/report", json=pachitea_z1())
    assert r.status_code == 200 and "Flexión por metro de ancho" in r.text


# ------------------------------------------------------------------ M10 · desglose de la presión de servicio

def _seccion(html: str, titulo: str, largo: int = 3000) -> str:
    import re
    i = html.find(titulo)
    assert i >= 0, titulo
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " | ", html[i:i + largo]))


def test_m10_desglose_de_la_presion_de_servicio_en_la_memoria_de_la_aislada(cli):
    texto = _seccion(cli.post("/api/report", json=pachitea_z1()).text, "Desglose de la presión de servicio")
    A = 1.75 * 1.65
    w_zap = A * 0.50 * 2.40                     # tonf
    w_rel = A * (1.80 - 0.50) * 1.80
    sc = 0.5 * A                                # 0,05 kgf/cm² = 0,5 tonf/m²
    q = lambda f: f / A / 10                    # tonf/m² -> kgf/cm²
    assert "(S1, A = 2.888 m²)" in texto or "(S1, A = 2.887 m²)" in texto
    for fila, fuerza, presion in (("Columna(s), P/A", 33.50, q(33.50)), ("W_zap/A", w_zap, q(w_zap)),
                                  ("W_rell/A", w_rel, q(w_rel)), ("s/c", sc, q(sc))):
        assert f"{fila} | | {fuerza:.2f} | | {presion:.2f}" in texto, fila
    media = q(33.50 + w_zap + w_rel + sc)
    assert f"Presión media (suma) | | — | | {media:.2f}" in texto
    # Base NETA: se resta γ·Df = 1,80·1,80 = 3,24 tonf/m² del pico (concéntrica: pico = media).
    sobrecapa = 1.80 * 1.80 / 10                # kgf/cm²
    assert f"γ·Df (base NETA declarada) | | — | | {sobrecapa:.2f}" in texto
    assert f"{media - sobrecapa:.2f} ≤ 1.41" in texto


def test_m10_desglose_de_la_presion_de_servicio_en_la_memoria_de_la_combinada(cli):
    from tests.test_api_combined_phase2 import _request
    texto = _seccion(cli.post("/api/report-combined", json=_request()).text, "Desglose de la presión de servicio")
    # S1 de las dos columnas: 1078 + 2157 kN; sin s/c declarada.
    assert "Columna(s), P/A | | 3235.00" in texto
    assert "Sobrecarga sobre el terreno, s/c | | 0.00 | | 0.00" in texto
    assert "base NETA" not in texto.split("Términos sobre")[0]


# ------------------------------------------------------------------ M6 · base NETA: definición y aviso

def test_m6_con_base_neta_la_api_avisa_de_la_presion_neta_peruana(cli):
    avisos = cli.post("/api/design", json=pachitea_z1()).json()["input_warnings"]
    neta = [a for a in avisos if a["field"] == "pressure_basis"]
    assert len(neta) == 1
    assert "q_neta = q_bruta − γ·Df" in neta[0]["message"] and "σn = σt − γm·hf − s/c" in neta[0]["message"]
    assert "declare σt con base BRUTA" in neta[0]["message"]
    # Con base BRUTA no hay aviso: la base y el cálculo no cambian (M6: aclarar y advertir).
    bruta = cli.post("/api/design", json=pachitea_z1(soil={"pressure_basis": "BRUTA"})).json()["input_warnings"]
    assert not [a for a in bruta if a["field"] == "pressure_basis"]


def test_m6_la_memoria_escribe_que_entiende_por_cada_base(cli):
    neta = cli.post("/api/report", json=pachitea_z1()).text
    assert "Base NETA (Terzaghi): q_neta = q_bruta − γ·Df" in neta and "Aviso sobre la base NETA" in neta
    bruta = cli.post("/api/report", json=pachitea_z1(soil={"pressure_basis": "BRUTA", "qadm_kPa": 2.0})).text
    assert "Base BRUTA: presión total en el nivel de desplante" in bruta and "Aviso sobre la base NETA" not in bruta


def test_m6_el_aviso_no_cambia_ningun_resultado(cli):
    """La misma petición da la misma presión con o sin el aviso: solo se informa."""
    t = cli.post("/api/design", json=pachitea_z1()).json()["top"][0]
    # Pico bruto concéntrico = media del desglose de M10, menos γ·Df = 3,24 tonf/m².
    A = 1.75 * 1.65
    q_bruta = (33.50 + A * 0.50 * 2.40 + A * 1.30 * 1.80 + 0.5 * A) / A
    assert t["qmax_kPa"] / G == pytest.approx(q_bruta, rel=1e-4)


# ------------------------------------------------------------------ M1 · grado del acero declarado

def test_m1_con_grado_60_el_umbral_de_9_7_2_se_lee_con_el_grado_y_el_calculo_con_el_fy_declarado(cli):
    sin = cli.post("/api/design", json=pachitea_z1()).json()["top"][0]
    con = cli.post("/api/design", json=pachitea_z1(materials={"steel_grade": "GRADO_60"})).json()["top"][0]
    # 4200 kgf/cm² = 411,9 MPa < 420: sin grado, ρ = 0,0020 (D-2); con Grado 60, 0,0018 (la de la memoria).
    assert sin["As_min_x_cm2"] == pytest.approx(0.0020 * 1.65 * 0.50 * 1e4, rel=1e-9)
    assert con["As_min_x_cm2"] == pytest.approx(0.0018 * 1.65 * 0.50 * 1e4, rel=1e-9)
    assert con["As_min_y_cm2"] == pytest.approx(0.0018 * 1.75 * 0.50 * 1e4, rel=1e-9)
    # El As requerido por flexión sigue con fy = 411,9 MPa: no cambia con el grado.
    assert con["As_req_x_cm2"] == pytest.approx(sin["As_req_x_cm2"], rel=1e-12)
    entrada = next(e for e in con["trace"] if e["id"] == "rho_min_fy_threshold")
    assert entrada["status"] == "INFO" and "GRADO_60" in entrada["equation_substituted"]
    assert entrada["result_value"] == 0.0018


def test_m1_el_grado_no_admite_un_acero_de_otra_resistencia(cli):
    r = cli.post("/api/design", json=pachitea_z1(materials={"fy_MPa": 2800.0, "steel_grade": "GRADO_60"}))
    assert r.status_code == 422 and "no corresponde" in r.text


def test_m1_el_grado_tambien_rige_la_combinada():
    from tests.test_api_combined_phase2 import _design, _request
    req = _request()
    req["materials"] = {**req["materials"], "fy_MPa": 4200.0 * G / 100.0}      # 411,88 MPa, escrito en SI
    sin = _design(req)["top"][0]
    req["materials"]["steel_grade"] = "GRADO_60"
    con = _design(req)["top"][0]
    rho = lambda t: next(e for e in t["trace"] if e["id"] == "rho_min_fy_threshold")["result_value"]
    assert rho(sin) == 0.0020 and rho(con) == 0.0018


# ------------------------------------------------------------------ M5 · ganchos de la parrilla inferior

def test_m5_la_combinada_recibe_los_ganchos_declarados_de_su_parrilla_inferior():
    """La API los lleva al motor (`bottom_hooks`); sin declarar, barra recta como siempre."""
    from tests.test_api_combined_phase2 import _design, _request
    recta = _design(_request())["top"][0]
    req = _request()
    req["search"] = {**req["search"], "hook_type_longitudinal": "90", "hook_type_transverse": "90"}
    gancho = _design(req)["top"][0]
    assert gancho["bottom_face"]["ld_required_m"] < recta["bottom_face"]["ld_required_m"]
    assert any("Gancho de 90° declarado" in h for e in gancho["trace"] for h in e["hypotheses"])
    assert not any("Gancho de 90° declarado" in h for e in recta["trace"] for h in e["hypotheses"])


def test_m1_m5_cambiar_unidades_conserva_lo_declarado_y_no_anade_lo_que_no_estaba(cli):
    """Campos aditivos (`_CAMPOS_ADITIVOS`): sin declarar no aparecen al reescribir; declarados, se conservan."""
    sin = pachitea_z1()
    r = cli.post("/api/units/rewrite", json={"typology": "aislada", "units": sin["units"], "request": sin}).json()
    assert "steel_grade" not in r["request"]["materials"]
    con = pachitea_z1(materials={"steel_grade": "GRADO_60"})
    r = cli.post("/api/units/rewrite", json={"typology": "aislada", "units": con["units"], "request": con}).json()
    assert r["request"]["materials"]["steel_grade"] == "GRADO_60"


# ------------------------------------------------------------------ M2 · corrida que no cabe: combinada bajo muro

def _muro_corto():
    """Muro de 4 m con Df = 2,5 m: ningún ancho cumple a la vez L > 10B y Df/B ≤ 5."""
    from tests.test_fase13_corrida import _peticion
    p = _peticion()
    p["columns"] = [p["columns"][0], {**p["columns"][1], "distance_from_first_m": 2.0},
                    {**p["columns"][2], "distance_from_first_m": 4.0}]
    p["soil"] = {**p["soil"], "Df_m": 2.5}
    return p


def test_m2_la_corrida_que_cumple_sigue_siendo_corrida(cli):
    from tests.test_fase13_corrida import _peticion
    j = cli.post("/api/design-strip", json=_peticion()).json()
    assert j["designed_as"] == "corrida" and j["strip_fallback_note"] == ""
    assert j["top"][0]["length_m"] > 10 * j["top"][0]["width_m"]


def test_m2_sin_corrida_por_proporcion_se_verifica_la_combinada_bajo_muro_con_el_mismo_modelo(cli):
    j = cli.post("/api/design-strip", json=_muro_corto()).json()
    assert j["designed_as"] == "combinada" and "E.050 art. 23.3" in j["strip_fallback_note"]
    t = j["top"][0]
    traza = {e["id"]: e for e in t["trace"]}
    assert traza["strip_as_combined"]["status"] == "INFO"
    assert traza["shape_ratio"]["status"] == "PASS" and max(t["length_m"], t["width_m"]) / min(t["length_m"], t["width_m"]) <= 10
    # Mismo modelo bajo muro: transversal por metro bajo el muro y sección del muro.
    assert "transverse_strip_A" in traza and "element_section_A" in traza
    assert "combinada bajo muro" in traza["transverse_strip_A"]["description"]
    # Las cargas no se mueven: la resultante de servicio es la de los nudos y la columna (60 + 180 + 60 kN).
    assert traza["contact_pressure"]["status"] in ("PASS", "NOT_VERIFIED", "NO VERIFICADO")
    memoria = cli.post("/api/report-strip", json=_muro_corto())
    assert memoria.status_code == 200 and "Zapata combinada bajo el muro A" in memoria.text


def test_m2_si_tampoco_hay_combinada_se_entrega_la_corrida_y_se_dice(cli):
    from tests.test_fase13_corrida import _peticion
    p = _peticion()
    p["search"] = {**p["search"], "auto_ranges": False, "length_min_m": 18.0, "length_max_m": 18.0,
                   "width_min_m": 2.0, "width_max_m": 2.2, "first_column_edge_distance_m": 0.0}
    j = cli.post("/api/design-strip", json=p).json()
    assert j["designed_as"] == "corrida" and j["top"] == []
    assert "se probó la combinada" in j["strip_fallback_note"]


# ------------------------------------------------------------------ M7 · armado declarado

def _declarada(s, barra='1/2"'):
    return {"declared_rebar_x": {"designation": barra, "spacing_m": s},
            "declared_rebar_y": {"designation": barra, "spacing_m": s}}


def test_m7_aislada_el_armado_declarado_se_verifica_y_no_se_sustituye(cli):
    t = cli.post("/api/design", json=pachitea_z1(search=_declarada(0.125))).json()["top"][0]
    traza = {e["id"]: e for e in t["trace"]}
    # n = ⌊1,65/0,125⌋ + 1 = 14 barras en X y ⌊1,75/0,125⌋ + 1 = 15 en Y, de 1,29 cm².
    assert "14 barras, As_prov=18.06" in traza["rebar_x"]["equation_substituted"]
    assert "15 barras, As_prov=19.35" in traza["rebar_y"]["equation_substituted"]
    assert traza["rebar_x"]["status"] == "PASS" and "DECLARADO" in traza["rebar_x"]["hypotheses"][0]
    # φMn a mano en X: d = 500 − 75 − 12,7 − 6,35 mm; a = As·fy/(0,85·f'c·b).
    fy, fc, b, d, As = 4200 * G / 100, 210 * G / 100, 1650.0, 500 - 75 - 12.7 - 6.35, 14 * 129.0
    a = As * fy / (0.85 * fc * b)
    phiMn = 0.9 * As * fy * (d - a / 2) / 1e6
    assert f"φMn = {phiMn:.2f} kN·m" in traza["rebar_x"]["hypotheses"][0]


def test_m7_aislada_un_armado_declarado_insuficiente_rechaza_la_alternativa(cli):
    """Pachitea Z-1 declara 1/2" @ 0,15. Con Grado 60, ρ = 0,0018: en Y, 12 barras dan 15,48 cm² < 0,0018·175·50 = 15,75."""
    j = cli.post("/api/design", json=pachitea_z1(search=_declarada(0.15), materials={"steel_grade": "GRADO_60"})).json()
    assert j["top"] == []
    assert [d["reason"] for d in j["discarded"]] == ["El armado declarado no cumple en dirección Y."]


def test_m7_aislada_las_dos_direcciones_o_ninguna(cli):
    r = cli.post("/api/design", json=pachitea_z1(search={"declared_rebar_x": {"designation": '1/2"', "spacing_m": 0.15}}))
    assert r.status_code == 422 and "X e Y" in r.text


def test_m7_combinada_el_armado_declarado_se_usa_y_se_verifica():
    from tests.test_api_combined_phase2 import _con_barra, _design, _request
    req = _con_barra(_request())
    req["search"] = {**req["search"], "declared_bottom_longitudinal": {"designation": '1"', "spacing_m": 0.10},
                     "declared_transverse": {"designation": '1"', "spacing_m": 0.10}}
    t = _design(req)["top"][0]
    assert t["bottom_face"]["bar_designation"] == '1"' and t["bottom_face"]["spacing_m"] == 0.10
    traza = {e["id"]: e for e in t["trace"]}
    for i in ("flexure_bottom", "transverse_strip_C1", "transverse_strip_C2", "transverse_outside_strips"):
        assert traza[i]["status"] == "PASS" and any("DECLARADO" in h for h in traza[i]["hypotheses"]), i
    # φMn de la franja de C2 a mano: 12 barras de 1" (5,10 cm²) en 1,167 m; d = 750 − 75 − 25,4/2 mm.
    n, b, d = int(1.167 / 0.10) + 1, 1167.0, 750 - 75 - 25.4 / 2
    As, fy, fc = n * 510.0, 420.0, 21.0
    a = As * fy / (0.85 * fc * b)
    assert any(f"φMn = {0.9 * As * fy * (d - a / 2) / 1e6:.2f}" in h for h in traza["transverse_strip_C2"]["hypotheses"])


def test_m7_combinada_y_corrida_un_declarado_insuficiente_se_rechaza_y_se_dice():
    from tests.test_api_combined_phase2 import _con_barra, _design, _request
    from tests.test_fase13_corrida import _peticion
    req = _con_barra(_request())
    req["search"] = {**req["search"], "declared_transverse": {"designation": '3/4"', "spacing_m": 0.20}}
    j = _design(req)
    assert j["top"] == [] and any(g["aspect"] == "armado_declarado" for g in j["discard_groups"])
    p = _peticion()
    p["search"] = {**p["search"], "declared_transverse": {"designation": '1/2"', "spacing_m": 0.15}}
    from fastapi.testclient import TestClient
    j = TestClient(app).post("/api/design-strip", json=p).json()
    # 1/2" @ 0,15 = 8,6 cm²/m < ρ·h = 0,0018·50 = 9,0 cm²/m: ninguna corrida.
    assert j["top"] == [] and any(g["aspect"] == "armado_declarado" for g in j["discard_groups"])


# ------------------------------------------------------------------ M3 · sección T invertida

def _combinada_t():
    from tests.test_api_combined_phase2 import _con_barra, _request
    req = _con_barra(_request())
    req["search"] = {**req["search"], "length_min_m": 7.2, "length_max_m": 7.2, "h_min_m": 0.75, "h_max_m": 1.30,
                     "tee": {"web_width_min_m": 1.0, "web_width_max_m": 1.8, "web_width_step_m": 0.1,
                             "flange_min_m": 0.4, "flange_max_m": 0.7, "flange_step_m": 0.05}}
    return req


def test_m3_combinada_en_t_volumen_peso_y_cortante_del_alma_reconstruidos_a_mano(cli):
    t = cli.post("/api/design-combined", json=_combinada_t()).json()["top"][0]
    L, B, h, bw, hf = t["length_m"], t["width_m"], t["h_m"], t["web_width_m"], t["flange_thickness_m"]
    assert t["concrete_volume_m3"] == pytest.approx(L * (B * hf + bw * (h - hf)), rel=1e-12)
    traza = {e["id"]: e for e in t["trace"]}
    # Peso: concreto de la T y relleno sobre el ala hasta Df = 1,50 m, a los lados del alma.
    W = 24.0 * L * (B * hf + bw * (h - hf)) + 18.0 * L * (B * (1.50 - hf) - bw * (min(1.50, h) - hf))
    assert traza["self_weight"]["result_value"] == pytest.approx(W, rel=1e-12)
    # §15.7 con el ala: d = hf − 75 mm − 16/2 mm.
    assert traza["min_depth"]["result_value"] == pytest.approx(hf - 0.075 - 0.008, abs=1e-9)
    # Cortante del alma: Vc = 0,17·√f'c·bw·d con d del peralte total; hay estribos.
    d = h - 0.075 - 0.008
    Vc = 0.17 * 21.0 ** 0.5 * bw * 1000 * d * 1000 / 1000
    assert f"Vc = 0,17·sqrt(21.0)·{bw * 1000:.0f}·{d * 1000:.0f} = {Vc:.1f} kN" in traza["shear_longitudinal"]["equation_substituted"]
    assert traza["shear_longitudinal"]["status"] == "PASS" and "transverse_strip_ALMA" in traza
    # Punzonamiento con el d total solo si bw ≥ c + d (M3-2).
    assert bw >= 0.50 + d - 1e-9 and "d/2=" + f"{d / 2:.3f}" in traza["punching_C2"]["equation_substituted"]


def test_m3_flexion_con_el_ala_comprimida_reconstruida_a_mano():
    from engine.codes.peru.e060_concrete import E060ConcreteCode
    from engine.foundation.tee_section import design_flexure_tee, tee_phi_Mn_kNm
    code = E060ConcreteCode()
    # Ala B = 1,0 m, hf = 0,10 m, alma 0,30 m, d = 0,60 m, f'c = 21, fy = 420; Mu grande para que a > hf.
    Mu = 900.0
    r = design_flexure_tee(Mu, 1.0, 0.30, 0.10, 0.70, 0.60, 21.0, 420.0, "corrugada", code)
    Cf = 0.85 * 21.0 * (1000 - 300) * 100          # N
    Mnf = Cf * (600 - 50) / 1e6                      # kN·m
    # Alma: Mn_w = Mu/φ − Mnf, rectángulo de 300 mm; resolver As_w por la cuadrática de §10.2.
    Mn_w = (Mu / 0.9 - Mnf) * 1e6
    b, d, fc, fy = 300.0, 600.0, 21.0, 420.0
    T = (1.7 * fc * b * d - ((1.7 * fc * b * d) ** 2 - 4 * 1.7 * fc * b * Mn_w) ** 0.5) / 2
    As = Cf / fy + T / fy
    assert r.As_required_m2 * 1e6 == pytest.approx(As, rel=1e-9)
    # Y la inversa devuelve Mu con ese As.
    assert tee_phi_Mn_kNm(r.As_required_m2, 1.0, 0.30, 0.10, 0.60, 21.0, 420.0, code) == pytest.approx(Mu, rel=1e-9)


def test_m3_sin_t_la_respuesta_no_cambia_y_no_trae_campos_de_t(cli):
    from tests.test_api_combined_phase2 import _request
    t = cli.post("/api/design-combined", json=_request()).json()["top"][0]
    assert "web_width_m" not in t and not any(e["id"] == "tee_section" for e in t["trace"])


# ------------------------------------------------------------------ M4 · Winkler opcional

def test_m4_viga_larga_con_carga_central_reproduce_hetenyi():
    """Viga larga (λL ≫ π): w_max = P·λ/(2·k·B), con λ = (k·B/(4·EI))^¼ (Hetényi, resortes bilaterales). Un peso
    repartido q mantiene toda la viga en contacto (Hetényi solo baja a −4,3 % del pico) y su parte se superpone:
    asentamiento uniforme q/(k·B) sin flexión. Solución cerrada, sin el código probado."""
    from engine.analysis.beam_diagram import PointLoad
    from engine.analysis.winkler_beam import solve_winkler
    P, B, k, EI, L, q = 1000.0, 1.0, 40000.0, 2.0e5, 30.0, 100.0
    lam = (k * B / (4 * EI)) ** 0.25
    assert lam * L > 10
    sol = solve_winkler(L, B, EI, k, [PointLoad(label="P", position_m=L / 2, P_kN=P, width_m=0.0)], q)
    assert all(sol.in_contact)
    assert max(sol.pressure_kPa) == pytest.approx(q / B + P * lam / (2 * B), rel=1e-2)
    assert sum(sol.reactions_kN) == pytest.approx(P + q * L, rel=1e-9)


def test_m4_con_rigidez_muy_grande_el_diagrama_es_el_del_cuerpo_rigido():
    from engine.analysis.beam_diagram import PointLoad, build_beam_diagram
    from engine.analysis.winkler_beam import build_beam_diagram_winkler
    cargas = [PointLoad(label="C1", position_m=0.5, P_kN=1500, M_kNm=120, width_m=0.5),
              PointLoad(label="C2", position_m=5.5, P_kN=3100, M_kNm=-35, width_m=0.5)]
    rig = build_beam_diagram(7.2, 4.0, cargas)
    w, _ = build_beam_diagram_winkler(7.2, 4.0, cargas, 1e10, 30000.0)
    assert w.M_max_positive_kNm == pytest.approx(rig.M_max_positive_kNm, rel=2e-3)
    assert w.M_max_negative_kNm == pytest.approx(rig.M_max_negative_kNm, rel=2e-3)


def test_m4_combinada_y_corrida_con_winkler_por_la_api(cli):
    from tests.test_api_combined_phase2 import _con_barra, _request
    from tests.test_fase13_corrida import _peticion
    req = _con_barra(_request())
    req["search"] = {**req["search"], "winkler": {"k_s_kNm3": 30000.0}}
    t = cli.post("/api/design-combined", json=req).json()["top"][0]
    traza = {e["id"]: e for e in t["trace"]}
    assert "contact_pressure_winkler" in traza and "rige" in traza["contact_pressure_winkler"]["equation_substituted"]
    assert any("M4" in h for h in traza["beam_diagram"]["hypotheses"])
    # Corrida sin declarar cuerpo rígido: con Winkler, §15.2.6 queda evaluado (M4-3).
    p = _peticion("NO_EVALUADA")
    p["search"] = {**p["search"], "winkler": {"k_s_kNm3": 30000.0}}
    t = cli.post("/api/design-strip", json=p).json()["top"][0]
    rig = next(e for e in t["trace"] if e["id"] == "strip_rigid_body")
    assert rig["status"] == "INFO" and "Winkler" in rig["description"]
    sin = cli.post("/api/design-strip", json=_peticion("NO_EVALUADA")).json()["top"][0]
    assert sin["status_label"] == "NO VERIFICADA"


def test_m2_la_busqueda_automatica_admite_combinadas_mas_largas_que_su_tope(cli):
    """Defecto hallado al reevaluar Tablazo (2026-11-23): con elementos que ocupan más de 15 m, la búsqueda automática
    de la combinada daba un rango de longitud invertido (21,2 > 15,0) y la petición fallaba."""
    from tests.test_api_combined_phase2 import _con_barra, _request
    req = _con_barra(_request())
    req["columns"][1] = {**req["columns"][1], "distance_from_first_m": 18.0}
    req["search"] = {"auto_ranges": True, "first_column_edge_distance_m": None}
    r = cli.post("/api/design-combined", json=req)
    assert r.status_code == 200, r.text[:300]
    assert all(a["length_m"] >= 18.5 for a in r.json()["top"])
