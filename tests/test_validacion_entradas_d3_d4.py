"""Fase 2 de la ronda del 2026-10-22: validación de entrada D-3 y D-4.

`docs/decisiones_ronda_2026_10_22.md`, aprobadas por el proyectista:

- D-3: dos columnas de la combinada cuyas HUELLAS se superponen con área positiva hacen
  inválida la entrada (422). Tocarse se admite; el orden de las columnas no se valida
  porque no afecta el cálculo. Antes una geometría encimada salía CONFORME y una
  coincidente devolvía un resultado vacío sin motivo.
- D-4: si NINGUNA combinación declara carga vertical, 422 antes de buscar, en combinada y
  conectada, como ya hacía la aislada. No se toca el tratamiento de una combinación con
  P ≤ 0 entre otras con carga.

Ninguna de las dos cambia un resultado válido: los casos congelados siguen intactos
(`tests/freeze`), y aquí se comprueba que las entradas válidas dan lo mismo que antes.
"""

from __future__ import annotations

import copy
import json

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.domain.combined_layout import (
    CombinedFootingLayout,
    footprints_overlap,
)
from engine.domain.loads import (
    LoadCaseSet,
    LoadCombination,
    LoadCombinationType,
    require_vertical_load,
)
from engine.optimization.combined_generator import ColumnSpec, check_column_footprints
from engine.domain.column import Column

cliente = TestClient(app)
RUTAS = {"aislada": "/api/design", "combinada": "/api/design-combined", "conectada": "/api/design-connected"}
MENSAJE_D4 = "La carga vertical total debe ser positiva (compresión)"


def _ejemplo(tipo: str) -> dict:
    with open(f"docs/contratos/ejemplos/{tipo}.zapata.json", encoding="utf-8") as f:
        return copy.deepcopy(json.load(f)["peticion"])


def _fixture(tipo: str) -> dict:
    with open(f"ui/src/test/fixtures/{tipo}.json", encoding="utf-8") as f:
        return copy.deepcopy(json.load(f)["peticion"])


def _detalle(respuesta) -> str:
    d = respuesta.json()["detail"]
    return d["detail"] if isinstance(d, dict) else str(d)


# =========================================================================
# D-3 · predicado geométrico, reconstruido a mano
# =========================================================================
#
# Huella = (centro_x, centro_y, semilado_x, semilado_y). Dos columnas de 0,50 m tienen
# semilado 0,25: sus caras se tocan con los ejes a 0,50 m.

C50 = 0.25


@pytest.mark.parametrize(
    "a, b, esperado, por_que",
    [
        ((0.0, 0.0, C50, C50), (0.30, 0.0, C50, C50), True, "ejes a 0,30 < 0,50: se solapan 0,20 m"),
        ((0.0, 0.0, C50, C50), (0.0, 0.0, C50, C50), True, "coincidentes"),
        ((0.0, 0.0, C50, C50), (0.50, 0.0, C50, C50), False, "ejes a 0,50: caras en contacto, se admite"),
        ((0.0, 0.0, C50, C50), (0.51, 0.0, C50, C50), False, "separadas"),
        ((0.0, 0.0, C50, C50), (0.0, 0.60, C50, C50), False, "mismo eje longitudinal, separadas en transversal"),
        ((0.0, 0.0, C50, C50), (0.30, 0.40, C50, C50), True, "se solapan en las dos direcciones"),
        ((0.0, 0.0, C50, C50), (0.30, 0.50, C50, C50), False, "solape longitudinal pero contacto transversal"),
        ((0.0, 0.0, 0.15, 0.40), (0.31, 0.0, 0.15, 0.40), False, "rectangulares 0,30 × 0,80: ejes a 0,31 > 0,30"),
        ((0.0, 0.0, 0.15, 0.40), (0.29, 0.0, 0.15, 0.40), True, "rectangulares: ejes a 0,29 < 0,30"),
    ],
)
def test_superposicion_de_huellas(a, b, esperado, por_que):
    assert footprints_overlap(a, b) is esperado, por_que
    assert footprints_overlap(b, a) is esperado, "el predicado es simétrico"


def _combos(P: float):
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=1.4 * P)],
    )


def _spec(label, s, t=0.0, bx=0.5, by=0.5, P=500.0):
    return ColumnSpec(label=label, column=Column(shape="rectangular", bx_m=bx, by_m=by),
                      distance_from_first_m=s, transverse_offset_m=t, loads=_combos(P))


def test_las_posiciones_de_entrada_usan_el_lado_de_la_direccion_longitudinal():
    """Columnas 0,30 (X) × 0,80 (Y) con los ejes a 0,50 m: en X no se tocan; en Y sí se
    solapan, porque a lo largo de Y miden 0,80."""
    specs = [_spec("C1", 0.0, bx=0.30, by=0.80), _spec("C2", 0.50, bx=0.30, by=0.80)]
    check_column_footprints(specs, "X")
    with pytest.raises(ValueError, match="«C1» y «C2» se superponen"):
        check_column_footprints(specs, "Y")


def test_el_desplazamiento_transversal_separa_columnas_en_el_mismo_eje():
    check_column_footprints([_spec("C1", 0.0, t=-0.40), _spec("C2", 0.0, t=0.40)], "X")
    with pytest.raises(ValueError, match="se superponen"):
        check_column_footprints([_spec("C1", 0.0, t=-0.20), _spec("C2", 0.0, t=0.20)], "X")


def test_el_layout_tambien_rechaza_la_superposicion():
    """El mismo predicado protege a quien construye el layout sin pasar por la búsqueda."""
    from engine.domain.column_placement import ColumnPlacement
    from engine.domain.combined_layout import ColumnOnFooting

    def col(label, x):
        return ColumnOnFooting(label=label, loads=_combos(500.0), placement=ColumnPlacement(
            column=Column(shape="cuadrada", bx_m=0.5, by_m=0.5), offset_x_m=x))

    CombinedFootingLayout(B_m=4.0, L_m=2.0, columns=[col("C1", -0.25), col("C2", 0.25)])  # se tocan
    with pytest.raises(ValueError, match="se superponen"):
        CombinedFootingLayout(B_m=4.0, L_m=2.0, columns=[col("C1", -0.10), col("C2", 0.20)])
    # La coincidencia exacta conserva su mensaje de siempre.
    with pytest.raises(ValueError, match="misma posición"):
        CombinedFootingLayout(B_m=4.0, L_m=2.0, columns=[col("C1", 0.0), col("C2", 0.0)])


# =========================================================================
# D-3 · API
# =========================================================================


def _combinada_tres(distancias):
    p = _ejemplo("combinada")
    p["search"]["auto_ranges"] = True
    for k in ("length_min_m", "length_max_m", "width_min_m", "width_max_m"):
        p["search"][k] = None
    c3 = copy.deepcopy(p["columns"][1])
    c3["label"] = "C3"
    p["columns"].append(c3)
    for col, d in zip(p["columns"], distancias):
        col["distance_from_first_m"] = d
    return cliente.post(RUTAS["combinada"], json=p)


@pytest.mark.parametrize("distancias", [[0, 5, 5.3], [0, 5, 5], [0, 5, 4.6]])
def test_api_columnas_encimadas_o_coincidentes_dan_422(distancias):
    r = _combinada_tres(distancias)
    assert r.status_code == 422, r.text[:300]
    assert "«C2» y «C3» se superponen" in _detalle(r)


def test_api_columnas_que_se_tocan_se_admiten():
    """Ejes a 0,50 m con columnas de 0,50 m: caras en contacto, no es una superposición."""
    r = _combinada_tres([0, 5, 5.5])
    assert r.status_code == 200, r.text[:300]


def test_api_el_orden_de_las_columnas_no_se_valida_porque_no_cambia_el_calculo():
    a = _combinada_tres([0, 5, 2])
    b = _combinada_tres([0, 2, 5])
    assert a.status_code == b.status_code == 200
    geo = lambda r: sorted((x["length_m"], x["width_m"], x["h_m"], x["status"]) for x in r.json()["comparison"])
    assert geo(a) and geo(a) == geo(b)


# =========================================================================
# D-4 · motor
# =========================================================================


def test_sin_ninguna_carga_vertical_se_rechaza():
    with pytest.raises(ValueError, match=r"positiva \(compresión\)"):
        require_vertical_load([_combos(0.0), _combos(0.0)], "las columnas")
    with pytest.raises(ValueError):
        require_vertical_load([LoadCaseSet(), LoadCaseSet()], "las columnas")


def test_basta_una_carga_vertical_declarada():
    require_vertical_load([_combos(0.0), _combos(300.0)], "las columnas")


def test_una_combinacion_con_levantamiento_entre_otras_no_es_asunto_de_d4():
    """Alcance aprobado: solo la AUSENCIA total de carga. Una combinación con P ≤ 0 entre
    otras con carga la resuelve la lógica de cada candidato."""
    con_levantamiento = LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=400.0),
                 LoadCombination(name="S2", type=LoadCombinationType.SERVICIO, P_kN=-50.0,
                                 includes_seismic_loads=True)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=560.0)],
    )
    require_vertical_load([con_levantamiento], "la columna")


# =========================================================================
# D-4 · API, las tres tipologías por los tres caminos
# =========================================================================


def _anular(p: dict, tipo: str) -> dict:
    cols = [p] if tipo == "aislada" else (p["columns"] if tipo == "combinada" else [p["exterior"], p["interior"]])
    for col in cols:
        for k in (col.get("combinations") or []) + (col.get("load_cases") or []):
            for f in ("P_kN", "Mx_kNm", "My_kNm", "Hx_kN", "Hy_kN"):
                if f in k:
                    k[f] = 0
    return p


def _por_casos(p: dict, tipo: str) -> dict:
    casos = [{"name": "CM", "kind": "CM", "P_kN": 0}, {"name": "CV", "kind": "CV", "P_kN": 0}]
    p["combination_definitions"] = [
        {"name": "S1", "type": "SERVICIO", "factors": {"CM": 1.0, "CV": 1.0}},
        {"name": "U1", "type": "FACTORIZADA", "factors": {"CM": 1.4, "CV": 1.7}},
    ]
    if tipo == "aislada":
        p["combinations"], p["load_cases"] = [], casos
    else:
        for col in (p["columns"] if tipo == "combinada" else [p["exterior"], p["interior"]]):
            col["combinations"], col["load_cases"] = [], copy.deepcopy(casos)
    return p


CAMINOS = [
    (tipo, camino)
    for tipo in RUTAS
    for camino in ("directo", "por casos", "rangos automáticos")
    if not (tipo == "aislada" and camino == "rangos automáticos")
]


@pytest.mark.parametrize("tipo, camino", CAMINOS)
def test_api_carga_nula_da_422_explicado_en_todas_las_tipologias(tipo, camino):
    if camino == "directo":
        p = _anular(_ejemplo(tipo), tipo)
    elif camino == "por casos":
        p = _por_casos(_ejemplo(tipo), tipo)
    else:
        p = _anular(_fixture(tipo), tipo)
        assert p["search"].get("auto_ranges") is True
    r = cliente.post(RUTAS[tipo], json=p)
    assert r.status_code == 422, f"{tipo}/{camino}: {r.status_code} {r.text[:200]}"
    assert MENSAJE_D4 in _detalle(r)


@pytest.mark.parametrize("tipo", ["combinada", "conectada"])
def test_api_las_peticiones_validas_siguen_igual(tipo):
    """Las entradas válidas no cambian: mismas aceptadas que la referencia de la API."""
    with open(f"docs/contratos/ejemplos/{tipo}.respuesta.json", encoding="utf-8") as f:
        referencia = json.load(f)
    r = cliente.post(RUTAS[tipo], json=_ejemplo(tipo))
    assert r.status_code == 200
    clave = "comparison"
    assert [a["id"] for a in r.json()[clave]] == [a["id"] for a in referencia[clave]]
