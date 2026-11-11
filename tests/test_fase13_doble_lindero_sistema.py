"""Fase 13, paso 5: dos corridas unidas por vigas (L2 A, L3 A, L4 A y L5 A, 2026-11-08).

Las referencias se escriben a mano, sin llamar al código que se prueba.
"""
import math

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.domain.column import Column
from engine.domain.column_placement import ColumnPlacement
from engine.domain.combined_layout import ColumnOnFooting, CombinedFootingLayout
from engine.domain.connected_layout import (
    BeamSelfWeightMode,
    BeamSupportMode,
    ConnectingBeamSpec,
    StiffnessDeclaration,
)
from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
from engine.domain.materials import MaterialConcrete, MaterialSteel
from engine.domain.soil import PressureBasis, SoilProfile
from engine.foundation.double_edge import (
    FAR_LINE_LENGTH_STEP_M,
    extended_far_end,
    far_end_extension_m,
    BeamTie,
    LineSide,
    _nodo_de_viga,
    solve_beam_tie,
    solve_double_edge,
    torsion_threshold_kNm,
    tramo_loads,
    tributary_tramos,
)
from engine.foundation.strip_footing import StripDeclaration, wall_side_development_entry
from engine.reinforcement.face_reinforcement import TopCoverDeclaration, select_face_rebar
from engine.results.status import CheckStatus
from engine.soil.contact_pressure import KernCheckModel

LARGO = 12.0
GAMMA = 20.0
DF = 1.70
SUELO = SoilProfile(qadm_kPa=245.0, pressure_basis=PressureBasis.BRUTA, gamma_kNm3=GAMMA, Df_m=DF, source_notes="prueba")
CONCRETO = MaterialConcrete(fc_MPa=21.0, unit_weight_kNm3=GAMMA)
ACERO = MaterialSteel(fy_MPa=420.0)
COL = Column(shape="rectangular", bx_m=0.40, by_m=0.25, vertical_bar='5/8"', vertical_bar_hooked=True)
NUDO = Column(shape="cuadrada", bx_m=0.0, by_m=0.0, element_type="APOYO_SIN_SECCION")
EJES = (3.0, 9.0)
NUDOS = (1.0, 5.0, 7.0, 11.0)
A_COL, A_MURO = 0.20, 0.075


def _cargas(P, Mx=0.0):
    return LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=P, Mx_kNm=Mx)],
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=1.4 * P, Mx_kNm=1.4 * Mx)],
    )


def _corrida(et, B, P_col, P_muro, signo, Mx=0.0):
    """signo = −1: lindero hacia −X; +1: hacia +X. Los desplazamientos, desde el centro de la corrida."""
    t_col, t_muro = signo * (B / 2.0 - A_COL), signo * (B / 2.0 - A_MURO)
    elementos = [
        ColumnOnFooting(
            label=f"{et}{i + 1}", placement=ColumnPlacement(column=COL, offset_x_m=t_col, offset_y_m=y - LARGO / 2.0),
            loads=_cargas(P_col, Mx),
        )
        for i, y in enumerate(EJES)
    ] + [
        ColumnOnFooting(
            label=f"N{et}{i + 1}", placement=ColumnPlacement(column=NUDO, offset_x_m=t_muro, offset_y_m=y - LARGO / 2.0),
            loads=_cargas(P_muro),
        )
        for i, y in enumerate(NUDOS)
    ]
    return CombinedFootingLayout(B_m=B, L_m=LARGO, columns=elementos)


def _lado(et, B, P_col, P_muro, signo, h=0.80, **kw):
    decl = dict(wall_label=et, wall_thickness_m=0.15, rigid_body="CUERPO_RIGIDO", wall_vertical_bar="SIN_REFUERZO")
    decl.update(kw)
    return LineSide(
        label=et, strip=StripDeclaration(**decl), layout=_corrida(et, B, P_col, P_muro, signo), h_m=h,
        edge="X_MIN" if signo < 0 else "X_MAX",
    )


def _vigas():
    return [
        BeamTie(
            label=str(i + 1), column_a=f"A{i + 1}", column_b=f"E{i + 1}", axis_distance_m=6.90,
            beam=ConnectingBeamSpec(
                b_m=0.35, h_m=0.70, d_m=0.62, support_mode=BeamSupportMode.SIN_APOYO,
                self_weight_mode=BeamSelfWeightMode.DESPRECIADO,
                stiffness_declaration=StiffnessDeclaration.DECLARADA_POR_PROYECTISTA,
            ),
        )
        for i in range(2)
    ]


def _sistema(a, b, **kw):
    return solve_double_edge(
        a, b, _vigas(), soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(),
        contact_model=KernCheckModel(), top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"), **kw,
    )


# --- Viga hasta una zapata concéntrica (ejes 1 y 2) -----------------------------------------------

def _vigas_con_lejana():
    from engine.foundation.double_edge import FarFooting

    viga = _vigas()[0].beam
    lejana = FarFooting(
        label="Z7", column=Column(shape="rectangular", bx_m=0.30, by_m=0.25, vertical_bar='5/8"', vertical_bar_hooked=True),
        loads=_cargas(200.0), B_m=1.5, L_m=1.5, h_m=0.60,
    )
    return [
        BeamTie(label="1", column_a="A1", far_footing=lejana, axis_distance_m=2.65, beam=viga),
        BeamTie(label="2", column_a="A2", column_b="E2", axis_distance_m=6.90, beam=viga),
        BeamTie(label="3", column_b="E1", far_footing=lejana.model_copy(update={"label": "Z8"}), axis_distance_m=2.65, beam=viga),
    ]


def test_una_viga_nombra_sus_dos_extremos():
    viga = _vigas()[0].beam
    with pytest.raises(ValueError, match="una columna de cada corrida"):
        BeamTie(label="1", column_a="A1", axis_distance_m=6.9, beam=viga)
    with pytest.raises(ValueError, match="una sola columna"):
        BeamTie(label="1", column_a="A1", column_b="E1", far_footing=_vigas_con_lejana()[0].far_footing,
                axis_distance_m=6.9, beam=viga)


def test_la_viga_hasta_una_zapata_concentrica_reparte_con_la_recta_escrita_a_mano():
    r = solve_double_edge(
        _lado("A", 1.0, 200.0, 30.0, -1.0), _lado("E", 1.0, 200.0, 30.0, +1.0), _vigas_con_lejana(),
        soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
    )
    assert set(r.far_footings) == {"Z7", "Z8"}
    z = r.far_footings["Z7"]
    # A a mano: tramo de 6 m × 1,0 m con la columna a 0,20 m y 2 nudos a 0,075 m; zapata de 1,5 × 1,5 m.
    A1, A2 = 6.0, 2.25
    x1, x2 = 0.5, A_COL + 2.65
    W1, W2 = A1 * DF * GAMMA, A2 * DF * GAMMA
    xc = (A1 * x1 + A2 * x2) / (A1 + A2)
    I = 6.0 / 12.0 + 1.5 * 1.5**3 / 12.0 + A1 * (x1 - xc) ** 2 + A2 * (x2 - xc) ** 2
    P1, P2 = 260.0, 200.0
    Pt = P1 + P2 + W1 + W2
    momento = 200.0 * A_COL + 60.0 * A_MURO + P2 * x2 + W1 * x1 + W2 * x2
    p = lambda s: Pt / (A1 + A2) + (momento - Pt * xc) / I * (s - xc)
    R2 = 1.5 * 1.5 * (p(x2 - 0.75) + p(x2 + 0.75)) / 2.0
    # La zapata lleva la carga corregida de servicio más su peso: su presión media es R2 / área.
    assert z.contact_pressure.qavg_kPa == pytest.approx(R2 / A2, rel=1e-9)
    assert any(e.scope == "zapata_Z7" for e in r.trace.entries)


def test_una_corrida_sin_vigas_se_rechaza():
    viga = _vigas()[0].beam
    lejana = _vigas_con_lejana()[0].far_footing
    with pytest.raises(ValueError, match="Ninguna viga llega a la corrida E"):
        solve_double_edge(
            _lado("A", 1.0, 200.0, 30.0, -1.0), _lado("E", 1.0, 200.0, 30.0, +1.0),
            [BeamTie(label="1", column_a="A1", far_footing=lejana, axis_distance_m=2.65, beam=viga)],
            soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
            top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
        )


# --- Tramos tributarios --------------------------------------------------------------------------

def test_los_tramos_parten_la_corrida_por_los_puntos_medios():
    tramos = tributary_tramos(_corrida("A", 1.2, 200.0, 30.0, -1.0), ["A1", "A2"])
    assert [(t.start_m, t.end_m) for t in tramos] == [(0.0, 6.0), (6.0, 12.0)]
    assert [sorted(c.label for c in t.members) for t in tramos] == [
        ["A1", "NA1", "NA2"], ["A2", "NA3", "NA4"],
    ]


def _con_nudo_en_el_corte():
    lay = _corrida("A", 1.2, 200.0, 30.0, -1.0)
    medio = ColumnOnFooting(
        label="NM", placement=ColumnPlacement(column=NUDO, offset_x_m=-(0.6 - A_MURO), offset_y_m=0.0),
        loads=_cargas(80.0),
    )
    return lay.model_copy(update={"columns": list(lay.columns) + [medio]})


def test_un_elemento_en_el_punto_medio_se_reparte_por_mitades():
    lay = _con_nudo_en_el_corte()
    t1, t2 = tributary_tramos(lay, ["A1", "A2"])
    k1, k2 = tramo_loads(lay, t1, "X").service[0], tramo_loads(lay, t2, "X").service[0]
    assert k1.P_kN == pytest.approx(200.0 + 2 * 30.0 + 40.0, rel=1e-12)
    assert k2.P_kN == pytest.approx(200.0 + 2 * 30.0 + 40.0, rel=1e-12)
    assert k1.P_kN + k2.P_kN == pytest.approx(sum(c.loads.service[0].P_kN for c in lay.columns), rel=1e-12)


def test_cada_elemento_se_reparte_entero_entre_los_tramos():
    lay = _con_nudo_en_el_corte()
    tramos = tributary_tramos(lay, ["A1", "A2"])
    for c in lay.columns:
        assert sum(t.share_of(c) for t in tramos) == pytest.approx(1.0, abs=1e-12)


def test_una_viga_que_nombra_otra_columna_se_rechaza():
    with pytest.raises(ValueError, match="no están en la corrida"):
        tributary_tramos(_corrida("A", 1.2, 200.0, 30.0, -1.0), ["A1", "A9"])


def test_la_carga_del_tramo_se_reduce_al_eje_de_su_columna():
    B = 1.2
    lay = _corrida("A", B, 200.0, 30.0, -1.0)
    t = tributary_tramos(lay, ["A1", "A2"])[0]
    k = tramo_loads(lay, t, "X").service[0]
    assert k.P_kN == pytest.approx(200.0 + 2 * 30.0, rel=1e-12)
    # Hacia el lindero: el muro está a 0,075 m y la columna a 0,20 m.
    assert k.Mx_kNm == pytest.approx(2 * 30.0 * (A_COL - A_MURO) * -1.0 * -1.0 * -1.0, rel=1e-12)


def _corrida_con_vuelco(et, B, signo, S_ext):
    """Las cargas de sus elementos, con ±S en los dos extremos: el vuelco del muro en su plano."""
    lay = _corrida(et, B, 200.0, 30.0, signo)
    columnas = []
    for c in lay.columns:
        ds = {f"{et}1": -S_ext, f"{et}2": +S_ext}.get(c.label, 0.0)
        columnas.append(c.model_copy(update={"loads": _cargas(c.loads.service[0].P_kN + ds)}))
    return lay.model_copy(update={"columns": columnas})


def test_la_carga_del_eje_es_la_reaccion_de_la_corrida_con_contacto_total():
    """A mano: P + W = 2·260 + W, e = S·6/(P + W) desde el centro, q(s) lineal a lo largo."""
    B, S_ext = 1.0, 30.0
    lay = _corrida_con_vuelco("A", B, -1.0, S_ext)
    t1, t2 = tributary_tramos(lay, ["A1", "A2"])
    W = B * LARGO * DF * GAMMA
    P = 2 * 260.0
    Pt = P + W
    M = S_ext * (EJES[1] - EJES[0])  # par de ±S, separado 6 m
    q = lambda s: Pt / (B * LARGO) + M * s / (B * LARGO**3 / 12.0)
    R1 = B * 6.0 * (q(-6.0) + q(0.0)) / 2.0
    k1, k2 = tramo_loads(lay, t1, "X", W).service[0], tramo_loads(lay, t2, "X", W).service[0]
    assert k1.P_kN == pytest.approx(R1 - W / 2.0, rel=1e-9)
    assert k1.P_kN + k2.P_kN == pytest.approx(P, rel=1e-9)
    assert k1.P_kN == pytest.approx(260.0 - M / 6.0 * 0.75, rel=1e-9)


def test_el_momento_sobre_el_eje_de_la_corrida_sigue_siendo_el_de_sus_cargas():
    B, S_ext = 1.0, 30.0
    lay = _corrida_con_vuelco("A", B, -1.0, S_ext)
    t1 = tributary_tramos(lay, ["A1", "A2"])[0]
    W = B * LARGO * DF * GAMMA
    k = tramo_loads(lay, t1, "X", W).service[0]
    t_col, t_muro = -(B / 2.0 - A_COL), -(B / 2.0 - A_MURO)
    propio = (200.0 - S_ext) * t_col + 2 * 30.0 * t_muro
    assert k.Mx_kNm + k.P_kN * t_col == pytest.approx(propio, rel=1e-9)


def test_con_despegue_a_lo_largo_la_reaccion_es_la_del_bloque_triangular():
    """e > L/6: q(s) triangular de longitud 3·(L/2 − e), y el tramo levantado solo devuelve su parte."""
    B, S_ext = 1.0, 350.0
    lay = _corrida_con_vuelco("A", B, -1.0, S_ext)
    t1, t2 = tributary_tramos(lay, ["A1", "A2"])
    W = B * LARGO * DF * GAMMA
    Pt = 2 * 260.0 + W
    M = S_ext * 6.0
    e = M / Pt
    assert e > LARGO / 6.0, "El caso existe para que despegue"
    a = 3.0 * (LARGO / 2.0 - e)
    q_max = 2.0 * Pt / (a * B)
    # Tramo 2, de s = 0 al extremo cargado: la cuña va de s = 6 − a a s = 6.
    q_en_0 = q_max * (a - 6.0) / a if a > 6.0 else 0.0
    R2 = B * (q_max + q_en_0) / 2.0 * min(a, 6.0)
    k2 = tramo_loads(lay, t2, "X", W).service[0]
    assert k2.P_kN == pytest.approx(R2 - W / 2.0, rel=1e-9)
    k1 = tramo_loads(lay, t1, "X", W).service[0]
    assert k1.P_kN + k2.P_kN == pytest.approx(2 * 260.0, rel=1e-9)


def test_la_diferencia_va_en_su_propia_componente():
    """Con composición: no es de ningún caso, y por eso ni estabiliza ni se reduce con el sismo."""
    from engine.domain.loads import ComponentAction, LoadComposition

    B = 1.0
    lay = _corrida_con_vuelco("A", B, -1.0, 30.0)
    columnas = []
    for c in lay.columns:
        def con(k):
            return k.model_copy(update={"composition": LoadComposition(components=[ComponentAction(
                case_name="CM", kind="CM", factor=1.0, P_kN=k.P_kN, Mx_kNm=k.Mx_kNm, My_kNm=k.My_kNm, Hx_kN=0.0, Hy_kN=0.0,
            )], dead_load_factor=1.0)})
        columnas.append(c.model_copy(update={"loads": LoadCaseSet(
            service=[con(k) for k in c.loads.service], factored=[con(k) for k in c.loads.factored],
        )}))
    lay = lay.model_copy(update={"columns": columnas})
    t1 = tributary_tramos(lay, ["A1", "A2"])[0]
    k = tramo_loads(lay, t1, "X", B * LARGO * DF * GAMMA).service[0]
    assert sum(c.P_kN for c in k.composition.components) == pytest.approx(k.P_kN, rel=1e-12)
    assert k.composition.total("P_kN", {"CM"}) == pytest.approx(200.0 - 30.0 + 60.0, rel=1e-12)
    reparto = [c for c in k.composition.components if c.kind == "REPARTO"]
    assert len(reparto) == 1 and reparto[0].P_kN == pytest.approx(30.0 * 0.25, rel=1e-9)


# --- Lo que la viga entrega a la corrida ----------------------------------------------------------

def test_con_todo_simetrico_la_viga_restituye_el_momento_y_no_reparte_carga():
    """ΔP = 0. La excentricidad de la resultante de la corrida en X queda en cero."""
    B = 1.2
    a, b = _lado("A", B, 200.0, 30.0, -1.0), _lado("E", B, 200.0, 30.0, +1.0)
    tie = _vigas()[0]
    ta, tb = tributary_tramos(a.layout, ["A1", "A2"])[0], tributary_tramos(b.layout, ["E1", "E2"])[0]
    r = solve_beam_tie(tie, a, b, ta, tb, soil=SUELO, concrete=CONCRETO, steel=ACERO)
    nodo = _nodo_de_viga(a, tie, ta, r.corrected.exterior, r.input_a, "X")
    k = nodo.loads.service[0]
    assert k.P_kN == pytest.approx(0.0, abs=1e-9)
    # Momento de las cargas propias del tramo sobre el centro de la corrida:
    t_col, t_muro = -(B / 2 - A_COL), -(B / 2 - A_MURO)
    propio = 200.0 * t_col + 2 * 30.0 * t_muro
    assert k.Mx_kNm + k.P_kN * t_col == pytest.approx(-propio, rel=1e-9)


def test_el_reparto_con_tramos_coincide_con_la_recta_escrita_a_mano():
    B1, B2, h1, h2 = 1.2, 0.8, 0.8, 0.8
    a, b = _lado("A", B1, 200.0, 30.0, -1.0, h=h1), _lado("E", B2, 120.0, 30.0, +1.0, h=h2)
    tie = _vigas()[0]
    ta, tb = tributary_tramos(a.layout, ["A1", "A2"])[0], tributary_tramos(b.layout, ["E1", "E2"])[0]
    r = solve_beam_tie(tie, a, b, ta, tb, soil=SUELO, concrete=CONCRETO, steel=ACERO)
    d = r.corrected.distributions[0]
    # Dos huellas de 6 m de largo; columna a 0,20 m de cada lindero; el muro a 0,075 m.
    St = A_COL + 6.90 + A_COL
    A1, A2 = B1 * 6.0, B2 * 6.0
    x1, x2 = B1 / 2.0, St - B2 / 2.0
    W1, W2 = A1 * DF * GAMMA, A2 * DF * GAMMA
    xc = (A1 * x1 + A2 * x2) / (A1 + A2)
    I = 6.0 * (B1**3 + B2**3) / 12.0 + A1 * (x1 - xc) ** 2 + A2 * (x2 - xc) ** 2
    P1, P2 = 260.0, 180.0
    Pt = P1 + P2 + W1 + W2
    momento = 200.0 * A_COL + 60.0 * A_MURO + 120.0 * (St - A_COL) + 60.0 * (St - A_MURO) + W1 * x1 + W2 * x2
    p = lambda s: Pt / (A1 + A2) + (momento - Pt * xc) / I * (s - xc)
    R1 = 6.0 * B1 * (p(0.0) + p(B1)) / 2.0
    assert d.R_ext_kN == pytest.approx(R1, rel=1e-9)
    assert d.P_ext_corrected_kN == pytest.approx(R1 - W1, rel=1e-9)
    assert d.P_ext_corrected_kN + d.P_int_corrected_kN == pytest.approx(P1 + P2, rel=1e-12)


def test_lo_que_entrega_la_viga_no_resta_carga_estabilizante_por_haber_negado_un_caso():
    """Defecto del 2026-11-08: el nodo guardaba cada caso del tramo negado aparte, y E.020 art. 20.1 lee
    un aporte no muerto negativo como carga que resta. Con todo simétrico, el neto por caso es cero."""
    from engine.domain.loads import ComponentAction, LoadComposition
    from engine.soil.stability import stabilizing_axial_kN

    def con_casos(lado):
        columnas = []
        for c in lado.layout.columns:
            def k(x):
                P_cm = 0.7 * x.P_kN
                comp = [
                    ComponentAction(case_name="CM", kind="CM", factor=1.0, P_kN=P_cm, Mx_kNm=0.7 * x.Mx_kNm, My_kNm=0.0, Hx_kN=0.0, Hy_kN=0.0),
                    ComponentAction(case_name="CV", kind="CV", factor=1.0, P_kN=x.P_kN - P_cm, Mx_kNm=0.3 * x.Mx_kNm, My_kNm=0.0, Hx_kN=0.0, Hy_kN=0.0),
                ]
                return x.model_copy(update={"composition": LoadComposition(components=comp, dead_load_factor=1.0)})
            columnas.append(c.model_copy(update={"loads": LoadCaseSet(
                service=[k(x) for x in c.loads.service], factored=[k(x) for x in c.loads.factored],
            )}))
        return lado.model_copy(update={"layout": lado.layout.model_copy(update={"columns": columnas})})

    B = 1.0
    a, b = con_casos(_lado("A", B, 200.0, 30.0, -1.0)), con_casos(_lado("E", B, 200.0, 30.0, +1.0))
    tie = _vigas()[0]
    ta, tb = tributary_tramos(a.layout, ["A1", "A2"])[0], tributary_tramos(b.layout, ["E1", "E2"])[0]
    r = solve_beam_tie(tie, a, b, ta, tb, soil=SUELO, concrete=CONCRETO, steel=ACERO)
    nodo = _nodo_de_viga(a, tie, ta, r.corrected.exterior, r.input_a, "X")
    n, exacta = stabilizing_axial_kN(nodo.loads.service[0], 0.0)
    assert exacta and n == pytest.approx(0.0, abs=1e-6)


def test_la_carga_de_la_viga_no_punzona_ni_cuenta_como_nudo_del_muro():
    r = _sistema(_lado("A", 1.2, 200.0, 30.0, -1.0), _lado("E", 1.2, 200.0, 30.0, +1.0))
    ids = {e.id for e in r.line_a.trace.entries}
    assert "punching_A1" in ids and not any(i.startswith("punching_viga") for i in ids)
    assert not any("viga" in i for i in ids)


def test_el_resultado_trae_el_sistema_de_cada_eje_y_la_viga():
    r = _sistema(_lado("A", 1.2, 200.0, 30.0, -1.0), _lado("E", 1.2, 200.0, 30.0, +1.0))
    alcances = {e.scope for e in r.trace.entries}
    assert {"eje_1", "eje_2", "viga_1", "viga_2"} <= alcances
    assert r.beam_labels == ["1", "2"]
    assert r.beam_clear_spans_m[0] == pytest.approx(A_COL + 6.90 + A_COL - 2 * 1.2, rel=1e-12)
    assert all(e.hypotheses for e in r.trace.entries)


def test_lindero_igual_o_sin_vigas_se_rechaza():
    a = _lado("A", 1.2, 200.0, 30.0, -1.0)
    with pytest.raises(ValueError, match="linderos opuestos"):
        _sistema(a, a)
    with pytest.raises(ValueError, match="sin vigas"):
        solve_double_edge(
            a, _lado("E", 1.2, 200.0, 30.0, +1.0), [], soil=SUELO, concrete=CONCRETO, steel=ACERO,
            code=E060ConcreteCode(), contact_model=KernCheckModel(),
            top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
        )


# --- Búsqueda de la zapata concéntrica -------------------------------------------------------------

def test_los_candidatos_van_de_menor_a_mayor_volumen():
    from engine.foundation.double_edge import FarFootingSearch

    c = FarFootingSearch(side_min_m=1.0, side_max_m=1.4, side_step_m=0.2, h_min_m=0.5, h_max_m=0.6, h_step_m=0.1).candidates()
    volumenes = [s * s * h for s, h in c]
    assert volumenes == sorted(volumenes) and len(c) == 6


def _vigas_sin_dimensiones():
    return [
        v if v.far_footing is None else v.model_copy(update={"far_footing": v.far_footing.model_copy(
            update={"B_m": None, "L_m": None, "h_m": None})})
        for v in _vigas_con_lejana()
    ]


def _sistema_buscado(**kw):
    return solve_double_edge(
        _lado("A", 1.0, 200.0, 30.0, -1.0), _lado("E", 1.0, 200.0, 30.0, +1.0), _vigas_sin_dimensiones(),
        soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"), **kw,
    )


def test_sin_dimensiones_toma_la_menor_viable_y_la_guarda():
    from engine.foundation.double_edge import FarFootingSearch

    busqueda = FarFootingSearch()
    cache: dict = {}
    r = _sistema_buscado(far_search=busqueda, far_cache=cache)
    z = r.far_footings["Z7"]
    assert z.B_m == z.L_m and not z.overall_status.discards
    # Ninguna de menor volumen era viable: la primera del orden que pasa es esta.
    assert (z.B_m, z.h_m) == cache[("1", 1.0, 0.80)]
    assert (z.B_m, z.h_m) in busqueda.candidates()
    # La guardada se reutiliza: con la caché rellena no se vuelve a buscar y da lo mismo.
    otra = _sistema_buscado(far_search=busqueda, far_cache=cache)
    assert otra.far_footings["Z7"].B_m == z.B_m


def test_guardar_las_vigas_no_cambia_el_resultado():
    from engine.foundation.double_edge import FarFootingSearch

    busqueda = FarFootingSearch()
    sin = _sistema_buscado(far_search=busqueda)
    cache: dict = {}
    con = _sistema_buscado(far_search=busqueda, far_cache=cache)
    otra = _sistema_buscado(far_search=busqueda, far_cache=cache)
    for r in (con, otra):
        assert [v.Mu_negative_kNm for v in r.beams] == [v.Mu_negative_kNm for v in sin.beams]
        assert r.overall_status == sin.overall_status
        assert r.far_footings["Z7"].B_m == sin.far_footings["Z7"].B_m
    assert any(isinstance(k, tuple) and k[0] == "viga" for k in cache)


def test_sin_dimensiones_ni_rango_se_rechaza():
    with pytest.raises(ValueError, match="no hay rango de búsqueda"):
        _sistema_buscado()


def test_declarar_solo_una_parte_de_las_dimensiones_se_rechaza():
    v = _vigas_con_lejana()[0]
    with pytest.raises(ValueError, match="las tres dimensiones"):
        BeamTie(label="1", column_a="A1", axis_distance_m=2.65, beam=v.beam,
                far_footing=v.far_footing.model_copy(update={"h_m": None}))


# --- Cruces de la viga (L8) -----------------------------------------------------------------------

def _viga_con(*cruces):
    from engine.foundation.double_edge import BeamCrossing

    return _vigas()[0].model_copy(update={"crossings": [BeamCrossing(**c) for c in cruces]})


def test_un_elemento_sobre_el_eje_de_la_viga_cruza():
    from engine.foundation.double_edge import beam_crossing_entry

    e = beam_crossing_entry(_viga_con(dict(label="71", s_m=3.30, size_along_m=0.30, size_across_m=0.25)))
    assert e.status is CheckStatus.NOT_VERIFIED and e.open_tbd is None and e.result_value == 1.0
    assert "71" in e.equation_substituted


def test_lo_que_queda_al_lado_no_cruza_y_tocar_tampoco():
    from engine.foundation.double_edge import beam_crossing_entry

    # La viga mide 0,35 m: (0,35 + 0,25)/2 = 0,30 m. A esa distancia se tocan y no se cruzan.
    e = beam_crossing_entry(_viga_con(dict(label="X", s_m=3.3, t_m=0.30, size_along_m=0.3, size_across_m=0.25)))
    assert e.status is CheckStatus.INFO and e.result_value == 0.0
    e = beam_crossing_entry(_viga_con(dict(label="X", s_m=3.3, t_m=0.29, size_along_m=0.3, size_across_m=0.25)))
    assert e.status is CheckStatus.NOT_VERIFIED


def test_fuera_del_tramo_entre_ejes_no_cruza():
    from engine.foundation.double_edge import beam_crossing_entry

    e = beam_crossing_entry(_viga_con(dict(label="X", s_m=8.0, size_along_m=0.3, size_across_m=0.25)))
    assert e.status is CheckStatus.INFO


def test_sin_elementos_declarados_lo_dice():
    from engine.foundation.double_edge import beam_crossing_entry

    e = beam_crossing_entry(_vigas()[0])
    assert e.status is CheckStatus.INFO and any("no declara" in h for h in e.hypotheses)


def test_el_cruce_deja_el_sistema_no_verificado_sin_cambiar_la_estatica():
    a, b = _lado("A", 1.0, 200.0, 30.0, -1.0), _lado("E", 1.0, 200.0, 30.0, +1.0)
    sin = _sistema(a, b)
    vigas = _vigas()
    from engine.foundation.double_edge import BeamCrossing

    vigas[0] = vigas[0].model_copy(update={"crossings": [BeamCrossing(label="71", s_m=3.3, size_along_m=0.3, size_across_m=0.25)]})
    con = solve_double_edge(
        a, b, vigas, soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(),
        contact_model=KernCheckModel(), top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
    )
    assert any(e.id == "beam_crossing" and e.status is CheckStatus.NOT_VERIFIED for e in con.trace.entries)
    assert con.beams[0].Mu_negative_kNm == sin.beams[0].Mu_negative_kNm
    assert con.line_a.overall_status == sin.line_a.overall_status


# --- Torsión (L3 A) -------------------------------------------------------------------------------

def test_el_umbral_es_la_ecuacion_11_19():
    # 0,85·0,083·√21·(0,96²/4,0)·1000
    assert torsion_threshold_kNm(1.2, 0.8, 21.0, 0.85) == pytest.approx(
        0.85 * 0.083 * math.sqrt(21.0) * 0.96**2 / 4.0 * 1000.0, rel=1e-12
    )


def test_la_raiz_de_fc_se_limita_a_8_3_mpa():
    assert torsion_threshold_kNm(1.0, 1.0, 100.0, 1.0) == pytest.approx(0.083 * 8.3 * 1.0 / 4.0 * 1000.0, rel=1e-12)


def _entrada_torsion(r, et):
    return next(e for e in r.trace.entries if e.id == f"strip_torsion_{et}")


def test_tu_es_el_par_del_muro_de_medio_tramo():
    """Simétrico, R·e = 0 en el tramo: Tu = 1,4·P_nudo·|t_muro| del único nudo de cada lado."""
    B = 1.2
    r = _sistema(_lado("A", B, 200.0, 30.0, -1.0), _lado("E", B, 200.0, 30.0, +1.0))
    e = _entrada_torsion(r, "A")
    esperado = 1.4 * 30.0 * (B / 2.0 - A_MURO)
    assert e.result_value == pytest.approx(esperado, rel=1e-9)
    assert e.status is CheckStatus.PASS and e.open_tbd is None


def test_por_encima_del_umbral_queda_no_verificado_con_tbd_y_nunca_fail():
    B = 1.2
    r = _sistema(_lado("A", B, 200.0, 400.0, -1.0, h=0.5), _lado("E", B, 200.0, 400.0, +1.0, h=0.5))
    e = _entrada_torsion(r, "A")
    assert e.result_value >= torsion_threshold_kNm(B, 0.5, 21.0, 0.85)
    assert e.status is CheckStatus.NOT_VERIFIED and e.open_tbd == "TBD-C17"


# --- L9: punzonamiento con la columna en tracción ---------------------------------------------------

def _punzonamiento(P=-100.0, **kw):
    from engine.foundation.punching_shear import check_punching_shear

    return check_punching_shear(
        P_u_column_kN=P, field_P_u_kN=800.0, B_m=1.0, L_m=12.0, bx_m=0.40, by_m=0.25, d_m=0.70, fc_MPa=21.0,
        code=E060ConcreteCode(), offset_x_m=-0.30, offset_y_m=-3.0, **kw,
    )


def test_con_la_columna_en_traccion_y_sin_declarar_queda_no_verificado():
    assert _punzonamiento().status is CheckStatus.NOT_VERIFIED


def test_declararlo_lo_deja_en_info_sin_cambiar_ningun_numero():
    sin, con = _punzonamiento(), _punzonamiento(tension_declared=True)
    assert con.status is CheckStatus.INFO and "L9" in con.completeness_note
    assert con.governing_ratio == sin.governing_ratio and con.bo_m == sin.bo_m


def test_la_declaracion_no_aplica_a_una_columna_comprimida():
    a, b = _punzonamiento(P=300.0), _punzonamiento(P=300.0, tension_declared=True)
    assert a.status == b.status and a.governing_ratio == b.governing_ratio


def test_la_declaracion_llega_desde_la_api_y_se_queda_fuera_si_no_se_declara():
    from fastapi.testclient import TestClient

    from api import mapping, schemas
    from api.server import app

    p = _peticion()
    r = TestClient(app).post("/api/units/rewrite", json={"typology": "doble_lindero", "request": p, "units": p.get("units") or {}})
    assert r.status_code == 200, r.text
    assert "tension_punching_declared" not in r.json()["request"]["line_a"]["columns"][0]
    entrada = schemas.CombinedColumnInput(label="C", bx_m=0.4, by_m=0.25, tension_punching_declared=True)
    assert mapping.supported_element_fields(entrada)["tension_punching_declared"] is True


# --- L4 A y L5 A ----------------------------------------------------------------------------------

def _barra(**kw):
    return select_face_rebar(
        "superior", 8e-4, width_m=1.0, h_m=0.60, cover_m=0.05, fy_MPa=420.0, fc_MPa=21.0,
        available_length_m=0.075, **kw,
    )


def test_el_minimo_sin_momento_no_exige_desarrollo():
    sin = _barra(calculated_tension=False)
    assert sin.development_ok and sin.status is not CheckStatus.FAIL
    assert "Sin tracción calculada" in sin.development_note


def test_con_tension_calculada_sigue_exigiendolo():
    con = _barra()
    assert not con.development_ok and con.status is CheckStatus.FAIL


def _muro(declarado=False):
    return StripDeclaration(
        wall_label="A", wall_thickness_m=0.15, rigid_body="CUERPO_RIGIDO", wall_side_anchorage_declared=declarado,
    )


def test_hacia_el_lindero_el_desarrollo_se_calcula_a_traves_del_muro():
    # Muro al ras del lindero en −X, con B = 1,2 m: el voladizo que gobierna va hacia +X.
    offset = -(0.60 - 0.075)
    e = wall_side_development_entry(_muro(), 0.40, offset, 0.60, 0.075, "lado +")
    assert e.result_value == pytest.approx(0.15 - 0.075, abs=1e-12)
    assert e.status is CheckStatus.NOT_VERIFIED and e.open_tbd is None


def test_declarar_el_detalle_lo_deja_en_info():
    offset = -(0.60 - 0.075)
    e = wall_side_development_entry(_muro(True), 0.40, offset, 0.60, 0.075, "lado +")
    assert e.status is CheckStatus.INFO
    assert any("detalle de obra" in h for h in e.hypotheses)


def test_con_voladizo_al_otro_lado_alcanza():
    e = wall_side_development_entry(_muro(), 0.40, 0.0, 0.60, 0.075, "lado +")
    # Muro centrado: t + (0,60 − 0,075) − 0,075.
    assert e.result_value == pytest.approx(0.15 + 0.525 - 0.075, abs=1e-12)
    assert e.status is CheckStatus.PASS


def test_el_lado_que_gobierna_decide_cual_se_cruza():
    offset = 0.60 - 0.075  # lindero en +X: gobierna el voladizo hacia −X
    e = wall_side_development_entry(_muro(), 0.40, offset, 0.60, 0.075, "lado −")
    assert e.result_value == pytest.approx(0.075, abs=1e-12)


# --- La API --------------------------------------------------------------------------------------

def _peticion(hook="90", declarado=True):
    from copy import deepcopy

    casos = [
        {"name": "S1", "type": "SERVICIO", "P_kN": 0.0, "Mx_kNm": 0.0},
        {"name": "U1", "type": "FACTORIZADA", "P_kN": 0.0, "Mx_kNm": 0.0},
    ]

    def cargas(P):
        c = deepcopy(casos)
        c[0]["P_kN"], c[1]["P_kN"] = P, 1.4 * P
        return c

    def linea(et, signo, borde):
        columnas = [
            {"label": f"{et}{i + 1}", "shape": "rectangular", "bx_m": 0.40, "by_m": 0.25,
             "distance_from_first_m": y - NUDOS[0], "transverse_offset_m": -signo * A_COL,
             "vertical_bar": '5/8"', "vertical_bar_hooked": True, "combinations": cargas(150.0)}
            for i, y in enumerate(EJES)
        ] + [
            {"label": f"N{et}{i + 1}", "shape": "cuadrada", "bx_m": 0.0, "by_m": 0.0,
             "element_type": "APOYO_SIN_SECCION",
             "distance_from_first_m": y - NUDOS[0], "transverse_offset_m": -signo * A_MURO,
             "combinations": cargas(30.0)}
            for i, y in enumerate(NUDOS)
        ]
        return {
            "label": et, "edge": borde, "columns": columnas,
            "strip": {"wall_label": et, "wall_thickness_m": 0.15, "rigid_body_declaration": "CUERPO_RIGIDO",
                      "wall_vertical_bar": "SIN_REFUERZO", "top_hook_type_transverse": hook,
                      "wall_side_anchorage_declared": declarado},
        }

    return {
        "project_name": "Prueba",
        "line_a": linea("A", -1.0, "X_MIN"), "line_b": linea("E", +1.0, "X_MAX"),
        "beams": [
            {"label": str(i + 1), "column_a": f"A{i + 1}", "column_b": f"E{i + 1}", "axis_distance_m": 6.90,
             "beam": {"b_m": 0.35, "h_m": 0.70, "d_m": 0.62, "support_mode": "SIN_APOYO",
                      "self_weight_mode": "DESPRECIADO", "stiffness_declaration": "DECLARADA_POR_PROYECTISTA"}}
            for i in range(2)
        ],
        "materials": {"fc_MPa": 21.0, "fy_MPa": 420.0},
        "soil": {"qadm_kPa": 245.0, "gamma_kNm3": 18.0, "Df_m": DF},
        "top_cover": {"case": "contacto_suelo_barras_pequenas"},
        "search": {"width_step_m": 0.40, "h_min_m": 0.60, "h_max_m": 0.70, "h_step_m": 0.10, "max_systems": 100},
    }


def test_la_api_devuelve_alternativas_ordenadas_y_con_su_estado():
    from fastapi.testclient import TestClient

    from api.server import app

    r = TestClient(app).post("/api/design-double-edge", json=_peticion())
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["evaluated_count"] >= 1 and j["accepted_count"] >= 1, j["discard_summary"]
    volumenes = [a["concrete_volume_m3"] for a in j["alternatives"]]
    assert volumenes == sorted(volumenes)
    primera = j["alternatives"][0]
    assert primera["status_label"] in ("CONFORME", "ACEPTADA CON OBSERVACIONES", "NO VERIFICADA")
    assert [v["label"] for v in primera["beams"]] == ["1", "2"]


def test_la_memoria_rotula_el_sistema_y_rechaza_un_id_inexistente():
    from fastapi.testclient import TestClient

    from api.server import app

    cliente = TestClient(app)
    r = cliente.post("/api/report-double-edge", json=_peticion())
    assert r.status_code == 200, r.text
    assert "doble lindero" in r.text and "Corrida A" in r.text and "Corrida E" in r.text
    assert "strip_torsion_A" in r.text
    r = cliente.post("/api/report-double-edge", json={**_peticion(), "alternative_id": "DL-999"})
    assert r.status_code == 422 and "DL-999" in r.text


def test_dos_lineas_del_mismo_lado_se_rechazan_en_la_peticion():
    from fastapi.testclient import TestClient

    from api.server import app

    p = _peticion()
    p["line_b"]["edge"] = "X_MIN"
    r = TestClient(app).post("/api/design-double-edge", json=p)
    assert r.status_code == 422 and "linderos opuestos" in r.text


def test_cambiar_de_unidades_no_cambia_el_resultado():
    from fastapi.testclient import TestClient

    from api.server import app

    cliente = TestClient(app)
    base = cliente.post("/api/design-double-edge", json=_peticion()).json()
    r = cliente.post("/api/units/rewrite", json={
        "typology": "doble_lindero", "request": _peticion(),
        "units": {"length": "cm", "force": "tonf", "moment": "tonf·m"},
    })
    assert r.status_code == 200, r.text
    otra = cliente.post("/api/design-double-edge", json=r.json()["request"]).json()
    assert otra["accepted_count"] == base["accepted_count"]
    assert otra["alternatives"][0]["concrete_volume_m3"] == pytest.approx(
        base["alternatives"][0]["concrete_volume_m3"], rel=1e-3
    )



# --- Origen de las zapatas lejanas (pedido de planta, 2026-11-09) ---------------------------------

def test_el_resultado_dice_que_zapatas_se_buscaron():
    from engine.foundation.double_edge import FarFootingSearch

    buscado = _sistema_buscado(far_search=FarFootingSearch())
    assert set(buscado.far_footings_searched) == {"Z7", "Z8"}
    declarado = solve_double_edge(
        _lado("A", 1.0, 200.0, 30.0, -1.0), _lado("E", 1.0, 200.0, 30.0, +1.0), _vigas_con_lejana(),
        soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
    )
    assert declarado.far_footings_searched == []


def test_la_memoria_rotula_cada_zapata_segun_su_origen():
    from engine.foundation.double_edge import FarFootingSearch
    from engine.optimization.double_edge_generator import DoubleEdgeAlternative
    from engine.reports.double_edge_report import render_double_edge_report_html

    r = _sistema_buscado(far_search=FarFootingSearch())
    a = DoubleEdgeAlternative(id="DL-1", width_a_m=1.0, width_b_m=1.0, h_a_m=0.8, h_b_m=0.8, result=r,
                              concrete_volume_m3=1.0, steel_mass_kg=1.0)
    t = render_double_edge_report_html(a, "Prueba")
    assert "buscada por el programa" in t and "Dimensiones declaradas: se verifican" not in t


# --- V3 A: combinada interior en el extremo de las vigas (2026-11-10) -------------------------------

def _combinada_lejana():
    """Dos columnas a 2,65 m de la línea A, a lo largo de Y, con la primera contra un lindero en y."""
    from engine.optimization.combined_generator import ColumnSpec

    col = Column(shape="rectangular", bx_m=0.30, by_m=0.25, vertical_bar='5/8"', vertical_bar_hooked=True)
    return [
        ColumnSpec(label="Z1", column=col, distance_from_first_m=0.0, loads=_cargas(190.0)),
        ColumnSpec(label="Z2", column=col, distance_from_first_m=4.40, loads=_cargas(200.0)),
    ]


def _vigas_con_combinada():
    viga = _vigas()[0].beam
    return [
        BeamTie(label="1", column_a="A1", far_line="Z", far_column="Z1", axis_distance_m=2.65, beam=viga),
        BeamTie(label="2", column_a="A2", column_b="E2", axis_distance_m=6.90, beam=viga),
        BeamTie(label="3", column_b="E1", far_footing=_vigas_con_lejana()[0].far_footing, axis_distance_m=2.65, beam=viga),
    ]


GANCHOS = dict(hook_type_longitudinal="90", hook_type_transverse="90")


def _opciones(**kw):
    from engine.optimization.double_edge_generator import FarLineSpec, far_line_options

    return far_line_options(FarLineSpec(label="Z", specs=_combinada_lejana(), longitudinal_direction="Y", **kw), "X")


def test_la_combinada_se_centra_contra_su_lindero():
    o = _opciones()[0]
    # Resultante de servicio: (190·0 + 200·4,40)/390 = 2,2564 m desde Z1; Z1 con la cara al ras: 0,125 m.
    x_r = 200.0 * 4.40 / 390.0
    assert o.layout.L_m == pytest.approx(2.0 * (x_r + 0.125), rel=1e-9)
    assert o.layout.longitudinal_position_m(o.layout.columns[0]) == pytest.approx(0.125, abs=1e-9)


def test_las_opciones_van_de_menor_a_mayor_volumen():
    vols = [o.layout.B_m * o.layout.L_m * o.h_m for o in _opciones()]
    assert vols == sorted(vols)


def test_el_sistema_resuelve_la_combinada_y_su_viga_entrega_a_las_dos_lineas():
    r = solve_double_edge(
        _lado("A", 1.0, 200.0, 30.0, -1.0), _lado("E", 1.0, 200.0, 30.0, +1.0), _vigas_con_combinada(),
        soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
        far_lines={"Z": _opciones(**GANCHOS)}, far_cache={},
    )
    assert set(r.far_lines) == {"Z"}
    assert ("A", "Z") in r.beam_ends
    assert any(e.scope == "combinada_Z" for e in r.trace.entries)
    assert any(e.id == "strip_torsion_Z" for e in r.trace.entries)
    # V3 (2026-11-10): la elegida se alarga por el extremo lejano lo que falte para desarrollar, en pasos.
    elegida = r.far_line_sides["Z"]
    centrado = _opciones()[0].layout.longitudinal_length_m
    alargue = elegida.layout.longitudinal_length_m - centrado
    assert 0.0 <= alargue <= 0.5 + 1e-9
    assert alargue / FAR_LINE_LENGTH_STEP_M == pytest.approx(round(alargue / FAR_LINE_LENGTH_STEP_M))
    assert not r.far_lines["Z"].overall_status.discards
    largo = next(e for e in r.far_lines["Z"].trace.entries if e.id == "far_line_length")
    assert largo.result_value == pytest.approx(elegida.layout.longitudinal_length_m)
    assert f"L_centrado = {centrado:.4f} m" in largo.equation_substituted


def test_una_combinada_sin_vigas_o_inexistente_se_rechaza():
    viga = _vigas()[0].beam
    with pytest.raises(ValueError, match="no está en el sistema"):
        solve_double_edge(
            _lado("A", 1.0, 200.0, 30.0, -1.0), _lado("E", 1.0, 200.0, 30.0, +1.0),
            [BeamTie(label="1", column_a="A1", far_line="W", far_column="Z1", axis_distance_m=2.65, beam=viga),
             BeamTie(label="2", column_a="A2", column_b="E2", axis_distance_m=6.90, beam=viga)],
            soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
            top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"), far_lines={"Z": _opciones()},
        )


def test_una_viga_a_combinada_nombra_linea_y_columna():
    viga = _vigas()[0].beam
    with pytest.raises(ValueError, match="su línea y su columna"):
        BeamTie(label="1", column_a="A1", far_line="Z", axis_distance_m=2.65, beam=viga)



def _sola(o):
    from engine.foundation.combined_solver import solve_combined_footing

    return solve_combined_footing(o.layout, o.h_m, soil=SUELO, concrete=CONCRETO, steel=ACERO,
                                  code=E060ConcreteCode(), contact_model=KernCheckModel(),
                                  top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"),
                                  bottom_hooks=o.bottom_hooks)


def test_sin_gancho_declarado_ninguna_combinada_contra_el_lindero_desarrolla():
    """Gancho declarado, nunca supuesto: sin él la barra recta no desarrolla en ninguna."""
    assert all(any("desarrollo" in m for m in _sola(o).discard_reasons) for o in _opciones()[:: 7])


def test_centrada_no_desarrolla_mas_alla_de_la_ultima_columna_y_alargada_si():
    """V3 (2026-11-10): se alarga por el extremo lejano solo lo que falta, y las columnas no se mueven."""
    o = next(o for o in _opciones(**GANCHOS) if o.layout.transverse_width_m == pytest.approx(1.2) and o.h_m == pytest.approx(0.7))
    r = _sola(o)
    assert [m.aspect for m in r.discard_records] == ["longitud_desarrollo"]
    rb = r.bottom_face.rebar
    falta = rb.ld_required_m - rb.ld_available_m
    alargue = far_end_extension_m(o.layout, r)
    # Reconstrucción a mano: el múltiplo del paso inmediatamente superior a lo que falta.
    assert alargue == pytest.approx(math.ceil(falta / 0.05) * 0.05)
    nueva = extended_far_end(o.layout, alargue)
    assert nueva.longitudinal_length_m == pytest.approx(o.layout.longitudinal_length_m + alargue)
    desde_el_lindero = lambda lay: sorted(lay.longitudinal_position_m(c) for c in lay.columns)
    assert desde_el_lindero(nueva) == pytest.approx(desde_el_lindero(o.layout))
    assert not _sola(o.model_copy(update={"layout": nueva})).overall_status.discards


def test_no_se_alarga_si_el_descarte_no_es_solo_el_desarrollo_inferior():
    o = _opciones(**GANCHOS)[0]
    r = _sola(o)
    assert any(m.aspect != "longitud_desarrollo" or m.check_id != "flexure_bottom" for m in r.discard_records)
    assert far_end_extension_m(o.layout, r) is None


def _peticion_con_combinada():
    """La petición de las pruebas con la viga 1 terminando en la combinada Z (Z1 al ras de su lindero)."""

    def cargas(P):
        return [{"name": "S1", "type": "SERVICIO", "P_kN": P, "Mx_kNm": 0.0},
                {"name": "U1", "type": "FACTORIZADA", "P_kN": 1.4 * P, "Mx_kNm": 0.0}]

    columna = {"shape": "rectangular", "bx_m": 0.30, "by_m": 0.25, "vertical_bar": '5/8"', "vertical_bar_hooked": True}
    p = _peticion()
    p["far_lines"] = [{
        "label": "Z", "longitudinal_direction": "Y", "hook_type_longitudinal": "90", "hook_type_transverse": "90",
        "columns": [{**columna, "label": "Z1", "distance_from_first_m": 0.0, "combinations": cargas(190.0)},
                    {**columna, "label": "Z2", "distance_from_first_m": 4.40, "combinations": cargas(200.0)}],
    }]
    p["beams"][0].pop("column_b")
    p["beams"][0].update(far_line="Z", far_column="Z1", axis_distance_m=2.65)
    return p


def test_la_api_resuelve_la_combinada_lejana_y_entrega_su_posicion():
    from fastapi.testclient import TestClient

    from api.server import app

    p = _peticion_con_combinada()
    cliente = TestClient(app)
    m = cliente.post("/api/report-double-edge", json=p)
    assert m.status_code == 200 and "Combinada Z" in m.text and "far_line_length" in m.text
    r = cliente.post("/api/design-double-edge", json=p)
    assert r.status_code == 200, r.text[:300]
    z = r.json()["alternatives"][0]["far_lines"][0]
    # Las no conformes de la combinada llegan una sola vez: la traza del sistema ya las copia con su ámbito.
    nc = [(c["scope"], c["id"]) for c in r.json()["alternatives"][0]["not_conforming"]]
    assert len(nc) == len(set(nc))
    centrado = _opciones()[0].layout.longitudinal_length_m
    # Z1 con la cara al ras del lindero; el largo, el centrado más un múltiplo del paso.
    assert z["label"] == "Z" and z["start_to_first_column_m"] == pytest.approx(0.125)
    assert (z["length_m"] - centrado) / FAR_LINE_LENGTH_STEP_M == pytest.approx(
        round((z["length_m"] - centrado) / FAR_LINE_LENGTH_STEP_M))
    assert z["length_m"] >= centrado - 1e-9


def test_cambiar_de_unidades_no_cambia_la_combinada_lejana():
    from fastapi.testclient import TestClient

    from api.server import app

    cliente = TestClient(app)
    base = cliente.post("/api/design-double-edge", json=_peticion_con_combinada()).json()
    r = cliente.post("/api/units/rewrite", json={
        "typology": "doble_lindero", "request": _peticion_con_combinada(),
        "units": {"length": "cm", "force": "tonf", "moment": "tonf·m"},
    })
    assert r.status_code == 200, r.text
    assert r.json()["request"]["far_lines"][0]["columns"][1]["distance_from_first_m"] == pytest.approx(440.0)
    otra = cliente.post("/api/design-double-edge", json=r.json()["request"]).json()
    z0, z1 = base["alternatives"][0]["far_lines"][0], otra["alternatives"][0]["far_lines"][0]
    for k in ("length_m", "width_m", "h_m", "start_to_first_column_m"):
        assert z1[k] == pytest.approx(z0[k], rel=1e-4), k


# --- Franja transversal donde llega una viga (decisión del proyectista, 2026-11-10) ----------------

def test_la_franja_de_la_columna_lleva_lo_que_entrega_la_viga_en_su_posicion():
    """Con el nudo de la viga sobre Z1, la franja de Z1 es la de una combinada sin nudo en la que Z1 lleva
    la suma escrita a mano. Los números son los del ensayo real (U2 −SY): solo, el nudo no tendría campo."""
    from engine.foundation.double_edge import BEAM_NODE
    from engine.optimization.combined_generator import build_layout

    base = build_layout(_combinada_lejana(), 4.9, 1.2, 0.125, "Y")
    z1 = base.columns[0]
    nudo = ColumnOnFooting(
        label="viga 1", placement=ColumnPlacement(column=BEAM_NODE, offset_x_m=z1.offset_x_m, offset_y_m=z1.offset_y_m),
        loads=LoadCaseSet(
            service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=6.0, Mx_kNm=-30.0)],
            factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=8.91, Mx_kNm=-48.87)],
        ),
        beam_connection=True,
    )
    con_nudo = base.model_copy(update={"columns": list(base.columns) + [nudo]})
    # Z1 = 190 kN de servicio → 266 kN factorizados, sin momento; más el nudo: 274,91 kN y −48,87 kN·m.
    sumada = z1.model_copy(update={"loads": LoadCaseSet(
        service=z1.loads.service,
        factored=[LoadCombination(name="U1", type=LoadCombinationType.FACTORIZADA, P_kN=266.0 + 8.91, Mx_kNm=-48.87)],
    )})
    sin_nudo = base.model_copy(update={"columns": [sumada, base.columns[1]]})

    def franja(lay, etiqueta):
        r = _sola(LineSide(label="Z", layout=lay, h_m=0.6, edge="X", bottom_hooks=("90", "90")))
        return next(e for e in r.trace.entries if e.id == f"transverse_strip_{etiqueta}")

    a, b = franja(con_nudo, "Z1"), franja(sin_nudo, "Z1")
    assert a.equation_substituted == b.equation_substituted and a.result_value == b.result_value
    assert a.status is not CheckStatus.NOT_VERIFIED
    assert any("vigas de conexión" in h and "viga 1" in h for h in a.hypotheses)
    propia = franja(con_nudo, "viga 1")
    assert propia.status is CheckStatus.INFO and propia.result_value == 0.0


# --- Combinada de cuatro columnas en el eje (V3-e, V3-f y V3-g, 2026-11-10) ------------------------------

def _cuatro(ancho=2.6, h=0.6):
    """Z1 y Z2 en el eje 1 (y = 3), Z3 y Z4 en el eje 2 (y = 9), a ±0,65 m del eje de la combinada."""
    from engine.optimization.combined_generator import ColumnSpec, build_layout

    col = Column(shape="rectangular", bx_m=0.30, by_m=0.25, vertical_bar='5/8"', vertical_bar_hooked=True)
    specs = [
        ColumnSpec(label=et, column=col, distance_from_first_m=dist, transverse_offset_m=t, loads=_cargas(P))
        for et, dist, t, P in (("Z1", 0.0, -0.65, 190.0), ("Z2", 0.0, 0.65, 200.0),
                               ("Z3", 6.0, -0.65, 195.0), ("Z4", 6.0, 0.65, 205.0))
    ]
    lay = build_layout(specs, 7.0, ancho, 0.5, "Y")
    return LineSide(label="Z", layout=lay, h_m=h, edge="X", bottom_hooks=("90", "90"))


def _vigas_por_la_combinada():
    return [v.model_copy(update={"via_line": "Z", "via_columns": (f"Z{2 * i + 1}", f"Z{2 * i + 2}"),
                                 "via_distance_m": 2.80}) for i, v in enumerate(_vigas())]


def _eje_1():
    from engine.foundation.via_axis import solve_via_tie

    a, b, z = _lado("A", 1.2, 200.0, 30.0, -1.0), _lado("E", 1.2, 200.0, 30.0, +1.0), _cuatro()
    ta = {t.column.label: t for t in tributary_tramos(a.layout, ["A1", "A2"])}
    tb = {t.column.label: t for t in tributary_tramos(b.layout, ["E1", "E2"])}
    tz = {t.column.label: t for t in tributary_tramos(z.layout, ["Z1", "Z3"])}
    v = _vigas_por_la_combinada()[0]
    return solve_via_tie(v, a, b, z, ta["A1"], tb["E1"], tz["Z1"], soil=SUELO, concrete=CONCRETO, steel=ACERO), z


def test_las_huellas_del_eje_estan_donde_las_pone_la_planta():
    r, z = _eje_1()
    # A1 a 0,20 m de su lindero en una corrida de 1,20 m; Z1 a 2,80 m y 0,65 m antes del centro de la combinada;
    # E1 a 6,90 m y 0,20 m de su lindero.
    assert (r.footprints["A"].start_m, r.footprints["A"].end_m) == pytest.approx((-0.20, 1.00))
    assert (r.footprints["Z"].start_m, r.footprints["Z"].end_m) == pytest.approx((3.45 - 1.30, 3.45 + 1.30))
    assert (r.footprints["E"].start_m, r.footprints["E"].end_m) == pytest.approx((5.90, 7.10))
    assert r.via_columns_s == pytest.approx((2.80, 4.10))
    assert [v.label for v in r.spans] == ["1/A", "1/E"]


def test_el_eje_conserva_la_carga_y_lo_que_entrega_suma_cero():
    r, _ = _eje_1()
    for grupo in ("service", "factored"):
        for nombre in [k.name for k in getattr(r.inputs["A"], grupo)]:
            entra = sum(next(k for k in getattr(r.inputs[x], grupo) if k.name == nombre).P_kN for x in r.lines)
            sale = sum(next(k for k in getattr(r.corrected[x], grupo) if k.name == nombre).P_kN for x in r.lines)
            assert sale == pytest.approx(entra, rel=1e-12)


def test_el_sistema_resuelve_la_combinada_de_cuatro_y_disena_sus_filas_con_el_eje():
    r = solve_double_edge(
        _lado("A", 1.2, 200.0, 30.0, -1.0), _lado("E", 1.2, 200.0, 30.0, +1.0), _vigas_por_la_combinada(),
        soil=SUELO, concrete=CONCRETO, steel=ACERO, code=E060ConcreteCode(), contact_model=KernCheckModel(),
        top_cover=TopCoverDeclaration(case="contacto_suelo_barras_pequenas"), far_lines={"Z": [_cuatro()]},
    )
    assert r.beam_labels == ["1/A", "1/E", "2/A", "2/E"]
    assert r.beam_ends == [("A", "Z"), ("Z", "E"), ("A", "Z"), ("Z", "E")]
    traza = {(e.scope, e.id): e for e in r.trace.entries}
    for fila in ("eje 1", "eje 2"):
        assert ("combinada_Z", f"axis_row_flexure_bottom_{fila}") in traza
        assert ("combinada_Z", f"axis_row_shear_{fila}") in traza
    for col in ("Z1", "Z2", "Z3", "Z4", "viga 1", "viga 2"):
        assert traza[("combinada_Z", f"transverse_strip_{col}")].status is CheckStatus.INFO
    assert traza[("eje_1", "rigid_axis_pressure")].status is CheckStatus.INFO
    assert traza[("eje_1", "rigid_body_premise")].status is CheckStatus.INFO


def test_entre_las_dos_columnas_de_la_fila_hay_momento_negativo():
    """La razón de V3-g: el diagrama del eje ve la otra columna. Con el suelo empujando entre dos cargas, la
    fila trabaja como una viga invertida: tracción arriba entre Z1 y Z2, que una franja en voladizo no ve."""
    from engine.foundation.via_axis import row_demand

    r, z = _eje_1()
    por = {c.label: c for c in z.layout.columns}
    dem = row_demand(r, "Z", (por["Z1"], por["Z2"]), "X")(0.5)
    medio = 0.5 * (2.80 + 4.10)
    M_medio = min(sol.M(medio) for _, sol in r.factored_solutions)
    assert M_medio < 0.0
    assert dem["Mu_neg"][0] >= -M_medio - 1e-9


def test_las_cargas_en_su_sitio_no_cambian_la_recta_pero_si_el_diagrama():
    """Reducir la combinada a Z1 da la misma recta; el diagrama entre Z1 y Z2 es otro (defecto corregido en la
    implementación: la carga de Z2 entraba como un par en Z1)."""
    from engine.analysis.rigid_axis import AxisLoad, solve_rigid_axis

    r, _ = _eje_1()
    nombre, sol = r.factored_solutions[0]
    reducidas = [
        AxisLoad(k, r.refs[k], c.P_kN, c.Mx_kNm)
        for k in r.lines for c in r.inputs[k].factored if c.name == nombre
    ]
    otra = solve_rigid_axis(list(r.footprints.values()), reducidas, sol.weights)
    assert (otra.p0, otra.p1) == pytest.approx((sol.p0, sol.p1), rel=1e-12)
    for k in r.lines:
        assert otra.corrected(k, r.refs[k]) == pytest.approx(sol.corrected(k, r.refs[k]), rel=1e-12)
    # Justo después de Z1 la reducida salta con el par de Z2 (≈ P_Z2·1,30); la real no.
    assert abs(otra.M(2.95) - sol.M(2.95)) > 100.0


def _peticion_por_la_combinada():
    """La petición de las pruebas con los dos ejes pasando por una combinada de cuatro columnas (V3-e)."""

    def cargas(P):
        return [{"name": "S1", "type": "SERVICIO", "P_kN": P, "Mx_kNm": 0.0},
                {"name": "U1", "type": "FACTORIZADA", "P_kN": 1.4 * P, "Mx_kNm": 0.0}]

    columna = {"shape": "rectangular", "bx_m": 0.30, "by_m": 0.25, "vertical_bar": '5/8"', "vertical_bar_hooked": True}
    p = _peticion()
    p["far_lines"] = [{
        "label": "Z", "longitudinal_direction": "Y", "hook_type_longitudinal": "90", "hook_type_transverse": "90",
        "width_min_m": 2.4, "width_max_m": 2.8, "width_step_m": 0.2,
        "columns": [{**columna, "label": et, "distance_from_first_m": dist, "transverse_offset_m": t,
                     "combinations": cargas(P)}
                    for et, dist, t, P in (("Z1", 0.0, -0.65, 190.0), ("Z2", 0.0, 0.65, 200.0),
                                           ("Z3", 6.0, -0.65, 195.0), ("Z4", 6.0, 0.65, 205.0))],
    }]
    for i, v in enumerate(p["beams"]):
        v.update(via_line="Z", via_columns=[f"Z{2 * i + 1}", f"Z{2 * i + 2}"], via_distance_m=2.80)
    return p


def test_la_api_resuelve_los_ejes_que_pasan_por_la_combinada_de_cuatro():
    from fastapi.testclient import TestClient

    from api.server import app

    p = _peticion_por_la_combinada()
    r = TestClient(app).post("/api/design-double-edge", json=p)
    assert r.status_code == 200, r.text[:400]
    alt = r.json()["alternatives"][0]
    assert [v["label"] for v in alt["beams"]] == ["1/A", "1/E", "2/A", "2/E"]
    assert alt["far_lines"][0]["label"] == "Z"


@pytest.mark.parametrize("campo", ["depth_search", "explicito"])
def test_lo_no_implementado_en_un_eje_de_tres_huellas_se_rechaza_con_422(campo):
    """No se deja «sin plantear» en silencio: la petición se rechaza diciendo por qué."""
    from fastapi.testclient import TestClient

    from api.server import app

    p = _peticion_por_la_combinada()
    if campo == "depth_search":
        p["beams"][0]["depth_search"] = {"cover": {"case": "contacto_suelo_barras_pequenas"}, "stirrup_designation": '3/8"'}
    else:
        p["beams"][0]["beam"].update(self_weight_mode="EXPLICITO", soffit_above_base_m=0.0)
    r = TestClient(app).post("/api/design-double-edge", json=p)
    assert r.status_code == 422 and "tres huellas" in r.text
