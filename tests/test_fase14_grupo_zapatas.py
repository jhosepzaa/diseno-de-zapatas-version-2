"""Parrilla y grupo de zapatas con vigas en X y en Y (Fase 14, E7, 2026-11-14).

Evidencia:
- con UNA fila de zapatas unidas en X (o en Y) la parrilla es el eje rígido de `rigid_axis` (E2), cuyo diagrama sale
  por cuerpo libre: presiones, cargas corregidas, momento y cortante de la viga deben coincidir;
- invariantes de la parrilla: equilibrio global de fuerzas y momentos, las restricciones de cada viga se cumplen, y
  una malla cerrada (cuatro zapatas, cuatro vigas) se resuelve;
- el grupo con una sola fila es el eje de zapatas (`footing_axis`): cada zapata sale idéntica;
- con una viga en Y, la excentricidad en Y de una zapata de lindero la toma la viga (lo que el eje 8 no podía).
"""
from __future__ import annotations

import pytest

from engine.analysis.footing_grid import GridBeam, GridFootprint, GridLoad, solve_footing_grid
from engine.analysis.rigid_axis import AxisFootprint, AxisLoad, solve_rigid_axis
from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.domain.connected_layout import BeamSelfWeightMode, BeamSupportMode, ConnectingBeamSpec, StiffnessDeclaration
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.depth_solver import DepthSearchParameters
from engine.foundation.footing_axis import AxisFooting, AxisFootingGeometry, FootingAxisLayout, solve_footing_axis
from engine.foundation.footing_group import (
    FootingGroupLayout,
    FootingGroupSearch,
    GroupBeam,
    GroupFooting,
    GroupFootingGeometry,
    GroupUplift,
    _huellas,
    group_statics,
    size_footing_group,
    solve_footing_group,
)
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel

# ------------------------------------------------------------------ parrilla contra el eje rígido

FILA = [("A", 0.0, 1.6, 1.4), ("C", 3.2, 2.0, 1.8), ("E", 6.6, 1.6, 1.4)]   # (etiqueta, centro, largo, ancho)
CARGAS = [("A", 0.25, 180.0, 12.0), ("C", 3.2, 260.0, -7.0), ("E", 6.45, 170.0, 9.0)]  # (huella, s, P, M)
PESOS = {"A": 20.0, "C": 31.0, "E": 19.0}


def _eje():
    hu = [AxisFootprint(k, c - L / 2, c + L / 2, B) for k, c, L, B in FILA]
    return solve_rigid_axis(hu, [AxisLoad(*x) for x in CARGAS], PESOS)


def _parrilla(en_y=False, invertida=False):
    y0 = 4.0
    hu, cargas = [], []
    for k, c, L, B in FILA:
        hu.append(GridFootprint(k, y0, c, B, L) if en_y else GridFootprint(k, c, y0, L, B))
    for k, s, P, M in CARGAS:
        # En Y el momento que desplaza la resultante hacia +y es My.
        cargas.append(GridLoad(k, y0, s, P, 0.0, M) if en_y else GridLoad(k, s, y0, P, M, 0.0))
    pos = {k: s for k, s, _, _ in CARGAS}
    pares = [("A", "C"), ("C", "E")]
    if invertida:
        pares = [("C", "A"), ("E", "C")]
    vigas = []
    for a, b in pares:
        pa, pb = ((y0, pos[a]), (y0, pos[b])) if en_y else ((pos[a], y0), (pos[b], y0))
        vigas.append(GridBeam(f"{a}{b}", a, b, *pa, *pb))
    return solve_footing_grid(hu, cargas, vigas, PESOS), vigas, pos


@pytest.mark.parametrize("en_y", [False, True])
def test_una_fila_es_el_eje_rigido(en_y):
    eje = _eje()
    sol, vigas, pos = _parrilla(en_y)
    for k, c, L, B in FILA:
        for s in (c - L / 2, c, c + L / 2):
            p = sol.pressure_kPa(k, 4.0, s) if en_y else sol.pressure_kPa(k, s, 4.0)
            assert p == pytest.approx(eje.pressure_kPa(s), rel=1e-9, abs=1e-9)
        P, M = eje.corrected(k, pos[k])
        Pg, Mx, My = sol.corrected(k, 4.0, pos[k]) if en_y else sol.corrected(k, pos[k], 4.0)
        assert Pg == pytest.approx(P, rel=1e-9)
        assert (My if en_y else Mx) == pytest.approx(M, abs=1e-7)
        assert (Mx if en_y else My) == pytest.approx(0.0, abs=1e-7)
    fin = {k: c + L / 2 for k, c, L, _ in FILA}
    ini = {k: c - L / 2 for k, c, L, _ in FILA}
    for v in vigas:
        sa = pos[v.a]
        # El momento de la parrilla es el del VANO LIBRE (entre los bordes de las zapatas), que es el que se diseña;
        # dentro de una zapata el diagrama del eje incluye la presión bajo ella.
        for t in (0.0, 0.4, 1.0):
            s = fin[v.a] + t * (ini[v.b] - fin[v.a])
            assert sol.beam_moment(v, s - sa) == pytest.approx(eje.M(s), rel=1e-9, abs=1e-7)
        assert sol.beam_shear(v) == pytest.approx(eje.V(0.5 * (fin[v.a] + ini[v.b])), rel=1e-9)


def test_viga_nombrada_al_reves_mismo_momento_cortante_con_signo_cambiado():
    eje = _eje()
    sol, vigas, pos = _parrilla(invertida=True)
    for v in vigas:
        sa, sb = pos[v.a], pos[v.b]
        s = 0.5 * (sa + sb)
        assert sol.beam_moment(v, abs(s - sa)) == pytest.approx(eje.M(s), rel=1e-9, abs=1e-7)
        assert sol.beam_shear(v) == pytest.approx(-eje.V(s), rel=1e-9)


# ------------------------------------------------------------------ invariantes de la parrilla


def _malla():
    """Cuatro zapatas en las esquinas de un rectángulo, cuatro vigas: malla cerrada."""
    hu = [GridFootprint("SO", 0.0, 0.0, 1.5, 1.5), GridFootprint("SE", 5.0, 0.0, 1.6, 1.4),
          GridFootprint("NO", 0.0, 4.0, 1.4, 1.7), GridFootprint("NE", 5.0, 4.0, 1.8, 1.8)]
    cargas = [GridLoad("SO", 0.2, 0.1, 210.0, 15.0, -8.0), GridLoad("SE", 4.8, 0.0, 160.0, -5.0, 20.0),
              GridLoad("NO", 0.0, 4.3, 240.0, 0.0, 11.0), GridLoad("NE", 5.1, 3.9, 300.0, 9.0, 0.0)]
    pts = {c.footprint: (c.x_m, c.y_m) for c in cargas}
    # Las vigas unen columnas alineadas: se alinean los apoyos por pares para que cada viga sea paralela a un eje.
    pts["SE"] = (4.8, 0.1)
    pts["NE"] = (4.8, 4.3)
    pts["NO"] = (0.2, 4.3)
    cargas = [GridLoad(c.footprint, *pts[c.footprint], c.P_kN, c.Mx_kNm, c.My_kNm) for c in cargas]
    vigas = [GridBeam("S", "SO", "SE", *pts["SO"], *pts["SE"]), GridBeam("N", "NO", "NE", *pts["NO"], *pts["NE"]),
             GridBeam("O", "SO", "NO", *pts["SO"], *pts["NO"]), GridBeam("E", "SE", "NE", *pts["SE"], *pts["NE"])]
    pesos = {"SO": 25.0, "SE": 24.0, "NO": 27.0, "NE": 35.0}
    return solve_footing_grid(hu, cargas, vigas, pesos), hu, cargas, vigas, pesos


def test_malla_cerrada_equilibrio_global():
    sol, hu, cargas, vigas, pesos = _malla()
    R = sum(sol.reaction(f.label)[0] for f in hu)
    Sx = sum(sol.reaction(f.label)[1] for f in hu)
    Sy = sum(sol.reaction(f.label)[2] for f in hu)
    Q = sum(c.P_kN for c in cargas) + sum(pesos.values())
    Qx = sum(c.P_kN * c.x_m + c.Mx_kNm for c in cargas) + sum(pesos[f.label] * f.xc_m for f in hu)
    Qy = sum(c.P_kN * c.y_m + c.My_kNm for c in cargas) + sum(pesos[f.label] * f.yc_m for f in hu)
    assert R == pytest.approx(Q, rel=1e-12)
    assert Sx == pytest.approx(Qx, rel=1e-12)
    assert Sy == pytest.approx(Qy, rel=1e-12)


def test_malla_cerrada_cumple_las_restricciones_de_cada_viga():
    sol, hu, cargas, vigas, pesos = _malla()
    por = {f.label: f for f in hu}

    def d(k, x, y):  # desplazamiento (= presión con k_s = 1) del plano de la zapata k en (x, y)
        return sol.pressure_kPa(k, x, y)

    for v in vigas:
        wa, aa, ba = sol.planes[v.a]
        wb, ab, bb = sol.planes[v.b]
        if v.axis == "X":
            assert aa == pytest.approx(ab, rel=1e-9, abs=1e-12)
            assert d(v.b, v.xb_m, v.yb_m) - d(v.a, v.xa_m, v.ya_m) == pytest.approx(aa * (v.xb_m - v.xa_m), abs=1e-9)
        else:
            assert ba == pytest.approx(bb, rel=1e-9, abs=1e-12)
            assert d(v.b, v.xb_m, v.yb_m) - d(v.a, v.xa_m, v.ya_m) == pytest.approx(ba * (v.yb_m - v.ya_m), abs=1e-9)
    assert por  # las cuatro huellas existen


def test_carga_corregida_conserva_la_carga_total():
    sol, hu, cargas, vigas, pesos = _malla()
    total = sum(sol.corrected(c.footprint, c.x_m, c.y_m)[0] for c in cargas)
    assert total == pytest.approx(sum(c.P_kN for c in cargas), rel=1e-12)


def test_viga_no_alineada_se_rechaza():
    with pytest.raises(ValueError, match="no están alineados"):
        GridBeam("D", "A", "B", 0.0, 0.0, 3.0, 2.0).axis  # noqa: B018


# ------------------------------------------------------------------ grupo de zapatas

CODE = E060ConcreteCode()
VIGA = ConnectingBeamSpec(b_m=0.25, h_m=0.50, d_m=0.43, support_mode=BeamSupportMode.SIN_APOYO,
                          self_weight_mode=BeamSelfWeightMode.DESPRECIADO,
                          stiffness_declaration=StiffnessDeclaration.DECLARADA_POR_PROYECTISTA)
SUELO = SoilProfile(qadm_kPa=200.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=18.0, Df_m=1.20)
KW = dict(soil=SUELO, concrete=MaterialConcrete(fc_MPa=21.0), steel=MaterialSteel(fy_MPa=420.0), code=CODE,
          contact_model=KernCheckModel(), depth_params=DepthSearchParameters(h_min_m=0.5, h_max_m=1.2, h_step_m=0.1))
COL = Column(shape="rectangular", bx_m=0.40, by_m=0.25, vertical_bar='1/2"', vertical_bar_hooked=True)
# La de la esquina, cuadrada: contra los dos linderos la barra inferior solo tiene el ancho de la columna para
# desarrollarse en cada dirección (E.060 §15.6.2), y con 0,25 m ni la de 3/8" con gancho alcanza.
ESQ = Column(shape="rectangular", bx_m=0.40, by_m=0.40, vertical_bar='1/2"', vertical_bar_hooked=True)


def _cargas(P, Mx=0.0, My=0.0, Hx=0.0, Hy=0.0):
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P, Mx_kNm=Mx, My_kNm=My, Hx_kN=Hx,
                                 Hy_kN=Hy)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=1.5 * P, Mx_kNm=1.5 * Mx,
                                  My_kNm=1.5 * My, Hx_kN=1.5 * Hx, Hy_kN=1.5 * Hy)],
    )


def test_grupo_de_una_fila_es_el_eje_de_zapatas():
    # Con fuerza horizontal en A5: lo horizontal de cada zapata es el de su columna, en el eje y en el grupo.
    datos = [("A5", 0.20, 185.0, 8.0, "MIN"), ("C5", 3.45, 265.0, -6.0, None), ("E5", 6.70, 185.0, -8.0, "MAX")]
    H = {"A5": (14.0, 9.0)}
    eje = FootingAxisLayout(label="5", axis="X", beam=VIGA, footings=[
        AxisFooting(label=k, column=COL, loads=_cargas(P, M, 0.0, *H.get(k, (0.0, 0.0))), along_m=x, across_m=10.25,
                    edge={"MIN": "INICIO", "MAX": "FIN"}.get(b), hook_type_x="90", hook_type_y="90")
        for k, x, P, M, b in datos])
    grupo = FootingGroupLayout(label="5", footings=[
        GroupFooting(label=k, column=COL, loads=_cargas(P, M, 0.0, *H.get(k, (0.0, 0.0))), x_m=x, y_m=10.25, edge_x=b,
                     hook_type_x="90", hook_type_y="90") for k, x, P, M, b in datos],
        beams=[GroupBeam(label="A5-C5", a="A5", b="C5", spec=VIGA), GroupBeam(label="C5-E5", a="C5", b="E5", spec=VIGA)])
    dims = {"A5": (1.3, 1.3, 0.6), "C5": (1.5, 1.5, 0.6), "E5": (1.3, 1.3, 0.6)}
    r_eje = solve_footing_axis(eje, {k: AxisFootingGeometry(B_m=b, L_m=l, h_m=h) for k, (b, l, h) in dims.items()}, **KW)
    r_gr = solve_footing_group(grupo, {k: GroupFootingGeometry(B_m=b, L_m=l, h_m=h) for k, (b, l, h) in dims.items()}, **KW)
    for k in dims:
        a = {e.id: (e.result_value, e.status) for e in r_eje.footings[k].trace.entries}
        b = {e.id: (e.result_value, e.status) for e in r_gr.footings[k].trace.entries}
        assert set(a) == set(b)
        for i in a:
            assert b[i][1] is a[i][1], (k, i)
            assert b[i][0] == pytest.approx(a[i][0], rel=1e-8, abs=1e-8), (k, i)
    for sp, bm in zip(r_eje.spans, r_gr.beams):
        assert bm.Mu_negative_kNm == pytest.approx(sp.Mu_negative_kNm, rel=1e-8, abs=1e-8)
        assert bm.Mu_positive_kNm == pytest.approx(sp.Mu_positive_kNm, rel=1e-8, abs=1e-8)
        assert bm.Vu_kN == pytest.approx(sp.Vu_kN, rel=1e-8)
    assert r_gr.concrete_volume_m3 == pytest.approx(r_eje.concrete_volume_m3, rel=1e-12)


def _esquina(con_viga_y=True, P_traccion=None):
    """La esquina del eje 8 en pequeño: Z1 en la esquina del lote (lindero en X e Y), Z2 en el eje de Z1 a lo largo de
    X y Z3 debajo de Z1 a lo largo de Y, las dos centradas en su columna. Z1 lleva un momento en Y hacia el lindero."""
    P1 = 150.0 if P_traccion is None else P_traccion
    zs = [GroupFooting(label="Z1", column=ESQ, loads=_cargas(P1, 0.0, 40.0), x_m=0.20, y_m=8.0 - 0.20, edge_x="MIN",
                       edge_y="MAX", hook_type_x="90", hook_type_y="90", top_hook_type_x="90", top_hook_type_y="90"),
          GroupFooting(label="Z2", column=COL, loads=_cargas(260.0), x_m=4.0, y_m=8.0 - 0.20,
                       hook_type_x="90", hook_type_y="90", top_hook_type_x="90", top_hook_type_y="90"),
          GroupFooting(label="Z3", column=COL, loads=_cargas(240.0), x_m=0.20, y_m=4.0,
                       hook_type_x="90", hook_type_y="90", top_hook_type_x="90", top_hook_type_y="90")]
    vigas = [GroupBeam(label="X", a="Z1", b="Z2", spec=VIGA)]
    if con_viga_y:
        vigas.append(GroupBeam(label="Y", a="Z1", b="Z3", spec=VIGA))
    return FootingGroupLayout(label="esq", footings=zs, beams=vigas)


GEO = {"Z1": GroupFootingGeometry(B_m=1.4, L_m=1.4, h_m=0.6), "Z2": GroupFootingGeometry(B_m=1.4, L_m=1.4, h_m=0.6),
       "Z3": GroupFootingGeometry(B_m=1.4, L_m=1.4, h_m=0.6)}


def _planos(lay):
    """La parrilla de servicio del grupo, sin peso propio, resuelta directamente (sin rechazar el despegue)."""
    _, hu = _huellas(lay, GEO)
    por = {f.label: f for f in lay.footings}
    cargas = [GridLoad(k, f.x_m, f.y_m, f.loads.service[0].P_kN, f.loads.service[0].Mx_kNm, f.loads.service[0].My_kNm)
              for k, f in por.items()]
    vigas = [GridBeam(v.label, v.a, v.b, por[v.a].x_m, por[v.a].y_m, por[v.b].x_m, por[v.b].y_m) for v in lay.beams]
    return solve_footing_grid(list(hu.values()), cargas, vigas, {}), por


def test_viga_en_y_lleva_la_excentricidad_de_la_esquina():
    sin, por = _planos(_esquina(False))
    con, _ = _planos(_esquina(True))
    z1 = por["Z1"]
    # E4: sin viga en Y, Z1 resiste sola su momento en Y —queda tal cual en su carga corregida— y despega: con la
    # columna en el borde, la resultante cae fuera del núcleo. Es el eje 8 del edificio.
    assert sin.corrected("Z1", z1.x_m, z1.y_m)[2] == pytest.approx(40.0, abs=1e-6)
    assert sin.min_pressure_kPa("Z1") < 0.0
    # Con la viga en Y hasta Z3, la parrilla lleva esa excentricidad y Z1 queda comprimida entera.
    assert con.min_pressure_kPa("Z1") > 0.0
    assert con.corrected("Z3", por["Z3"].x_m, por["Z3"].y_m)[0] != pytest.approx(240.0, abs=1e-3)
    # Equilibrio vertical de la viga en Y: lo que Z3 pierde o gana lo gana o pierde el resto del grupo.
    total = sum(con.corrected(k, f.x_m, f.y_m)[0] for k, f in por.items())
    assert total == pytest.approx(sum(f.loads.service[0].P_kN for f in por.values()), rel=1e-12)


def test_grupo_traza_premisa_presiones_y_direcciones_libres():
    r = solve_footing_group(_esquina(True), GEO, **KW)
    ids = {(e.scope, e.id) for e in r.trace.entries}
    assert (None, "rigid_body_premise") in ids and (None, "grid_pressure") in ids and (None, "foundation_depth") in ids
    lazos = {e.scope: e for e in r.trace.entries if e.id == "group_footing_ties"}
    assert lazos["Z1"].result_value == 2.0
    assert lazos["Z2"].result_value == 1.0 and "Resiste sola en Y" in lazos["Z2"].equation_substituted
    assert all(e.hypotheses for e in r.trace.entries)
    assert len(r.beams) == 2 and {b.axis for b in r.beams} == {"X", "Y"}


def test_rigidez_no_declarada_queda_no_verificada_con_tbd_c1():
    lay = _esquina(True)
    sin = VIGA.model_copy(update={"stiffness_declaration": StiffnessDeclaration.NO_EVALUADA})
    lay = lay.model_copy(update={"beams": [b.model_copy(update={"spec": sin}) for b in lay.beams]})
    r = solve_footing_group(lay, GEO, **KW)
    e = next(e for e in r.trace.entries if e.id == "rigid_body_premise")
    assert e.status is CheckStatus.NOT_VERIFIED and e.open_tbd == "TBD-C1"
    assert r.overall_status is not CheckStatus.PASS


def test_despegue_rechaza_y_nombra_las_zapatas():
    lay = _esquina(True, P_traccion=-300.0)
    with pytest.raises(GroupUplift) as exc:
        group_statics(lay, GEO, soil=SUELO, concrete=KW["concrete"])
    assert exc.value.labels


def test_superposicion_y_viga_sin_vano_se_rechazan():
    geo = dict(GEO, Z1=GroupFootingGeometry(B_m=4.5, L_m=1.4, h_m=0.6))
    with pytest.raises(ValueError, match="se superponen|vano libre"):
        solve_footing_group(_esquina(True), geo, **KW)


def test_peso_explicito_y_vigas_repetidas_se_rechazan():
    expl = VIGA.model_copy(update={"self_weight_mode": BeamSelfWeightMode.EXPLICITO, "soffit_above_base_m": 0.0})
    base = _esquina(True)
    with pytest.raises(ValueError, match="EXPLÍCITO"):
        FootingGroupLayout(label="g", footings=base.footings, beams=[GroupBeam(label="X", a="Z1", b="Z2", spec=expl)])
    with pytest.raises(ValueError, match="ya hay otra viga"):
        FootingGroupLayout(label="g", footings=base.footings, beams=[GroupBeam(label="X", a="Z1", b="Z2", spec=VIGA),
                                                                     GroupBeam(label="X2", a="Z2", b="Z1", spec=VIGA)])


def test_busqueda_encuentra_un_grupo_que_no_falla():
    r = size_footing_group(_esquina(True), FootingGroupSearch(side_min_m=1.0, h_min_m=0.6), **KW)
    assert r.result is not None, r.stopped_because
    assert all(c.overall_status is not CheckStatus.FAIL for c in r.result.footings.values())


# ------------------------------------------------------------------ API


def _peticion(**cambios):
    def z(label, x, y, P, My=0.0, **k):
        return {"label": label, "shape": "rectangular", "bx_m": 0.40, "by_m": 0.40, "x_m": x, "y_m": y,
                "vertical_bar": '1/2"', "vertical_bar_hooked": True, "hook_type_x": "90", "hook_type_y": "90",
                "top_hook_type_x": "90", "top_hook_type_y": "90",
                "combinations": [{"name": "S1", "type": "SERVICIO", "P_kN": P, "My_kNm": My},
                                 {"name": "U1", "type": "FACTORIZADA", "P_kN": 1.5 * P, "My_kNm": 1.5 * My}], **k}

    base = {
        "label": "esq",
        "footings": [z("Z1", 0.20, 7.80, 150.0, 40.0, edge_x="MIN", edge_y="MAX"), z("Z2", 4.0, 7.80, 260.0),
                     z("Z3", 0.20, 4.0, 240.0)],
        "beams": [{"label": "X", "a": "Z1", "b": "Z2"}, {"label": "Y", "a": "Z1", "b": "Z3"}],
        "beam": {"b_m": 0.25, "h_m": 0.50, "d_m": 0.43, "support_mode": "SIN_APOYO",
                 "self_weight_mode": "DESPRECIADO", "stiffness_declaration": "DECLARADA_POR_PROYECTISTA"},
        "materials": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "soil": {"qadm_kPa": 200.0, "pressure_basis": "BRUTA", "gamma_kNm3": 18.0, "Df_m": 1.2},
        "search": {"side_min_m": 1.0, "h_min_m": 0.6},
    }
    base.update(cambios)
    return base


def test_api_grupo_busca_y_entrega_vigas_en_las_dos_direcciones():
    from fastapi.testclient import TestClient

    from api.server import app

    r = TestClient(app).post("/api/design-footing-group", json=_peticion())
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["searched"] and j["status"] is not None
    assert {b["axis"] for b in j["beams"]} == {"X", "Y"}
    assert {f["label"] for f in j["footings"]} == {"Z1", "Z2", "Z3"}
    assert all(f["status"] != "FAIL" for f in j["footings"])


def test_api_grupo_viga_no_alineada_es_422():
    from fastapi.testclient import TestClient

    from api.server import app

    p = _peticion(beams=[{"label": "D", "a": "Z2", "b": "Z3"}])
    r = TestClient(app).post("/api/design-footing-group", json=p)
    assert r.status_code == 422
    assert "alineados" in r.text


# ------------------------------------------------------------------ E8 y E9


def test_e8_la_viga_toma_la_flexion_de_la_zapata_en_su_direccion():
    from engine.foundation.tied_footing import BEAM_TAKES_FLEXURE_NOTE

    r = solve_footing_group(_esquina(True), GEO, **KW)
    est = {(e.scope, e.id): e for e in r.trace.entries}
    # Z1 tiene viga en X y en Y; Z2 solo en X; Z3 solo en Y.
    for z, dirs in (("Z1", "xy"), ("Z2", "x"), ("Z3", "y")):
        for d in "xy":
            e = est[(z, f"flexure_{d}")]
            if d in dirs:
                assert e.status is CheckStatus.INFO and BEAM_TAKES_FLEXURE_NOTE in e.hypotheses, (z, d)
            else:
                assert e.status is not CheckStatus.INFO and BEAM_TAKES_FLEXURE_NOTE not in e.hypotheses, (z, d)
    # La viga se diseña con lo mayor entre su vano y las caras de sus zapatas en su dirección.
    for b in r.beams:
        v = next(v for v in r.layout.beams if v.label == b.label)
        d = b.axis.lower()
        for k in (v.a, v.b):
            flex = getattr(r.footings[k], f"flexure_{d}")
            assert b.Mu_positive_kNm >= flex.Mu_kNm - 1e-9
        assert est[(f"viga {b.label}", "beam_design_demand")].status is CheckStatus.INFO


def test_e9_sin_deslizamiento_ni_volteo_por_zapata():
    from engine.foundation.tied_footing import LATERAL_RESTRAINT_NOTE

    r = solve_footing_group(_esquina(True), GEO, **KW)
    for e in r.trace.entries:
        if e.id in ("sliding", "overturning_x", "overturning_y"):
            assert e.status is CheckStatus.INFO and LATERAL_RESTRAINT_NOTE in e.hypotheses


def test_tie_footing_solo_quita_los_motivos_de_su_direccion():
    from engine.foundation.tied_footing import tie_footing

    r = solve_footing_group(_esquina(True), GEO, **KW)
    base = r.footings["Z2"]
    motivos = ["Flexión X no cumple.", "Flexión Y no cumple.", "Acero superior X no cumple.",
               "Longitud de desarrollo insuficiente en dirección Y: faltan 12 mm.", "Deslizamiento no cumple.",
               "Volcamiento eje X no cumple.", "Punzonamiento no cumple."]
    atada = tie_footing(base.model_copy(update={"discard_reasons": motivos}), {"x"})
    assert atada.discard_reasons == ["Flexión Y no cumple.",
                                     "Longitud de desarrollo insuficiente en dirección Y: faltan 12 mm.",
                                     "Punzonamiento no cumple."]
