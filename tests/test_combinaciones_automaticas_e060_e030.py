"""Combinaciones generadas por el programa: conjunto estándar E.060 + E.030 (2026-10-23).

Decisión del proyectista (`docs/combinaciones_automaticas_e060_e030.md`): se declaran por
columna CM, CV y un sismo por dirección (P, Mx, My, a nivel de resistencia) y el programa
forma TODAS las combinaciones:

    Servicio      S1 = CM + CV · S2 ±S = CM + CV ± S · S3 ±S = CM ± S
    Factorizadas  U1 = 1,4 CM + 1,7 CV · U2 ±S = 1,25 (CM + CV) ± S · U3 ±S = 0,9 CM ± S

El sismo va ×0,8 en las presiones de suelo (E.030 arts. 29 y 62.2) y sin reducir en la
estabilidad. Lo que se protege: el conjunto exacto, que los factores salen de las plantillas
verificadas de §9.2, que generar equivale EXACTAMENTE a declarar esas definiciones a mano, y
los rechazos.
"""

from __future__ import annotations

import copy
import json

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.domain.load_templates import (
    CaseIdentity,
    TemplateBindingError,
    standard_combination_set,
    templates,
)

cliente = TestClient(app)
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined", "conectada": "/api/design-connected"}


def _casos(*tipos):
    tabla = {"CM": ("CM", None), "CV": ("CV", None), "SX": ("CS", "RESISTENCIA"), "SY": ("CS", "RESISTENCIA")}
    return [CaseIdentity(name=t, kind=tabla[t][0], level=tabla[t][1]) for t in tipos]


# =========================================================================
# El conjunto, escrito a mano
# =========================================================================

ESPERADO = [
    ("SERVICIO", "S1", {"CM": 1.0, "CV": 1.0}),
    ("SERVICIO", "S2 +SX", {"CM": 1.0, "CV": 1.0, "SX": 1.0}),
    ("SERVICIO", "S2 −SX", {"CM": 1.0, "CV": 1.0, "SX": -1.0}),
    ("SERVICIO", "S3 +SX", {"CM": 1.0, "SX": 1.0}),
    ("SERVICIO", "S3 −SX", {"CM": 1.0, "SX": -1.0}),
    ("SERVICIO", "S2 +SY", {"CM": 1.0, "CV": 1.0, "SY": 1.0}),
    ("SERVICIO", "S2 −SY", {"CM": 1.0, "CV": 1.0, "SY": -1.0}),
    ("SERVICIO", "S3 +SY", {"CM": 1.0, "SY": 1.0}),
    ("SERVICIO", "S3 −SY", {"CM": 1.0, "SY": -1.0}),
    ("FACTORIZADA", "U1", {"CM": 1.4, "CV": 1.7}),
    ("FACTORIZADA", "U2 +SX", {"CM": 1.25, "CV": 1.25, "SX": 1.0}),
    ("FACTORIZADA", "U2 −SX", {"CM": 1.25, "CV": 1.25, "SX": -1.0}),
    ("FACTORIZADA", "U3 +SX", {"CM": 0.9, "SX": 1.0}),
    ("FACTORIZADA", "U3 −SX", {"CM": 0.9, "SX": -1.0}),
    ("FACTORIZADA", "U2 +SY", {"CM": 1.25, "CV": 1.25, "SY": 1.0}),
    ("FACTORIZADA", "U2 −SY", {"CM": 1.25, "CV": 1.25, "SY": -1.0}),
    ("FACTORIZADA", "U3 +SY", {"CM": 0.9, "SY": 1.0}),
    ("FACTORIZADA", "U3 −SY", {"CM": 0.9, "SY": -1.0}),
]


def test_el_conjunto_completo_es_el_aprobado():
    obtenido = [(d.type.value, d.name, d.factors) for d in standard_combination_set(_casos("CM", "CV", "SX", "SY"))]
    assert obtenido == ESPERADO


def test_los_factores_salen_de_las_plantillas_verificadas_de_9_2():
    """Una sola fuente: 9-1, 9-4 y 9-5 del catálogo (E.060 §9.2, páginas 54–55)."""
    por_id = {t.id: {k.value: v for k, v in t.factors_by_kind.items()} for t in templates()}
    d = {x.name: x.factors for x in standard_combination_set(_casos("CM", "CV", "SX"))}
    assert d["U1"] == por_id["e060-9-1"]
    assert d["U2 +SX"] == {"CM": por_id["e060-9-4"]["CM"], "CV": por_id["e060-9-4"]["CV"], "SX": por_id["e060-9-4"]["CS"]}
    assert d["U3 −SX"] == {"CM": por_id["e060-9-5"]["CM"], "SX": -por_id["e060-9-5"]["CS"]}


def test_sin_carga_viva_no_se_repite_cm_mas_sismo():
    nombres = [d.name for d in standard_combination_set(_casos("CM", "SX"))]
    assert nombres == ["S1", "S2 +SX", "S2 −SX", "U1", "U2 +SX", "U2 −SX", "U3 +SX", "U3 −SX"]


def test_sin_sismo_solo_gravedad():
    assert [d.name for d in standard_combination_set(_casos("CM", "CV"))] == ["S1", "U1"]


@pytest.mark.parametrize("casos, mensaje", [
    ([CaseIdentity(name="CV", kind="CV")], "al menos un caso de carga muerta"),
    ([CaseIdentity(name="CM", kind="CM"), CaseIdentity(name="W", kind="CVi", level="RESISTENCIA")], "solo admite CM, CV y sismo"),
    ([CaseIdentity(name="CM", kind="CM"), CaseIdentity(name="SX", kind="CS", level="SERVICIO")], "nivel de RESISTENCIA"),
])
def test_rechazos(casos, mensaje):
    with pytest.raises(TemplateBindingError, match=mensaje):
        standard_combination_set(casos)


# =========================================================================
# API: generar == declarar a mano, en las tres tipologías
# =========================================================================


def _ejemplo(tipo: str) -> dict:
    with open(f"docs/contratos/ejemplos/{tipo}.zapata.json", encoding="utf-8") as f:
        return copy.deepcopy(json.load(f)["peticion"])


def _a_casos(col: dict) -> None:
    """Sustituye las combinaciones directas por casos CM, CV, SX y SY de la misma magnitud."""
    s1 = next(c for c in col["combinations"] if c["type"] == "SERVICIO")
    P, Mx, My = s1["P_kN"], s1.get("Mx_kNm", 0.0), s1.get("My_kNm", 0.0)
    col["combinations"] = []
    col["load_cases"] = [
        {"name": "CM", "kind": "CM", "P_kN": 0.75 * P, "Mx_kNm": 0.75 * Mx, "My_kNm": 0.75 * My},
        {"name": "CV", "kind": "CV", "P_kN": 0.25 * P, "Mx_kNm": 0.25 * Mx, "My_kNm": 0.25 * My},
        {"name": "SX", "kind": "CS", "level": "RESISTENCIA", "P_kN": 0.04 * P, "Mx_kNm": 0.02 * P, "My_kNm": 0.0},
        {"name": "SY", "kind": "CS", "level": "RESISTENCIA", "P_kN": 0.03 * P, "Mx_kNm": 0.0, "My_kNm": 0.02 * P},
    ]


def _automatica(tipo: str) -> dict:
    p = _ejemplo(tipo)
    cols = [p] if tipo == "aislada" else (p["columns"] if tipo == "combinada" else [p["exterior"], p["interior"]])
    for col in cols:
        _a_casos(col)
    p["combination_set"] = "E060_E030"
    p["combination_definitions"] = None
    if tipo != "aislada":
        # Rangos estimados por el programa: con los fijos del ejemplo estas cargas no dejan
        # ninguna alternativa aceptada, y una equivalencia entre dos vacíos no prueba nada.
        p["search"]["auto_ranges"] = True
        for k in list(p["search"]):
            if k.endswith(("_min_m", "_max_m")) and not k.startswith("h_"):
                p["search"][k] = None
    else:
        for k in ("B_min_m", "B_max_m", "L_min_m", "L_max_m", "h_min_m", "h_max_m"):
            p["search"][k] = None
    return p


def _sin_tiempo(d: dict) -> dict:
    d.pop("elapsed_seconds", None)
    if isinstance(d.get("summary"), dict):
        d["summary"].pop("elapsed_seconds", None)
    return d


@pytest.mark.parametrize("tipo", list(RUTAS))
def test_generar_equivale_a_declarar_las_mismas_definiciones(tipo):
    auto = _automatica(tipo)
    a_mano = copy.deepcopy(auto)
    a_mano.pop("combination_set")
    a_mano["combination_definitions"] = [
        {"name": n, "type": t, "factors": f} for t, n, f in ESPERADO
    ]
    a_mano["soil"]["allow_seismic_reduction_80pct"] = True
    ra, rm = cliente.post(RUTAS[tipo], json=auto), cliente.post(RUTAS[tipo], json=a_mano)
    assert ra.status_code == rm.status_code == 200, (ra.text[:300], rm.text[:300])
    # Las descripciones de las definiciones son prosa: la manual no las trae. Todo lo demás,
    # números, estados y traza, tiene que coincidir.
    da, dm = _sin_tiempo(ra.json()), _sin_tiempo(rm.json())
    aceptadas = da["top"] if tipo != "conectada" else da["accepted"]
    assert aceptadas, "la equivalencia tiene que comparar alternativas, no dos resultados vacíos"
    texto = lambda d: json.dumps(d, sort_keys=True, ensure_ascii=False)
    import re
    limpiar = lambda s: re.sub(r'"description": "[^"]*"', '"description": ""', s)
    assert limpiar(texto(da)) == limpiar(texto(dm))


def test_las_combinaciones_derivadas_a_mano():
    """Aislada: CM = 300, CV = 120, SX = (P 40, Mx 90). U2 +SX: P = 1,25·420 + 40 = 565;
    U3 −SX: P = 0,9·300 − 40 = 230, Mx = 0,9·20 − 90 = −72. S2 +SX en el suelo:
    P = 420 + 0,8·40 = 452, Mx = 28 + 0,8·90 = 100."""
    from api import mapping, schemas

    p = _ejemplo("aislada")
    p["combinations"] = []
    p["load_cases"] = [
        {"name": "CM", "kind": "CM", "P_kN": 300, "Mx_kNm": 20},
        {"name": "CV", "kind": "CV", "P_kN": 120, "Mx_kNm": 8},
        {"name": "SX", "kind": "CS", "level": "RESISTENCIA", "P_kN": 40, "Mx_kNm": 90},
    ]
    p["combination_set"] = "E060_E030"
    req = schemas.DesignRequest.model_validate(p)
    assert req.soil.allow_seismic_reduction_80pct is True
    cargas = mapping.build_loads(req.combinations, req.units, req.load_cases, req.combination_definitions)
    u = {c.name: c for c in cargas.factored}
    assert u["U2 +SX"].P_kN == pytest.approx(565.0)
    assert (u["U3 −SX"].P_kN, u["U3 −SX"].Mx_kNm) == (pytest.approx(230.0), pytest.approx(-72.0))
    from engine.foundation.depth_solver import soil_actions

    s2 = next(c for c in cargas.service if c.name == "S2 +SX")
    P, Mx, _ = soil_actions(s2, mapping.build_soil(req.soil, req.units), [])
    assert (P, Mx) == (pytest.approx(452.0), pytest.approx(100.0))


def test_la_peticion_reenviada_no_cambia_y_mezclar_modos_se_rechaza():
    from api import schemas

    p = _automatica("aislada")
    req = schemas.DesignRequest.model_validate(p)
    otra = schemas.DesignRequest.model_validate(req.model_dump())
    assert otra.combination_definitions == req.combination_definitions
    mezcla = copy.deepcopy(p)
    mezcla["combination_definitions"] = [{"name": "S1", "type": "SERVICIO", "factors": {"CM": 1.0}}]
    r = cliente.post(RUTAS["aislada"], json=mezcla)
    assert r.status_code == 422 and "no declare" in r.text


def test_columnas_con_casos_distintos_se_rechazan():
    p = _automatica("combinada")
    p["columns"][1]["load_cases"] = p["columns"][1]["load_cases"][:3]  # sin SY
    r = cliente.post(RUTAS["combinada"], json=p)
    assert r.status_code == 422 and "mismos casos de carga" in r.text


def test_la_cortante_del_sismo_activa_la_estabilidad():
    """Sin H el deslizamiento no aplica (Hx = Hy = 0). Con Hx = 25 kN en SX se verifica con
    FS = μ·N/H (E.020 art. 22), N la carga estabilizante que registra la traza."""
    import re

    p = _automatica("aislada")
    p["soil"]["mu_friction_soil_concrete"] = 0.45
    for k in ("B_min_m", "B_max_m", "L_min_m", "L_max_m", "h_min_m", "h_max_m"):
        p["search"][k] = None

    def deslizamiento(H):
        next(c for c in p["load_cases"] if c["name"] == "SX")["Hx_kN"] = H
        d = cliente.post(RUTAS["aislada"], json=p).json()
        return next(t for t in d["top"][0]["trace"] if t["id"] == "sliding")

    sin = deslizamiento(0.0)
    assert sin["result_value"] == 0.0 and "Hx = Hy = 0" in sin["equation_substituted"]
    con = deslizamiento(25.0)
    N = float(re.search(r"N = [^=]*= ([0-9.]+) kN", con["equation_substituted"]).group(1))
    assert con["result_value"] == pytest.approx(0.45 * N / 25.0, rel=1e-3)
    assert con["governing_combo"] in ("S2 +SX", "S2 −SX", "S3 +SX", "S3 −SX")


@pytest.mark.parametrize("tipo", list(RUTAS))
def test_cambiar_de_unidades_no_devuelve_lo_derivado(tipo):
    """La reescritura de unidades devuelve lo que el proyectista declaró: ni las 18
    definiciones que genera el programa ni la reducción sísmica que activa el modo."""
    p = _automatica(tipo)
    p.pop("combination_definitions")
    r = cliente.post("/api/units/rewrite", json={"typology": tipo, "units": p["units"], "request": p})
    assert r.status_code == 200, r.text[:300]
    vuelta = r.json()["request"]
    assert vuelta["combination_set"] == "E060_E030"
    assert "combination_definitions" not in vuelta
    assert vuelta["soil"]["allow_seismic_reduction_80pct"] == p["soil"]["allow_seismic_reduction_80pct"]
    # Con sus propias unidades, los valores de carga vuelven idénticos.
    elementos = lambda d: [d] if tipo == "aislada" else (d["columns"] if tipo == "combinada" else [d["exterior"], d["interior"]])
    valores = lambda d: [[(c["name"], c["P_kN"], c["Mx_kNm"], c["My_kNm"]) for c in e["load_cases"]] for e in elementos(d)]
    assert valores(vuelta) == valores(p)
    # Y en otras unidades las cargas se convierten y siguen calculando lo mismo.
    unidades = dict(p["units"], force="tonf", moment="tonf·m")
    convertida = cliente.post("/api/units/rewrite", json={"typology": tipo, "units": unidades, "request": p}).json()["request"]
    cols = [convertida] if tipo == "aislada" else (convertida["columns"] if tipo == "combinada" else [convertida["exterior"], convertida["interior"]])
    cm = next(c for c in cols[0]["load_cases"] if c["name"] == "CM")
    orig = [p] if tipo == "aislada" else (p["columns"] if tipo == "combinada" else [p["exterior"], p["interior"]])
    assert cm["P_kN"] == pytest.approx(next(c for c in orig[0]["load_cases"] if c["name"] == "CM")["P_kN"] / 9.80665, rel=1e-5)
