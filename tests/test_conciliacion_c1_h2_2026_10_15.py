"""Casos nuevos independientes: no sustituyen referencias protegidas ni freeze."""
import math

import pytest

from engine.domain.column import Column
from engine.results.status import CheckStatus
from tests.test_combined_footing_phase2 import _col, _layout, _resolver


def test_caso_nuevo_falla_solo_cortante_longitudinal_sin_rescate_por_vs():
    # Prueba sintética con geometría y cargas declaradas, no parámetros de un EMS.
    # Dos P_u=1.4*1400=1960 kN a x=1 y 7 en L=8 -> w=490 kN/m.
    # Cara derecha C1=1+.9/2=1.45; d=.50-.075-.008=.417; corte x=1.867.
    # |V|=1960-490*1.867=1045.17. Los otros cortes son menores o simétricos.
    columns = [_col("C1", 1, 1400), _col("C2", 7, 1400)]
    for column in columns:
        column.placement.column = Column(shape="cuadrada", bx_m=.9, by_m=.9)
    r = _resolver(_layout(columns=columns), h=.5)
    d = .5 - .075 - .016 / 2
    demand = 1960 - 490 * (1 + .9 / 2 + d)
    capacity = .85 * .17 * math.sqrt(21) * 3600 * (d * 1000) / 1000
    assert r.d_bottom_m == pytest.approx(d)
    assert demand == pytest.approx(1045.17)
    assert capacity == pytest.approx(994.0679005071838)
    assert r.shear_longitudinal.Vu_kN == pytest.approx(demand)
    assert r.shear_longitudinal.phi_Vc_kN == pytest.approx(capacity)
    assert {e.id for e in r.trace.entries if e.status is CheckStatus.FAIL} == {"shear_longitudinal"}
    assert r.overall_status is CheckStatus.FAIL
    assert r.shear_reinforcement is None


def test_caso_nuevo_envuelve_combinaciones_distintas_con_resultados_independientes():
    from engine.domain.loads import LoadCombination, LoadCombinationType
    columns = [_col("C1", 1, 900), _col("C2", 7, 900)]
    for col, moment in zip(columns, (-1000, 1000)):
        col.loads.factored.append(LoadCombination(name="U2", type=LoadCombinationType.FACTORIZADA,
                                                 P_kN=900, Mx_kNm=moment))
    r = _resolver(_layout(columns=columns))
    d = .8 - .075 - .016 / 2
    # U1: w=315, corte=1.25+d -> |V|=640.395.
    # U2: w=225; pares opuestos se cancelan en ∫x*w, pero el primero entra en M.
    # V=0 en x=4: M=225*4²/2-900*(4-1)-1000=-1900 kNm.
    # U1: M(4)=315*4²/2-1260*(4-1)=-1260 kNm.
    assert r.shear_longitudinal.Vu_kN == pytest.approx(1260 - 315 * (1.25 + d))
    assert r.top_face.Mu_kNm == pytest.approx(1900)
    assert r.trace.by_id("shear_longitudinal").governing_combo == "U1"
    assert r.trace.by_id("flexure_top").governing_combo == "U2"


def test_memoria_longitudinal_describe_c1_y_conserva_la_ecuacion_del_motor():
    import html
    from engine.reports.combined_report import render_combined_report_html
    r = _resolver()
    document = render_combined_report_html(r, "Diagnóstico C1")
    assert "Secciones críticas según decisión C1 (ver traza)" in document
    assert "<td>en la cara de la columna</td>" not in document
    assert "el programa usa la cara" not in document
    assert "decisión C1 aprobada" in document
    assert "Si otra columna interfiere" in document
    assert "negativa se conserva el máximo del diagrama" in document
    assert html.escape(r.trace.by_id("shear_longitudinal").equation_substituted) in document
    assert f'{r.shear_longitudinal.Vu_kN:.1f}' in document
