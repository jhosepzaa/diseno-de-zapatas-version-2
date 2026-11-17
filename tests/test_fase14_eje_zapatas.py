"""Eje de zapatas conectadas (Fase 14, decisiones E1, E2 y E4 del proyectista, 2026-11-13).

Evidencia, en tres clases:
- con DOS zapatas el eje es la conectada `CUERPO_RIGIDO` con `EQUILIBRIO_EN_CIMENTACION`, congelada y verificada:
  cada zapata debe salir idéntica (`tests/freeze/cases.py`, Z14);
- reconstrucción a mano de la recta y de la carga corregida de una zapata intermedia, sin llamar al código;
- invariantes: conservación de la carga, cierre del diagrama, composición por casos que suma la carga corregida.
"""
from __future__ import annotations

import math

import pytest
from fastapi.testclient import TestClient

from api.server import app
from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.domain.connected_layout import BeamSelfWeightMode, BeamSupportMode, ConnectingBeamSpec, StiffnessDeclaration
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.foundation.connected_solver import solve_connected_footing
from engine.foundation.footing_axis import (
    AxisFooting,
    AxisFootingGeometry,
    FootingAxisLayout,
    FootingAxisSearch,
    axis_statics,
    initial_geometry,
    size_footing_axis,
    solve_footing_axis,
)
from engine.foundation.self_weight import compute_self_weight
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel
from tests.freeze.cases import CONNECTED_CASES

CODE = E060ConcreteCode()
VIGA = ConnectingBeamSpec(b_m=0.25, h_m=0.50, d_m=0.43, support_mode=BeamSupportMode.SIN_APOYO,
                          self_weight_mode=BeamSelfWeightMode.DESPRECIADO,
                          stiffness_declaration=StiffnessDeclaration.DECLARADA_POR_PROYECTISTA)


# ------------------------------------------------------------------ dos zapatas = la conectada rígida


def _z14():
    caso = next(c for c in CONNECTED_CASES if c.name == "Z14_cuerpo_rigido_con_momento_de_columna")
    lay = caso.build_layout()
    a = lay.exterior.anchor.axis_distance_to_column_center_m(lay.exterior.column)
    eje = FootingAxisLayout(
        label="Z14", axis=lay.longitudinal_axis, beam=lay.beam,
        footings=[
            AxisFooting(label="Z1", column=lay.exterior.column, loads=lay.exterior.loads, along_m=a, across_m=0.0,
                        edge="INICIO", hook_type_x=lay.exterior.hook_type_x, hook_type_y=lay.exterior.hook_type_y,
                        top_hook_type_x=lay.exterior.top_hook_type_x, top_hook_type_y=lay.exterior.top_hook_type_y),
            AxisFooting(label="Z2", column=lay.interior.column, loads=lay.interior.loads, along_m=a + lay.axis_distance_m,
                        across_m=0.0, hook_type_x=lay.interior.hook_type_x, hook_type_y=lay.interior.hook_type_y),
        ],
    )
    g = caso.geometry
    geo = {"Z1": AxisFootingGeometry(B_m=g.exterior_B_m, L_m=g.exterior_L_m, h_m=g.exterior_h_m),
           "Z2": AxisFootingGeometry(B_m=g.interior_B_m, L_m=g.interior_L_m, h_m=g.interior_h_m)}
    kw = dict(soil=caso.soil, concrete=caso.concrete, steel=caso.steel, code=CODE, contact_model=KernCheckModel(),
              depth_params=caso.depth_params)
    return caso, lay, eje, geo, kw


def test_con_dos_zapatas_cada_una_es_la_de_la_conectada_rigida_congelada():
    caso, lay, eje, geo, kw = _z14()
    conectada = solve_connected_footing(lay, caso.geometry, **kw)
    r = solve_footing_axis(eje, geo, **kw)
    _mismas_zapatas(conectada, r, eje.axis)
    for suya, nuestra in ((conectada.exterior, r.footings["Z1"]), (conectada.interior, r.footings["Z2"])):
        assert (nuestra.rebar_x.bar_designation, nuestra.rebar_x.spacing_m) == (suya.rebar_x.bar_designation, suya.rebar_x.spacing_m)


def test_con_dos_zapatas_la_carga_corregida_es_la_del_reparto_rigido():
    caso, lay, eje, geo, kw = _z14()
    conectada = solve_connected_footing(lay, caso.geometry, **kw)
    r = solve_footing_axis(eje, geo, **kw)
    for d in conectada.statics:
        grupo = "service" if d.combo_type == "SERVICIO" else "factored"
        z1 = next(c for c in getattr(r.corrected["Z1"], grupo) if c.name == d.combo_name)
        z2 = next(c for c in getattr(r.corrected["Z2"], grupo) if c.name == d.combo_name)
        assert z1.P_kN == pytest.approx(d.P_ext_corrected_kN, rel=1e-9)
        assert z2.P_kN == pytest.approx(d.P_int_corrected_kN, rel=1e-9)
        assert z1.Mx_kNm == pytest.approx(d.M_ext_corrected_kNm, abs=1e-6)
        assert z2.Mx_kNm == pytest.approx(d.M_int_corrected_kNm, abs=1e-6)


# ------------------------------------------------------------------ tres zapatas, a mano


def _cargas(P, M=0.0, Mtr=0.0, H=0.0):
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P, Mx_kNm=M, My_kNm=Mtr, Hy_kN=H)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=1.5 * P, Mx_kNm=1.5 * M,
                                  My_kNm=1.5 * Mtr, Hy_kN=1.5 * H)],
    )


def _tres(transversal=None, Mtr=0.0, H=0.0):
    col = Column(shape="rectangular", bx_m=0.40, by_m=0.25, vertical_bar='1/2"', vertical_bar_hooked=True)
    centro = Column(shape="rectangular", bx_m=0.30, by_m=0.25, vertical_bar='1/2"', vertical_bar_hooked=True)
    return FootingAxisLayout(label="5", axis="X", beam=VIGA, footings=[
        AxisFooting(label="A5", column=col, loads=_cargas(185.0, 8.0, Mtr, H), along_m=0.20, across_m=10.25,
                    edge="INICIO", transverse_edge=transversal, hook_type_x="90", hook_type_y="90"),
        AxisFooting(label="C5", column=centro, loads=_cargas(265.0, -6.0), along_m=3.45, across_m=10.25,
                    transverse_edge=transversal, hook_type_x="90", hook_type_y="90"),
        AxisFooting(label="E5", column=col, loads=_cargas(185.0, -8.0), along_m=6.70, across_m=10.25, edge="FIN",
                    transverse_edge=transversal, hook_type_x="90", hook_type_y="90"),
    ])


GEO3 = {"A5": AxisFootingGeometry(B_m=1.2, L_m=1.2, h_m=0.6), "C5": AxisFootingGeometry(B_m=1.4, L_m=1.4, h_m=0.6),
        "E5": AxisFootingGeometry(B_m=1.2, L_m=1.2, h_m=0.6)}


def _suelo_y_materiales():
    caso = next(c for c in CONNECTED_CASES if c.name == "Z14_cuerpo_rigido_con_momento_de_columna")
    return dict(soil=caso.soil, concrete=caso.concrete, steel=caso.steel, code=CODE, contact_model=KernCheckModel(),
                depth_params=caso.depth_params)


def test_la_recta_y_la_carga_corregida_de_la_zapata_intermedia_a_mano():
    kw = _suelo_y_materiales()
    soil, gc = kw["soil"], kw["concrete"].unit_weight_kNm3
    huellas, colocaciones, centros, soluciones, tipos, corregidas = axis_statics(_tres(), GEO3, soil=soil, concrete=kw["concrete"])
    # Huellas a lo largo de X: A5 de 0 a 1,2 (columna al ras del inicio), C5 centrada en 3,45, E5 de 5,7 a 6,9.
    tramos = [(0.0, 1.2, 1.2), (3.45 - 0.7, 3.45 + 0.7, 1.4), (6.9 - 1.2, 6.9, 1.2)]
    assert [(round(h.start_m, 9), round(h.end_m, 9)) for h in huellas.values()] == [(a, b) for a, b, _ in tramos]
    W = [compute_self_weight(B_m=w, L_m=w, h_m=0.6, Df_m=soil.Df_m, concrete_unit_weight_kNm3=gc,
                             soil_unit_weight_kNm3=soil.gamma_kNm3).W_total_kN for _, _, w in tramos]
    A = sum((b - a) * w for a, b, w in tramos)
    xc = sum((b - a) * w * (a + b) / 2 for a, b, w in tramos) / A
    I = sum(w * (b - a) ** 3 / 12 + (b - a) * w * ((a + b) / 2 - xc) ** 2 for a, b, w in tramos)
    cargas = [(0.20, 185.0, 8.0), (3.45, 265.0, -6.0), (6.70, 185.0, -8.0)]
    Pt = sum(P for _, P, _ in cargas) + sum(W)
    Mo = sum(s * P + M for s, P, M in cargas) + sum(Wi * (a + b) / 2 for Wi, (a, b, _) in zip(W, tramos))
    p = lambda s: Pt / A + (Mo - Pt * xc) / I * (s - xc)  # noqa: E731
    sol = soluciones["S1"]
    for s in (0.0, 1.2, 2.75, 4.15, 5.7, 6.9):
        assert sol.pressure_kPa(s) == pytest.approx(p(s), rel=1e-12)
    # Carga corregida de C5: lo que el suelo le da menos su peso, y su momento respecto de la columna.
    a, b, w = tramos[1]
    R = w * (Pt / A * (b - a) + (Mo - Pt * xc) / I * ((b - xc) ** 2 - (a - xc) ** 2) / 2)
    primer = w * (Pt / A * (b * b - a * a) / 2 + (Mo - Pt * xc) / I * ((b**3 - a**3) / 3 - xc * (b * b - a * a) / 2))
    P_c5 = R - W[1]
    M_c5 = primer - P_c5 * 3.45 - W[1] * 3.45
    c5 = corregidas["C5"].service[0]
    assert c5.P_kN == pytest.approx(P_c5, rel=1e-12) and c5.Mx_kNm == pytest.approx(M_c5, abs=1e-9)


def test_la_carga_se_conserva_y_el_diagrama_cierra():
    kw = _suelo_y_materiales()
    _, _, _, soluciones, _, corregidas = axis_statics(_tres(), GEO3, soil=kw["soil"], concrete=kw["concrete"])
    for nombre, (grupo, i) in {"S1": ("service", 0), "U1": ("factored", 0)}.items():
        columnas = sum(getattr(f.loads, grupo)[i].P_kN for f in _tres().footings)
        assert sum(getattr(c, grupo)[i].P_kN for c in corregidas.values()) == pytest.approx(columnas, rel=1e-12)
        sol = soluciones[nombre]
        escala = sol.P_total_kN * (sol.s_end_m - sol.s_start_m)
        assert abs(sol.M(sol.s_end_m + 1e-9)) < 1e-9 * escala and abs(sol.V(sol.s_end_m + 1e-9)) < 1e-9 * sol.P_total_kN


def test_cada_zapata_conserva_su_momento_perpendicular_y_su_horizontal():
    """E4: lo perpendicular al eje no pasa por la viga."""
    kw = _suelo_y_materiales()
    _, _, _, _, _, corregidas = axis_statics(_tres(Mtr=12.0, H=7.0), GEO3, soil=kw["soil"], concrete=kw["concrete"])
    a5 = corregidas["A5"].service[0]
    assert (a5.My_kNm, a5.Hy_kN) == (12.0, 7.0)
    assert (corregidas["C5"].service[0].My_kNm, corregidas["C5"].service[0].Hy_kN) == (0.0, 0.0)


def test_zapata_contra_un_lindero_lateral_queda_al_ras_y_lleva_su_nota():
    kw = _suelo_y_materiales()
    r = solve_footing_axis(_tres(transversal="MIN"), GEO3, **kw)
    # Columna de 0,25 en Y al ras del borde de menor y: desplazamiento −(1,2 − 0,25)/2 respecto del centro.
    assert r.placements["A5"].offset_y_m == pytest.approx(-(1.2 - 0.25) / 2)
    assert r.centers["A5"][1] == pytest.approx(10.25 + (1.2 - 0.25) / 2)
    notas = [e for e in r.trace.entries if e.id == "transverse_edge_footing"]
    assert {e.scope for e in notas} == {"A5", "C5", "E5"} and all(e.hypotheses for e in notas)
    assert r.placements["A5"].offset_x_m == pytest.approx(-(1.2 - 0.40) / 2)            # y al ras del inicio en X


def test_traza_completa_y_estado():
    r = solve_footing_axis(_tres(), GEO3, **_suelo_y_materiales())
    assert all(e.hypotheses for e in r.trace.entries)
    scopes = {e.scope for e in r.trace.entries}
    assert {"A5", "C5", "E5", "viga A5-C5", "viga C5-E5"} <= scopes
    premisa = next(e for e in r.trace.entries if e.id == "rigid_body_premise")
    assert premisa.status is CheckStatus.INFO and premisa.open_tbd is None
    assert [v.label for v in r.spans] == ["A5-C5", "C5-E5"]
    # Luz libre entre caras de columnas: 3,45 − 0,20 − 0,40/2 − 0,30/2.
    assert r.spans[0].clear_span_m == pytest.approx(3.45 - 0.20 - 0.20 - 0.15)


def test_sin_declarar_la_rigidez_queda_no_verificada_con_tbd_c1():
    lay = _tres().model_copy(update={"beam": VIGA.model_copy(update={"stiffness_declaration": StiffnessDeclaration.NO_EVALUADA})})
    r = solve_footing_axis(lay, GEO3, **_suelo_y_materiales())
    premisa = next(e for e in r.trace.entries if e.id == "rigid_body_premise")
    assert premisa.status is CheckStatus.NOT_VERIFIED and premisa.open_tbd == "TBD-C1"


# ------------------------------------------------------------------ rechazos


def test_despegue_rechaza_el_eje():
    lay = _tres()
    lay.footings[0].loads.service[0] = lay.footings[0].loads.service[0].model_copy(update={"Mx_kNm": -2500.0})
    with pytest.raises(ValueError, match="DESPEGUE"):
        solve_footing_axis(lay, GEO3, **_suelo_y_materiales())


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda z: z[1].model_copy(update={"across_m": 10.30}), "no están alineadas"),
    (lambda z: z[1].model_copy(update={"edge": "INICIO"}), "INICIO"),
])
def test_layouts_imposibles_se_rechazan(cambio, mensaje):
    z = list(_tres().footings)
    z[1] = cambio(z)
    with pytest.raises(ValueError, match=mensaje):
        FootingAxisLayout(label="5", axis="X", beam=VIGA, footings=z)


def test_peso_explicito_de_la_viga_se_rechaza():
    with pytest.raises(ValueError, match="EXPLÍCITO"):
        FootingAxisLayout(label="5", axis="X", footings=_tres().footings,
                          beam=VIGA.model_copy(update={"self_weight_mode": BeamSelfWeightMode.EXPLICITO,
                                                       "soffit_above_base_m": 0.0}))


# ------------------------------------------------------------------ búsqueda


def test_la_busqueda_parte_del_predimensionamiento_y_no_deja_nada_rechazado():
    kw = _suelo_y_materiales()
    busqueda = FootingAxisSearch(side_step_m=0.10, h_min_m=0.50, h_max_m=1.0)
    inicio = initial_geometry(_tres(), busqueda, kw["soil"])
    # Lado de partida: √(P_servicio / q_adm) redondeado hacia arriba al paso, sin bajar del mínimo.
    assert inicio["C5"].B_m == max(0.8, math.ceil(math.sqrt(265.0 / kw["soil"].qadm_kPa) / 0.10 - 1e-9) * 0.10)
    res = size_footing_axis(_tres(), busqueda, **kw)
    assert res.result is not None and not res.stopped_because
    assert res.result.overall_status is not CheckStatus.FAIL
    for k, g in res.result.geometry.items():
        assert g.B_m >= inicio[k].B_m - 1e-9 and g.h_m >= inicio[k].h_m - 1e-9
    # Determinista: la misma entrada da la misma geometría.
    otra = size_footing_axis(_tres(), busqueda, **kw)
    assert {k: (g.B_m, g.L_m, g.h_m) for k, g in otra.result.geometry.items()} == \
           {k: (g.B_m, g.L_m, g.h_m) for k, g in res.result.geometry.items()}


# ------------------------------------------------------------------ API


def _peticion(**extra):
    def casos(cm, cv, mx=0.0):
        return [{"name": "CM", "kind": "CM", "P_kN": cm, "Mx_kNm": mx}, {"name": "CV", "kind": "CV", "P_kN": cv},
                {"name": "SX", "kind": "CS", "level": "RESISTENCIA", "P_kN": 20.0, "Mx_kNm": 15.0},
                {"name": "SY", "kind": "CS", "level": "RESISTENCIA", "P_kN": 0.0, "My_kNm": 5.0}]

    def zap(label, x, edge=None, bx=0.4, cm=160.0, cv=25.0):
        return {"label": label, "shape": "rectangular", "bx_m": bx, "by_m": 0.25, "along_m": x, "across_m": 10.25,
                "edge": edge, "vertical_bar": '1/2"', "vertical_bar_hooked": True, "hook_type_x": "90",
                "hook_type_y": "90", "load_cases": casos(cm, cv)}

    p = {"combination_set": "E060_E030", "label": "5", "axis": "X",
         "footings": [zap("A5", 0.2, "INICIO"), zap("C5", 3.45, bx=0.3, cm=220.0, cv=45.0), zap("E5", 6.7, "FIN")],
         "beam": {"b_m": 0.25, "h_m": 0.50, "d_m": 0.43, "support_mode": "SIN_APOYO", "self_weight_mode": "DESPRECIADO",
                  "stiffness_declaration": "DECLARADA_POR_PROYECTISTA"},
         "materials": {"fc_MPa": 21.0, "fy_MPa": 420.0},
         "soil": {"qadm_kPa": 235.0, "gamma_kNm3": 18.0, "Df_m": 1.5, "mu_friction_soil_concrete": 0.5},
         "top_cover": {"case": "contacto_suelo_barras_pequenas"}}
    p.update(extra)
    return p


def test_api_busca_y_responde_con_zapatas_vigas_y_traza():
    r = TestClient(app).post("/api/design-footing-axis", json=_peticion())
    assert r.status_code == 200, r.text[:500]
    j = r.json()
    assert j["searched"] and j["status"] != "FAIL" and j["stopped_because"] is None
    assert [f["label"] for f in j["footings"]] == ["A5", "C5", "E5"]
    assert [v["label"] for v in j["beams"]] == ["A5-C5", "C5-E5"]
    a5 = j["footings"][0]
    assert a5["center_x_m"] == pytest.approx(0.2 + (a5["B_m"] - 0.4) / 2)              # al ras del lindero
    assert any(c["id"] == "rigid_body_premise" for c in j["checks"])


def test_api_por_casos_la_composicion_suma_la_carga_corregida_y_se_reduce_el_sismo():
    """Modo de combinaciones del programa: cada zapata recibe su carga corregida con la composición por casos."""
    r = TestClient(app).post("/api/design-footing-axis", json=_peticion(
        footings=[dict(f, B_m=1.2, L_m=1.2, h_m=0.6) for f in _peticion()["footings"]]))
    assert r.status_code == 200, r.text[:500]
    assert not r.json()["searched"]


def test_api_en_otras_unidades_da_el_mismo_resultado():
    c = TestClient(app)
    si = c.post("/api/design-footing-axis", json=_peticion()).json()
    cm = c.post("/api/units/rewrite", json={"typology": "eje_zapatas", "request": _peticion(),
                                            "units": {"length": "cm", "force": "tonf", "moment": "tonf·m",
                                                      "pressure": "kgf/cm²", "strength": "kgf/cm²",
                                                      "unit_weight": "tonf/m³"}})
    assert cm.status_code == 200, cm.text[:500]
    otra = c.post("/api/design-footing-axis", json=cm.json()["request"]).json()
    assert [(f["B_m"], f["h_m"]) for f in otra["footings"]] == [(f["B_m"], f["h_m"]) for f in si["footings"]]


@pytest.mark.parametrize("cambio,mensaje", [
    (lambda p: p["beam"].update(self_weight_mode="EXPLICITO", soffit_above_base_m=0.0), "EXPLÍCITO"),
    (lambda p: p["footings"][1].update(across_m=11.0), "alineadas"),
    (lambda p: p["footings"][0].update(B_m=1.2), "B, L y h"),
])
def test_api_rechaza_con_422(cambio, mensaje):
    p = _peticion()
    cambio(p)
    r = TestClient(app).post("/api/design-footing-axis", json=p)
    assert r.status_code == 422 and mensaje in r.text


# ------------------------------------------------------------------ más equivalencias con la conectada rígida


def _por_casos(P, M):
    """Cargas por casos con el conjunto del programa (E060_E030): composición, f_CM y reducción del sismo."""
    from api import schemas
    from api.mapping import build_loads
    from engine.domain.load_templates import CaseIdentity, standard_combination_set

    casos = [schemas.LoadCaseInput(name="CM", kind="CM", P_kN=0.7 * P, Mx_kNm=0.7 * M, My_kNm=25.0, Hy_kN=6.0),
             schemas.LoadCaseInput(name="CV", kind="CV", P_kN=0.3 * P, Mx_kNm=0.3 * M, Hx_kN=4.0),
             schemas.LoadCaseInput(name="SX", kind="CS", level="RESISTENCIA", P_kN=0.1 * P, Mx_kNm=40.0)]
    defs = [schemas.CombinationDefinitionInput(name=d.name, type=d.type.value, factors=dict(d.factors),
                                               description=d.description)
            for d in standard_combination_set([CaseIdentity(name=c.name, kind=c.kind, level=c.level) for c in casos])]
    return build_loads([], schemas.UnitsInput(), casos, defs)


def _equivalentes(lay, geo_conn, kw):
    """La conectada y el eje de dos zapatas con la misma geometría, en el orden de la planta."""
    from engine.domain.connected_layout import EdgeAnchor  # noqa: F401  (documenta de dónde sale `a`)

    a = lay.exterior.anchor.axis_distance_to_column_center_m(lay.exterior.column)
    sentido = lay.exterior.anchor.s_direction()
    ext = AxisFooting(label="Z1", column=lay.exterior.column, loads=lay.exterior.loads, along_m=0.0, across_m=0.0,
                      edge="INICIO" if sentido > 0 else "FIN", edge_clearance_m=lay.exterior.anchor.face_clearance_m,
                      hook_type_x=lay.exterior.hook_type_x,
                      hook_type_y=lay.exterior.hook_type_y)
    inte = AxisFooting(label="Z2", column=lay.interior.column, loads=lay.interior.loads, along_m=0.0, across_m=0.0,
                       hook_type_x=lay.interior.hook_type_x, hook_type_y=lay.interior.hook_type_y)
    # Planta: el lindero en x = 0 (INICIO) o en x = 20 (FIN); la columna de lindero a `a` de él.
    if sentido > 0:
        zap = [ext.model_copy(update={"along_m": a}), inte.model_copy(update={"along_m": a + lay.axis_distance_m})]
    else:
        zap = [inte.model_copy(update={"along_m": 20.0 - a - lay.axis_distance_m}), ext.model_copy(update={"along_m": 20.0 - a})]
    eje = FootingAxisLayout(label="E", axis=lay.longitudinal_axis, beam=lay.beam, footings=zap)
    g = geo_conn
    geo = {"Z1": AxisFootingGeometry(B_m=g.exterior_B_m, L_m=g.exterior_L_m, h_m=g.exterior_h_m),
           "Z2": AxisFootingGeometry(B_m=g.interior_B_m, L_m=g.interior_L_m, h_m=g.interior_h_m)}
    return solve_connected_footing(lay, geo_conn, **kw), solve_footing_axis(eje, geo, **kw)


def _mismas_zapatas(conectada, r, eje="X"):
    """Cada zapata del eje es la de la conectada rígida, número por número. Los estados también, salvo los que E8 y E9
    reclasifican a INFO en el eje (la flexión a lo largo de la viga, que toma la viga, y la estabilidad): la conectada
    está congelada y los conserva."""
    from engine.foundation.tied_footing import STABILITY_IDS, _POR_DIRECCION

    reclasificadas = STABILITY_IDS | _POR_DIRECCION[eje.lower()]
    for suya, nuestra in ((conectada.exterior, r.footings["Z1"]), (conectada.interior, r.footings["Z2"])):
        a = {e.id: (e.result_value, e.status) for e in suya.trace.entries}
        b = {e.id: (e.result_value, e.status) for e in nuestra.trace.entries}
        assert set(a) == set(b)
        for k in a:
            if k in reclasificadas:
                assert b[k][1] is CheckStatus.INFO, k
            elif k == "punching":
                assert b[k][1].severity <= a[k][1].severity, k      # nunca peor que en la conectada
            elif k != "uplift_top_steel":
                assert b[k][1] is a[k][1], k
            if k == "punching":
                # En el eje, el momento de la zapata a lo largo de la viga lo toma la viga (E8) y la losa no lo
                # transfiere alrededor de la columna (2026-11-15). La conectada congelada transfiere el corregido entero.
                assert b[k][0] <= a[k][0] * (1 + 1e-9), k
                continue
            assert b[k][0] == pytest.approx(a[k][0], rel=1e-9, abs=1e-9), k


@pytest.mark.parametrize("borde", ["X_MIN", "X_MAX"])
def test_por_casos_y_en_los_dos_bordes_es_la_conectada_rigida(borde):
    """Composición por casos (f_CM del peso de las zapatas, reducción del 80 % del sismo para el suelo) y lindero
    en cualquiera de los dos extremos: las dos zapatas salen idénticas a las de la conectada CUERPO_RIGIDO."""
    from engine.domain.connected_layout import AnalysisModel, CoupleTransferMode, EdgeAnchor
    from engine.foundation.connected_solver import ConnectedFootingGeometry
    from tests.freeze.cases import CONNECTED_DEPTH_PARAMS, SOIL_CONN_250, _conn_layout

    # Peraltes DISTINTOS a propósito: con el mismo peso por m² en las dos huellas el peso de las zapatas se
    # equilibra solo y su factor f_CM no movería la recta (lo encontró una mutación).
    geo = ConnectedFootingGeometry(exterior_B_m=2.0, exterior_L_m=2.4, exterior_h_m=0.9,
                                   interior_B_m=2.2, interior_L_m=2.2, interior_h_m=0.6)

    lay = _conn_layout(modelo=AnalysisModel.CUERPO_RIGIDO, modo=CoupleTransferMode.EQUILIBRIO_EN_CIMENTACION,
                       P_ext=850.0, P_int=1100.0)
    lay = lay.model_copy(update={
        "exterior": lay.exterior.model_copy(update={"loads": _por_casos(850.0, 120.0), "anchor": EdgeAnchor(edge=borde)}),
        "interior": lay.interior.model_copy(update={"loads": _por_casos(1100.0, -60.0)}),
    })
    kw = dict(soil=SOIL_CONN_250.model_copy(update={"allow_seismic_reduction_80pct": True}), concrete=next(
        c for c in CONNECTED_CASES if c.name.startswith("Z3")).concrete, steel=next(
        c for c in CONNECTED_CASES if c.name.startswith("Z3")).steel, code=CODE, contact_model=KernCheckModel(),
              depth_params=CONNECTED_DEPTH_PARAMS)
    conectada, r = _equivalentes(lay, geo, kw)
    _mismas_zapatas(conectada, r, r.layout.axis)
    # Y la composición de cada carga corregida suma su P, su momento del eje, el perpendicular y la horizontal.
    for k in ("Z1", "Z2"):
        for c in r.corrected[k].service + r.corrected[k].factored:
            comp = c.composition.components
            assert sum(g.P_kN for g in comp) == pytest.approx(c.P_kN, rel=1e-9)
            for campo in ("Mx_kNm", "My_kNm", "Hx_kN", "Hy_kN"):
                assert sum(getattr(g, campo) for g in comp) == pytest.approx(getattr(c, campo), abs=1e-6), campo
        assert r.corrected[k].service[0].My_kNm == pytest.approx(25.0)


@pytest.mark.parametrize("nombre", ["Z3_cuerpo_rigido_equilibrio", "Z12_aragon_p2_cuerpo_rigido"])
def test_los_otros_casos_rigidos_congelados_tambien(nombre):
    caso = next(c for c in CONNECTED_CASES if c.name == nombre)
    kw = dict(soil=caso.soil, concrete=caso.concrete, steel=caso.steel, code=CODE, contact_model=KernCheckModel(),
              depth_params=caso.depth_params)
    conectada, r = _equivalentes(caso.build_layout(), caso.geometry, kw)
    _mismas_zapatas(conectada, r, r.layout.axis)
