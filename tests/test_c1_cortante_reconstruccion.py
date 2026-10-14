"""Evidencia independiente de C1; no aprueba cambios de ingeniería o freeze."""
from __future__ import annotations

import pytest

from engine.analysis.beam_diagram import PointLoad, build_beam_diagram, critical_one_way_shear


@pytest.mark.parametrize("d,esperado", [(0.5, 708.75), (0.717, 640.395), (1.0, 551.25)])
def test_equilibrio_y_secciones_de_dos_columnas_simetricas(d, esperado):
    # P=2520, ∫x*w=10080 -> w=315 kN/m. Cara derecha C1=1.25.
    # V(1.25+d)=315*(1.25+d)-1260. El lado izquierdo de C2 es simétrico.
    dia = build_beam_diagram(8.0, 3.6, [
        PointLoad(label="C1", position_m=1, width_m=.5, P_kN=1260),
        PointLoad(label="C2", position_m=7, width_m=.5, P_kN=1260),
    ])
    assert critical_one_way_shear(dia, d).Vu_kN == pytest.approx(esperado, abs=1e-8)
    assert dia.equilibrium_residual_kN == pytest.approx(0, abs=1e-8)
    assert dia.critical_points[-1].M_kNm == pytest.approx(0, abs=1e-8)


def test_no_se_reduce_a_d_si_otra_columna_interfiere():
    # Reacción uniforme 200 kN/m, columnas 400 kN a x=1.5 y 2.5.
    # d=1.2; entre las caras próximas hay otra columna antes de la sección propuesta.
    # Cara derecha C1=1.75 -> V=350-400=-50; cara izquierda C2=2.25 -> V=450-400=50.
    dia = build_beam_diagram(4, 2, [
        PointLoad(label="C1", position_m=1.5, width_m=.5, P_kN=400),
        PointLoad(label="C2", position_m=2.5, width_m=.5, P_kN=400),
    ])
    corte = critical_one_way_shear(dia, 1.2)
    assert corte.at_face
    assert corte.Vu_kN == pytest.approx(50)


def test_el_campo_negativo_conserva_el_criterio_anterior():
    # Dos columnas y un par: xR=1.5+400/800=2 en L=3;
    # w(0)=0 y w(L)=533.33 no es negativo. Se eleva el par a 800:
    # xR=2.5 -> w(0)=-266.67, por lo que no se autoriza reducción a d.
    dia = build_beam_diagram(3, 2, [
        PointLoad(label="C1", position_m=.5, width_m=.5, P_kN=400, M_kNm=800),
        PointLoad(label="C2", position_m=2.5, width_m=.5, P_kN=400),
    ])
    corte = critical_one_way_shear(dia, .4)
    assert dia.w_start_kNm < 0
    assert corte.method == "maximo_del_diagrama"
    assert corte.Vu_kN == dia.V_max_abs_kN


def test_la_envolvente_de_cortante_no_usa_la_combinacion_de_flexion():
    from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
    from tests.test_combined_footing_phase2 import _col, _layout, _resolver

    columnas = [_col("C1", 1, 900), _col("C2", 7, 900)]
    for col, momento in zip(columnas, (-1000, 1000)):
        col.loads = LoadCaseSet(service=col.loads.service, factored=col.loads.factored + [
            LoadCombination(name="U2", type=LoadCombinationType.FACTORIZADA,
                            P_kN=900, Mx_kNm=momento)])
    r = _resolver(_layout(columns=columnas))
    # U1 w=315, U2 w=225. Los pares opuestos de U2 no cambian ese campo,
    # pero aumentan el momento entre columnas: U2 gobierna flexión y U1 cortante.
    assert r.trace.by_id("flexure_top").governing_combo == "U2"
    assert r.trace.by_id("shear_longitudinal").governing_combo == "U1"
    assert r.shear_longitudinal.Vu_kN == pytest.approx(640.395)
