"""OV-1 y OV-2, aprobadas el 2026-10-29 (`docs/contraste_oviedo_combinada_ej02.md`).

OV-1: el ancho de la franja transversal de la combinada se mide con el lado de la columna
PARALELO al eje longitudinal (c + d), no con el transversal.

OV-2: la sobrecarga sobre el terreno (s/c) entra en la presión de contacto de servicio de las
tres tipologías, y en nada más.
"""

import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import engine.optimization.combined_generator as cg
from api.server import app

OVIEDO = json.loads(Path("proyectos/Oviedo-Ej02-combinada.zapata.json").read_text(encoding="utf-8"))["peticion"]
# El proyecto guardado trae la s/c del enunciado; las pruebas parten de una sin sobrecarga.
OVIEDO["soil"]["surcharge_kPa"] = 0.0
AISLADA = json.loads(Path("docs/contratos/ejemplos/aislada.zapata.json").read_text(encoding="utf-8"))["peticion"]
KGF_CM2_A_KPA = 98.0665  # 1 kgf/cm² en kPa, para la reconstrucción a mano


@pytest.fixture(scope="module")
def cliente():
    return TestClient(app)


def _fija(p, L, B, h):
    p = copy.deepcopy(p)
    p["top_cover"] = {"case": "contacto_suelo_barras_grandes", "explicit_mm": None}
    p["search"].update(length_min_m=L, length_max_m=L, length_step_m=0.05, width_min_m=B, width_max_m=B,
                       width_step_m=0.05, h_min_m=h, h_max_m=h, h_step_m=0.05, auto_ranges=False)
    return p


def _resolver_combinada(cliente, monkeypatch, p):
    capturados = []
    orig = cg.solve_combined_footing

    def espia(*a, **k):
        r = orig(*a, **k)
        capturados.append(r)
        return r

    monkeypatch.setattr(cg, "solve_combined_footing", espia)
    assert cliente.post("/api/design-combined", json=p).status_code == 200
    return capturados[-1]


def _entrada(r, id_):
    return next(e for e in r.trace.entries if e.id == id_)


# --- OV-1 ---------------------------------------------------------------------------------

def test_la_franja_de_una_columna_rectangular_usa_su_lado_longitudinal(cliente, monkeypatch):
    r = _resolver_combinada(cliente, monkeypatch, _fija(OVIEDO, 7.05, 2.60, 0.80))
    d = r.d_bottom_m if hasattr(r, "d_bottom_m") else None
    por_columna = {t.column_label: t for t in r.transverse_strips}
    # C1 0,50 × 0,35 y C2 0,80 × 0,35, con la longitudinal en X: el ancho es bx + d.
    c1, c2 = por_columna["C1"], por_columna["C2"]
    d_c1 = c1.strip_width_m - 0.50
    d_c2 = c2.strip_width_m - 0.80
    assert d_c1 == pytest.approx(d_c2, abs=1e-12)          # el mismo d en las dos
    assert 0.6 < d_c1 < 0.75                               # d de una zapata de 0,80 m
    if d is not None:
        assert d_c1 == pytest.approx(d, abs=1e-9)
    # El voladizo sigue midiéndose con el lado transversal: (2,60 − 0,35)/2.
    assert c2.cantilever_m == pytest.approx((2.60 - 0.35) / 2.0, abs=1e-9)


def test_con_columnas_cuadradas_el_ancho_no_cambia(cliente, monkeypatch):
    p = copy.deepcopy(OVIEDO)
    for c in p["columns"]:
        c.update(shape="cuadrada", bx_m=0.50, by_m=0.50)
    r = _resolver_combinada(cliente, monkeypatch, _fija(p, 7.05, 2.60, 0.80))
    anchos = {t.column_label: t.strip_width_m for t in r.transverse_strips}
    assert anchos["C1"] == pytest.approx(anchos["C2"], abs=1e-12)
    assert anchos["C1"] - 0.50 == pytest.approx(r.transverse_strips[0].strip_width_m - 0.50, abs=1e-12)


# --- OV-2 ---------------------------------------------------------------------------------

def test_la_sobrecarga_sube_la_presion_de_la_combinada_exactamente_en_s(cliente, monkeypatch):
    base = _resolver_combinada(cliente, monkeypatch, _fija(OVIEDO, 7.05, 2.60, 0.80))
    p = _fija(OVIEDO, 7.05, 2.60, 0.80)
    p["soil"]["surcharge_kPa"] = 0.02  # 200 kg/m², en kgf/cm²
    con = _resolver_combinada(cliente, monkeypatch, p)
    s = 0.02 * KGF_CM2_A_KPA
    q0, q1 = _entrada(base, "contact_pressure").result_value, _entrada(con, "contact_pressure").result_value
    # La sobrecarga es uniforme y centrada: el pico sube casi exactamente s (la excentricidad
    # de las columnas se diluye un poco al crecer la carga total).
    assert q1 - q0 == pytest.approx(s, rel=2e-2)
    sc = _entrada(con, "surcharge")
    assert sc.result_value == pytest.approx(s * 7.05 * 2.60, rel=1e-9)
    assert any("NO entra en la estabilidad" in h for h in sc.hypotheses)
    # Sin sobrecarga no hay entrada en la traza: las geometrías de siempre no se mueven.
    assert all(e.id != "surcharge" for e in base.trace.entries)
    # El diseño factorizado no cambia: el punzonamiento da lo mismo.
    assert _entrada(con, "punching_C1").result_value == pytest.approx(_entrada(base, "punching_C1").result_value, abs=1e-12)


def test_la_sobrecarga_en_la_aislada_entra_en_la_presion_y_no_en_el_diseno(cliente):
    """El ejemplo de contrato tiene la geometría fija (2,0 × 2,6 × 0,4 m) y está en kPa."""
    def una(s):
        p = copy.deepcopy(AISLADA)
        p["soil"]["surcharge_kPa"] = s
        j = cliente.post("/api/design", json=p).json()
        return j["top"][0] if j["top"] else j

    a, b = una(0.0), una(2.0)  # margen del ejemplo: qmax 144,7 frente a 150 kPa
    assert (a["B_m"], a["L_m"], a["h_m"]) == (b["B_m"], b["L_m"], b["h_m"])
    # Reconstrucción a mano: s/c uniforme sobre B × L sube la presión media exactamente s.
    assert b["qavg_kPa"] - a["qavg_kPa"] == pytest.approx(2.0, abs=1e-9)
    assert b["qmax_kPa"] > a["qmax_kPa"]
    # El diseño factorizado y el peso propio no cambian.
    for k in ("punching_ratio", "Mu_x_kNm", "Mu_y_kNm", "As_req_x_cm2", "self_weight_kN"):
        assert b[k] == pytest.approx(a[k], abs=1e-12), k


def test_la_sobrecarga_entra_en_la_presion_de_cada_zapata_de_la_conectada(cliente, monkeypatch):
    """Cada zapata de la conectada se verifica con `evaluate_candidate`, la misma función de la
    aislada: la sobrecarga le llega por ahí, a las dos."""
    import engine.foundation.connected_solver as cs

    contrato = json.loads(Path("docs/contratos/ejemplos/conectada.zapata.json").read_text(encoding="utf-8"))
    base = contrato.get("peticion", contrato)
    presiones: list[float] = []
    orig = cs.evaluate_candidate

    def espia(*a, **k):
        c = orig(*a, **k)
        presiones.append(c.trace.by_id("contact_pressure").result_value)
        return c

    monkeypatch.setattr(cs, "evaluate_candidate", espia)

    def correr(s):
        import api.server as servidor
        servidor._connected_cache.clear()  # la misma petición puede venir resuelta de otra prueba
        presiones.clear()
        p = copy.deepcopy(base)
        p["soil"]["surcharge_kPa"] = s
        assert cliente.post("/api/design-connected", json=p).status_code == 200
        return list(presiones)

    sin, con = correr(0.0), correr(5.0)
    assert len(sin) == len(con) > 0
    # La sobrecarga es uniforme sobre cada huella: cada presión sube unos 5 kPa (exacto en
    # la media; en el pico, casi).
    assert all(b - a == pytest.approx(5.0, rel=5e-2) for a, b in zip(sin, con))
