"""Fase 13, paso 4: zapata corrida armada (D13-1 A, D13-3 A, D13-7; decisiones del 2026-11-08).

Las reconstrucciones se escriben a mano, con la distribución lineal de contacto total
q(s, t) = P/(B·L)·(1 + 12·ex·s/B² + 12·ey·t/L²), sin llamar al módulo que se prueba.
"""

from __future__ import annotations

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.combined_solver import solve_combined_footing
from engine.foundation.strip_footing import StripDeclaration, strip_search_ranges
from engine.reinforcement.face_reinforcement import TopCoverDeclaration
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel

LARGO, ANCHO, H = 20.0, 1.5, 0.60
T = 0.15
SUELO = SoilProfile(qadm_kPa=300.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=18.0,
                    Df_m=1.20, source_notes="prueba")
NUDO = Column(shape="cuadrada", bx_m=0.0, by_m=0.0, element_type="APOYO_SIN_SECCION")
COLUMNA = Column(shape="rectangular", bx_m=0.25, by_m=0.40, vertical_bar='5/8"', vertical_bar_hooked=True)


def _elem(label, s, elemento, P, Mx=0.0, t=0.0):
    return ColumnOnFooting(
        label=label,
        placement=ColumnPlacement(column=elemento, offset_x_m=s - LARGO / 2.0, offset_y_m=t),
        loads=LoadCaseSet(
            service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P / 1.4)],
            factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=P, Mx_kNm=Mx)],
        ),
    )


def _layout(t=0.0, ancho=ANCHO, Mx=0.0):
    return CombinedFootingLayout(B_m=LARGO, L_m=ancho, columns=[
        _elem("N1", 1.0, NUDO, 100.0, t=t), _elem("C1", 5.0, COLUMNA, 300.0, t=t),
        _elem("N2", 10.0, NUDO, 200.0, Mx=Mx, t=t), _elem("C2", 15.0, COLUMNA, 300.0, t=t),
        _elem("N3", 19.0, NUDO, 100.0, t=t),
    ])


def _resolver(layout, declaracion="CUERPO_RIGIDO", barra="SIN_REFUERZO"):
    return solve_combined_footing(
        layout, H, soil=SUELO, concrete=MaterialConcrete(fc_MPa=21.0), steel=MaterialSteel(fy_MPa=420.0),
        code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
        strip=StripDeclaration(wall_label="A", wall_thickness_m=T, rigid_body=declaracion,
                               wall_vertical_bar=barra),
    )


PU = 1000.0


def test_presion_uniforme_por_metro_reconstruida_a_mano():
    r = _resolver(_layout())
    q = PU / (LARGO * ANCHO)
    c = (ANCHO - T / 2.0) / 2.0                     # desde el núcleo de espesor t/2
    franja = r.transverse_strips[0]
    assert franja.cantilever_m == pytest.approx(c, rel=1e-12)
    assert franja.Mu_kNm == pytest.approx(q * c**2 / 2.0 * LARGO, rel=1e-9)   # Mu/m × L
    assert franja.strip_width_m == pytest.approx(LARGO)
    d = r.d_bottom_m
    assert r.trace.by_id("shear_transversal").result_value == pytest.approx(q * (c - d), rel=1e-9)


def test_presion_pico_en_los_dos_sentidos_reconstruida_a_mano():
    """El momento lleva la resultante a lo largo; el eje del muro, a lo ancho."""
    Mx, t_muro = 800.0, 0.10
    r = _resolver(_layout(t=t_muro, Mx=Mx))
    # A mano: posiciones simétricas respecto del centro, así que ex = Mx/P; ey = t_muro.
    ex, ey = Mx / PU, t_muro
    assert abs(6 * ex / LARGO) + abs(6 * ey / ANCHO) < 1.0   # contacto total: vale la lineal

    def q(s, t):
        return PU / (LARGO * ANCHO) * (1 + 12 * ex * s / LARGO**2 + 12 * ey * t / ANCHO**2)

    cara = t_muro + T / 4.0                           # lado + (el voladizo que gobierna es el −)
    cara_baja = t_muro - T / 4.0

    def momento(s, lo, hi, f):
        n = 2000
        h = (hi - lo) / n
        return sum(q(s, lo + (i + 0.5) * h) * abs(lo + (i + 0.5) * h - f) * h for i in range(n))

    peor = max(
        momento(LARGO / 2, cara, ANCHO / 2, cara),
        momento(LARGO / 2, -ANCHO / 2, cara_baja, cara_baja),
    )
    assert r.transverse_strips[0].Mu_kNm / LARGO == pytest.approx(peor, rel=1e-5)


def test_clasificacion_L_mayor_que_10B():
    ok = _resolver(_layout())
    assert ok.trace.by_id("shape_ratio").status is CheckStatus.PASS
    corta = _resolver(_layout(ancho=2.0))           # L/B = 10: no es mayor que 10
    assert corta.trace.by_id("shape_ratio").status is CheckStatus.FAIL
    assert any("5.17" in m for m in corta.discard_reasons)


def test_sin_declarar_la_rigidez_queda_no_verificada_sin_tbd():
    r = _resolver(_layout(), declaracion="NO_EVALUADA")
    e = r.trace.by_id("strip_rigid_body")
    assert e.status is CheckStatus.NOT_VERIFIED and e.open_tbd is None
    assert r.overall_status is CheckStatus.NOT_VERIFIED
    assert _resolver(_layout()).trace.by_id("strip_rigid_body").status is CheckStatus.INFO


def test_solo_punzonan_las_columnas():
    r = _resolver(_layout())
    assert len(r.punching) == 2                     # C1 y C2; los nudos no
    assert r.trace.by_id("punching_A").status is CheckStatus.INFO
    assert r.trace.by_id("punching_C1").status is not None
    assert r.trace.by_id("punching_N1") is None
    assert r.trace.by_id("anchorage_A").status is CheckStatus.INFO
    assert r.trace.by_id("anchorage_N1") is None


def test_el_desarrollo_se_mide_desde_la_cara_del_muro():
    """M3 B: longitud disponible = voladizo desde la cara − recubrimiento."""
    r = _resolver(_layout())
    c_cara = (ANCHO - T) / 2.0
    assert r.transverse_strips[0].rebar.ld_available_m == pytest.approx(c_cara - 0.075, rel=1e-9)


def test_rangos_automaticos_respetan_las_dos_condiciones():
    rangos = strip_search_ranges([(0.0, 0.25), (18.0, 0.25)], Df_m=1.70, width_step_m=0.05)
    assert rangos["length_min_m"] == pytest.approx(18.25)
    assert rangos["first_edge_m"] == pytest.approx(0.125)
    assert rangos["width_min_m"] * 5 >= 1.70            # E.050 art. 23.1
    assert rangos["length_min_m"] > 10 * rangos["width_max_m"]   # E.050 5.17
    with pytest.raises(ValueError, match="continua"):
        strip_search_ranges([(0.0, 0.25), (2.0, 0.25)], Df_m=1.70, width_step_m=0.05)


# ------------------------------------------------------------------ API


def _combo(P, M=0.0, tipo="SERVICIO"):
    return {"name": "S1" if tipo == "SERVICIO" else "U1", "type": tipo, "P_kN": P, "Mx_kNm": M}


def _peticion(declaracion="CUERPO_RIGIDO"):
    def nudo(etq, s, P):
        return {"label": etq, "shape": "cuadrada", "bx_m": 0.0, "by_m": 0.0,
                "element_type": "APOYO_SIN_SECCION", "distance_from_first_m": s,
                "combinations": [_combo(P), _combo(1.4 * P, tipo="FACTORIZADA")]}

    def col(etq, s, P):
        return {"label": etq, "shape": "rectangular", "bx_m": 0.25, "by_m": 0.40,
                "vertical_bar": '5/8"', "vertical_bar_hooked": True, "distance_from_first_m": s,
                "combinations": [_combo(P), _combo(1.4 * P, tipo="FACTORIZADA")]}

    return {
        "project_name": "Corrida de prueba",
        "columns": [nudo("N1", 0.0, 60.0), col("C1", 4.0, 180.0), nudo("N2", 9.0, 60.0),
                    col("C2", 14.0, 180.0), nudo("N3", 18.0, 60.0)],
        "materials": {"fc_MPa": 21.0, "fy_MPa": 420.0, "bar_type": "corrugada", "concrete_unit_weight_kNm3": 24.0},
        "soil": {"qadm_kPa": 245.0, "pressure_basis": "BRUTA", "gamma_kNm3": 18.0, "Df_m": 1.2, "source_notes": "prueba"},
        "search": {"auto_ranges": True, "width_step_m": 0.1, "h_min_m": 0.5, "h_max_m": 0.7, "h_step_m": 0.1,
                   "first_column_edge_distance_m": None},
        "top_cover": {"case": "contacto_suelo_barras_pequenas"},
        "strip": {"wall_label": "A", "wall_thickness_m": 0.15, "rigid_body_declaration": declaracion,
                  "wall_vertical_bar": "SIN_REFUERZO"},
    }


def test_api_busca_el_ancho_y_rotula_segun_la_declaracion():
    from fastapi.testclient import TestClient

    from api.server import app

    cliente = TestClient(app)
    r = cliente.post("/api/design-strip", json=_peticion())
    assert r.status_code == 200, r.text[:500]
    j = r.json()
    assert j["top"], j.get("search_note")
    a = j["top"][0]
    assert a["length_m"] == pytest.approx(18.0)             # la del muro: los nudos extremos sin sección
    assert a["length_m"] > 10 * a["width_m"]
    assert a["status_label"] == "CONFORME"
    assert [p["column_label"] for p in a["punching"]] == ["C1", "C2"]
    assert "E.050" in j["search_note"]
    sin = cliente.post("/api/design-strip", json=_peticion("NO_EVALUADA")).json()
    assert sin["top"][0]["status_label"] == "NO VERIFICADA"


def test_api_memoria_y_unidades():
    from fastapi.testclient import TestClient

    from api.server import app

    cliente = TestClient(app)
    html = cliente.post("/api/report-strip", json=_peticion())
    assert html.status_code == 200, html.text[:500]
    assert "Zapata corrida" in html.text and "por metro" in html.text
    assert "Ancho de las franjas" not in html.text
    p = _peticion()
    p["units"] = {"force": "kN", "moment": "kN·m", "pressure": "kPa", "strength": "MPa", "length": "m", "unit_weight": "kN/m³"}
    nuevo = dict(p["units"], length="cm")
    r = cliente.post("/api/units/rewrite", json={"typology": "corrida", "units": nuevo, "request": p})
    assert r.status_code == 200, r.text[:300]
    assert r.json()["request"]["strip"]["wall_thickness_m"] == pytest.approx(15.0)
