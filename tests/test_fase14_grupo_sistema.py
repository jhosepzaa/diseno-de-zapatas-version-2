"""Grupo de zapatas, segunda entrega (2026-11-15): cargas que no llegan por la columna, vigas que solo cargan, peso
propio EXPLÍCITO, uniones fuera del eje de la columna, límites del lote, despegue solo en servicio, sección de las
vigas buscada y poda.

Evidencia por equivalencia estática (reconstrucción a mano, sin llamar al código que se prueba):
- una carga P a dx del eje de la columna equivale a P y Mx = P·dx en la columna (E.050 art. 28.1);
- una carga sobre una viga llega a sus dos zapatas por la regla de la palanca;
- una viga que solo carga no cambia el reparto entre zapatas: es como no tenerla, más su palanca.
"""
from __future__ import annotations

import pytest

from engine.domain.connected_layout import BeamSelfWeightMode
from engine.foundation.footing_group import (
    FootingGroupLayout,
    FootingGroupSearch,
    GroupBeam,
    GroupExtraLoad,
    GroupFooting,
    GroupFootingGeometry,
    GroupUplift,
    effective_loads,
    group_statics,
    size_footing_group,
    solve_footing_group,
)
from engine.results.status import CheckStatus
from tests.test_fase14_grupo_zapatas import COL, ESQ, GEO, KW, SUELO, VIGA, _cargas, _esquina

HORMIGON = KW["concrete"]


def _corr(layout, geo=GEO):
    return group_statics(layout, geo, soil=SUELO, concrete=HORMIGON)[5]


def _fila(extra=None, vigas=None, cargas_z2=None):
    """Tres zapatas en fila a lo largo de X, centradas; Z1–Z2–Z3."""
    zs = [GroupFooting(label="Z1", column=COL, loads=_cargas(200.0), x_m=0.0, y_m=0.0),
          GroupFooting(label="Z2", column=COL, loads=cargas_z2 or _cargas(260.0), x_m=4.0, y_m=0.0),
          GroupFooting(label="Z3", column=COL, loads=_cargas(220.0), x_m=8.0, y_m=0.0)]
    vs = vigas or [GroupBeam(label="A", a="Z1", b="Z2", spec=VIGA), GroupBeam(label="B", a="Z2", b="Z3", spec=VIGA)]
    return FootingGroupLayout(label="fila", footings=zs, beams=vs, extra_loads=extra or [])


G3 = {k: GroupFootingGeometry(B_m=1.4, L_m=1.4, h_m=0.6) for k in ("Z1", "Z2", "Z3")}


def _iguales(a, b):
    for k in a:
        for ca, cb in zip(a[k].service + a[k].factored, b[k].service + b[k].factored):
            assert ca.P_kN == pytest.approx(cb.P_kN, rel=1e-9, abs=1e-7), k
            assert ca.Mx_kNm == pytest.approx(cb.Mx_kNm, rel=1e-9, abs=1e-7), k
            assert ca.My_kNm == pytest.approx(cb.My_kNm, rel=1e-9, abs=1e-7), k


def test_carga_sobre_la_zapata_equivale_a_P_y_momento_en_la_columna():
    extra = GroupExtraLoad(label="muro", loads=_cargas(60.0, 5.0, -3.0), x_m=4.3, y_m=0.2, footing="Z2")
    con = _corr(_fila([extra]), G3)
    # A mano: P = 260 + 60; Mx = 5 + 60·0,3; My = −3 + 60·0,2 en la columna de Z2.
    sin = _corr(_fila(cargas_z2=_cargas(320.0, 5.0 + 60.0 * 0.3, -3.0 + 60.0 * 0.2)), G3)
    _iguales(con, sin)


def test_carga_sobre_la_viga_llega_por_la_regla_de_la_palanca():
    # A 1 m de Z1 sobre la viga A (L = 4 m): 3/4 a Z1 y 1/4 a Z2. El momento en el plano de la viga corre la
    # resultante: ±M/L. El momento fuera del plano va por mitades.
    extra = GroupExtraLoad(label="apoyo", loads=_cargas(80.0, 12.0, 6.0), x_m=1.0, y_m=0.0, beam="A")
    lay = _fila([extra])
    ef = effective_loads(lay)
    s1, s2 = ef["Z1"].service[0], ef["Z2"].service[0]
    assert s1.P_kN == pytest.approx(200.0 + 80.0 * 0.75 - 12.0 / 4.0)
    assert s2.P_kN == pytest.approx(260.0 + 80.0 * 0.25 + 12.0 / 4.0)
    assert s1.My_kNm == pytest.approx(3.0) and s2.My_kNm == pytest.approx(3.0)
    assert s1.Mx_kNm == pytest.approx(0.0) and ef["Z3"].service[0].P_kN == pytest.approx(220.0)
    # La carga total se conserva.
    assert sum(ef[k].service[0].P_kN for k in ef) == pytest.approx(200 + 260 + 220 + 80)


def test_carga_fuera_de_la_viga_se_rechaza():
    with pytest.raises(ValueError, match="no está sobre la viga"):
        _fila([GroupExtraLoad(label="x", loads=_cargas(10.0), x_m=5.0, y_m=0.0, beam="A")])
    with pytest.raises(ValueError, match="una de las dos"):
        GroupExtraLoad(label="x", loads=_cargas(10.0), x_m=1.0, y_m=0.0)


def test_viga_que_solo_carga_no_ata_las_zapatas():
    """Con B solo de carga, Z3 queda suelta: su carga corregida es la suya (más la palanca de lo que cargue B)."""
    muro = GroupExtraLoad(label="muro", loads=_cargas(100.0), x_m=6.0, y_m=0.0, beam="B", kind="UNIFORME")
    lay = _fila([muro], [GroupBeam(label="A", a="Z1", b="Z2", spec=VIGA),
                         GroupBeam(label="B", a="Z2", b="Z3", spec=VIGA, rigid=False)])
    c = _corr(lay, G3)
    assert c["Z3"].service[0].P_kN == pytest.approx(220.0 + 50.0)
    assert c["Z3"].service[0].Mx_kNm == pytest.approx(0.0, abs=1e-9)
    r = solve_footing_group(lay, G3, **KW)
    b = next(x for x in r.beams if x.label == "B")
    # Sin parrilla ni caras de zapata (E8): solo la flexión local del muro, 1,5·100·4/8.
    assert b.Mu_positive_kNm == pytest.approx(1.5 * 100.0 * 4.0 / 8.0)
    assert b.Vu_kN == pytest.approx(1.5 * 100.0 / 2.0)
    lazos = {e.scope: e for e in r.trace.entries if e.id == "group_footing_ties"}
    assert lazos["Z3"].result_value == 0.0            # sin vigas de conexión: resiste sola
    assert any(e.id == "beam_carried_loads" and e.scope == "viga B" for e in r.trace.entries)


def test_peso_propio_explicito_entra_una_vez_y_se_reparte_por_palanca():
    expl = VIGA.model_copy(update={"self_weight_mode": BeamSelfWeightMode.EXPLICITO, "soffit_above_base_m": 0.0})
    vs = [GroupBeam(label="A", a="Z1", b="Z2", spec=expl), GroupBeam(label="B", a="Z2", b="Z3", spec=expl)]
    con = _corr(_fila(vigas=vs), G3)
    sin = _corr(_fila(), G3)
    # Vano libre 4 − 1,4 = 2,6 m; W = 24·0,25·0,50·2,6 por viga. En servicio entra el peso real.
    W = 24.0 * 0.25 * 0.50 * 2.6
    total = lambda c: sum(c[k].service[0].P_kN for k in c)  # noqa: E731
    assert total(con) - total(sin) == pytest.approx(2 * W)
    r = solve_footing_group(_fila(vigas=vs), G3, **KW)
    e = next(e for e in r.trace.entries if e.id == "beam_self_weight_mode")
    # Modo directo sin factor declarado: NO VERIFICADO (TBD-C13), nunca un factor supuesto.
    assert e.status is CheckStatus.NOT_VERIFIED and e.result_value == pytest.approx(2 * W)
    con_factor = expl.model_copy(update={"self_weight_dead_load_factor": 1.4})
    r2 = solve_footing_group(_fila(vigas=[GroupBeam(label="A", a="Z1", b="Z2", spec=con_factor),
                                         GroupBeam(label="B", a="Z2", b="Z3", spec=con_factor)]), G3, **KW)
    assert next(e for e in r2.trace.entries if e.id == "beam_self_weight_mode").status is CheckStatus.INFO


def test_union_fuera_del_eje_de_la_columna():
    """Una zapata bajo muro (pieza larga en Y) recibe la viga en su extremo, no en su centro."""
    muro = GroupFooting(label="M", column=COL.model_copy(update={"bx_m": 0.25, "by_m": 2.5}), loads=_cargas(300.0),
                        x_m=0.0, y_m=0.0, beam_takes_flexure=False)
    z = GroupFooting(label="Z", column=COL, loads=_cargas(200.0), x_m=4.0, y_m=1.125)
    lay = FootingGroupLayout(label="p", footings=[muro, z],
                             beams=[GroupBeam(label="V", a="M", b="Z", spec=VIGA, joint_a=(0.0, 1.125))])
    geo = {"M": GroupFootingGeometry(B_m=1.4, L_m=3.2, h_m=0.6), "Z": GroupFootingGeometry(B_m=1.4, L_m=1.4, h_m=0.6)}
    r = solve_footing_group(lay, geo, **KW)
    v = r.beams[0]
    assert v.axis == "X" and v.clear_span_m == pytest.approx(4.0 - 0.125 - 0.20)
    # La pieza conserva su flexión en las dos direcciones (E8 no aplica): ninguna entrada reclasificada por la viga.
    from engine.foundation.tied_footing import BEAM_TAKES_FLEXURE_NOTE
    assert not any(BEAM_TAKES_FLEXURE_NOTE in e.hypotheses for e in r.trace.entries if e.scope == "M" and e.id.startswith("flexure"))
    with pytest.raises(ValueError, match="no están alineados"):
        FootingGroupLayout(label="p", footings=[muro, z], beams=[GroupBeam(label="V", a="M", b="Z", spec=VIGA)])


def test_despegue_en_resistencia_solo_rechaza_si_se_exige_en_todas():
    def cargas(P, Mx_u):
        from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
        return LoadCaseSet(
            service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P)],
            factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=0.9 * P, Mx_kNm=Mx_u)])
    zs = [GroupFooting(label="Z1", column=COL, loads=cargas(200.0, 900.0), x_m=0.0, y_m=0.0),
          GroupFooting(label="Z2", column=COL, loads=cargas(200.0, 0.0), x_m=4.0, y_m=0.0)]
    geo = {k: GroupFootingGeometry(B_m=1.4, L_m=1.4, h_m=0.6) for k in ("Z1", "Z2")}
    estricto = FootingGroupLayout(label="d", footings=zs, beams=[GroupBeam(label="V", a="Z1", b="Z2", spec=VIGA)])
    with pytest.raises(GroupUplift) as exc:
        group_statics(estricto, geo, soil=SUELO, concrete=HORMIGON)
    assert "U1" in str(exc.value) and exc.value.detail
    servicio = estricto.model_copy(update={"uplift_rejection": "SERVICIO"})
    soluciones = group_statics(servicio, geo, soil=SUELO, concrete=HORMIGON)[3]
    assert min(soluciones["U1"].min_pressure_kPa(k) for k in geo) < 0.0      # despega y no se rechaza
    r = solve_footing_group(servicio, geo, **KW)
    e = next(e for e in r.trace.entries if e.id == "grid_pressure")
    assert e.status is CheckStatus.WARNING                                     # nunca PASS con presión negativa


def test_limites_del_lote_son_conflicto_de_geometria():
    from engine.foundation.footing_group import geometry_conflicts
    lay = _fila().model_copy(update={"site_limits": (-0.6, 9.0, -0.7, 0.7)})
    assert any("sale del lote" in m for m in geometry_conflicts(lay, G3))          # Z1 llega a x = −0,7
    assert not geometry_conflicts(_fila().model_copy(update={"site_limits": (-0.7, 8.7, -0.7, 0.7)}), G3)


def test_la_busqueda_hace_crecer_la_viga_que_falla_y_la_poda_no_deja_nada_fallando():
    debil = VIGA.model_copy(update={"b_m": 0.25, "h_m": 0.30, "d_m": 0.23})
    lay = _esquina(True)
    lay = lay.model_copy(update={"beams": [b.model_copy(update={"spec": debil}) for b in lay.beams]})
    fija = size_footing_group(lay, FootingGroupSearch(side_min_m=1.0, h_min_m=0.6), **KW)
    assert any(b.design.status is CheckStatus.FAIL for b in fija.result.beams)       # sección dato: se queda como está
    busca = size_footing_group(lay, FootingGroupSearch(side_min_m=1.0, h_min_m=0.6, grow_beams=True, prune=True,
                                                       beam_h_min_m=0.30), **KW)
    assert busca.result is not None, busca.stopped_because
    assert all(b.design.status is not CheckStatus.FAIL for b in busca.result.beams)
    assert all(c.overall_status is not CheckStatus.FAIL for c in busca.result.footings.values())
    assert any(v.spec.h_m > 0.30 for v in busca.result.layout.beams)
    assert "poda" in busca.history[-1][1]


def test_zapata_atada_no_transfiere_por_punzonamiento_el_momento_que_toma_la_viga():
    """La carga corregida trae el momento que entregan las vigas; la losa transfiere solo el de la dirección sin viga."""
    from engine.foundation.tied_footing import tied_parameters
    p = tied_parameters(_cargas(100.0, 7.0, -2.0))
    assert p["weight_keeps_contact"] is True
    assert p["punching_transfer_moments"] == {"U1": (pytest.approx(10.5), pytest.approx(-3.0))}
    # Con viga en X, el momento en X lo toma la viga (E8): la losa transfiere solo el de la dirección libre.
    assert tied_parameters(_cargas(100.0, 7.0, -2.0), {"x"})["punching_transfer_moments"] == {"U1": (0.0, pytest.approx(-3.0))}
    # La zapata bajo muro no cede su flexión a la viga: transfiere el momento corregido entero (sin sustitución).
    assert "punching_transfer_moments" not in tied_parameters(_cargas(100.0, 7.0, -2.0), {"x"}, takes_flexure=False)


def test_l9_declarado_cubre_la_combinacion_de_contrapeso():
    """Columna en tracción resuelta como contrapeso (E6): sin declarar, punzonamiento NO VERIFICADO; declarado, INFO."""
    from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
    from engine.foundation.depth_solver import evaluate_candidate

    cargas = LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=150.0)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=210.0),
                  LoadCombination(name="U2", type=LoadCombinationType.FACTORIZADA, P_kN=-20.0,
                                  includes_seismic_loads=True)])
    kw = dict(KW, depth_params=KW["depth_params"].model_copy(update={"self_weight_dead_load_factor": 0.9}))

    def punz(declarada):
        col = COL.model_copy(update={"tension_punching_declared": declarada})
        c = evaluate_candidate(B_m=1.6, L_m=1.6, h_m=0.6, column=col, load_case_set=cargas, **kw)
        return next(e for e in c.trace.entries if e.id == "punching"), c

    sin, c = punz(False)
    assert sin.status is CheckStatus.NOT_VERIFIED
    assert next(e for e in c.trace.entries if e.id == "design_field").status is CheckStatus.PASS   # el peso equilibra
    con, _ = punz(True)
    assert con.status in (CheckStatus.PASS, CheckStatus.INFO)      # INFO = PASS en severidad; gobierna U1
