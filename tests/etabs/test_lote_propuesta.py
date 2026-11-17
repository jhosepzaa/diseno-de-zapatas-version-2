"""Lindero propuesto desde el modelo de ETABS (2026-11-15): contorno de los ejes de columnas y muros exteriores."""
from __future__ import annotations

import pytest

from etabs.elementos import BordeMuro, ColumnaEtabs, GeometriaEtabs, _envolvente_escalonada, proponer_elementos, proponer_lote
from planta import geometria

IDENTIDAD = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)


def _col(n, x, y, T3=0.40, T2=0.25):
    return ColumnaEtabs(f"b{n}", f"C{n}", str(n), x, y, "COL", "Rectangular", T3, T2, IDENTIDAD)


def _geo(puntos, bordes=()):
    return GeometriaEtabs(columnas=[_col(i, x, y) for i, (x, y) in enumerate(puntos, 1)], bordes=list(bordes))


def test_rectangulo_con_columnas_interiores():
    r = proponer_lote(_geo([(0, 0), (6.9, 0), (6.9, 18.25), (0, 18.25), (3.45, 5.0), (3.45, 10.0)]))
    assert r["forma"] == "rectangular"
    assert r["vertices_m"] == [[0, 0], [6.9, 0], [6.9, 18.25], [0, 18.25]]
    assert r["area_m2"] == pytest.approx(6.9 * 18.25)
    assert geometria.area_firmada([tuple(v) for v in r["vertices_m"]]) > 0          # antihorario


def test_planta_en_L_devuelve_la_L():
    ele = [(0, 0), (10, 0), (10, 5), (4, 5), (4, 10), (0, 10), (2, 2), (7, 3)]
    assert _envolvente_escalonada(ele) == [(0, 0), (10, 0), (10, 5), (4, 5), (4, 10), (0, 10)]
    r = proponer_lote(_geo(ele))
    assert r["forma"] == "escalonada" and len(r["vertices_m"]) == 6
    assert r["area_m2"] == pytest.approx(70.0)


def test_falta_una_columna_de_esquina_y_se_propone_el_rectangulo():
    # Sin la columna de la esquina noroeste el contorno escalonado pierde un rincón pequeño: sigue siendo un lote
    # rectangular (más del 90 % de su caja).
    r = proponer_lote(_geo([(0, 0), (6.9, 0), (6.9, 18.25), (0, 14.1), (3, 18.25)]))
    assert r["forma"] == "rectangular" and 0.90 <= r["fraccion_de_la_caja"] < 1.0


def test_los_muros_cuentan_y_los_alineados_no_encierran_nada():
    muro = BordeMuro("P1", "W1", 0.13, (0.0, 0.0), (0.0, 12.0))
    r = proponer_lote(_geo([(5, 0), (5, 6)], [muro]))
    assert r["vertices_m"] == [[0, 0], [5, 0], [5, 12], [0, 12]]
    with pytest.raises(ValueError, match="alineados"):
        proponer_lote(_geo([(0, 0), (0, 5), (0, 9)]))
    with pytest.raises(ValueError, match="bastantes"):
        proponer_lote(_geo([(0, 0), (1, 1)]))


def test_con_el_lote_del_modelo_las_cuatro_fachadas_quedan_al_ras():
    """Lo que pidió el proyectista: lo mismo que ya pasaba en el lindero izquierdo, en todos."""
    geo = _geo([(0, 0), (6.9, 0), (6.9, 18.25), (0, 18.25), (0, 9.0), (6.9, 9.0), (3.45, 0), (3.45, 18.25), (3.45, 9.0)])
    lote = [tuple(v) for v in proponer_lote(geo)["vertices_m"]]
    p = proponer_elementos(geo, "22", lote)
    xs, ys = [v[0] for v in lote], [v[1] for v in lote]
    from etabs.elementos import _huella

    for f in p["elementos"]:
        for x, y in _huella(f["elemento"]):
            assert min(xs) - 1e-9 <= x <= max(xs) + 1e-9 and min(ys) - 1e-9 <= y <= max(ys) + 1e-9, f["elemento"]["id"]
    movidos = {f["elemento"]["id"] for f in p["elementos"] if "al_ras" in f["origen"]}
    assert len(movidos) == 8                      # las ocho del perímetro; la del centro no se toca
    esquina = next(f for f in p["elementos"] if f["elemento"]["id"] == "C3")          # (6.9, 18.25): X_MAX e Y_MAX
    ras = esquina["origen"]["al_ras"]
    # Hacia adentro en las dos direcciones, media sección en cada una (la sección mide 0,40 × 0,25).
    assert ras["dx_m"] < 0 and ras["dy_m"] < 0
    assert sorted((abs(ras["dx_m"]), abs(ras["dy_m"]))) == [pytest.approx(0.125), pytest.approx(0.20)]


def test_ruta_de_la_api_en_la_unidad_del_proyecto():
    from fastapi.testclient import TestClient

    from api.server import app
    from etabs.lectura import LecturaEtabs, a_json

    geo = _geo([(0, 0), (6.9, 0), (6.9, 18.25), (0, 18.25)])
    lectura = LecturaEtabs(version_etabs="22.0.0", archivo="m.EDB", via="api22", geometria=geo)
    r = TestClient(app).post("/api/planta/etabs/lote/propuesta", json={"lectura": a_json(lectura), "unidad_longitud": "cm"})
    assert r.status_code == 200, r.text
    assert r.json()["lote"][2] == {"x_m": pytest.approx(690.0), "y_m": pytest.approx(1825.0)}
