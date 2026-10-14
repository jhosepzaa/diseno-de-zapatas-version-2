"""Equilibrio independiente para H2, sin copiar el ayudante que se comprueba."""
from __future__ import annotations

import math

import pytest

from engine.codes.peru.e060_concrete import E060ConcreteCode
from engine.foundation.critical_section import build_critical_section
from engine.foundation.punching_equilibrium import local_punching_equilibrium
from engine.foundation.punching_shear import check_punching_shear
from engine.results.status import CheckStatus

CODE = E060ConcreteCode()


def test_wight_sin_momento_de_columna_falla_con_el_cuerpo_libre_local():
    # Datos SI convertidos de Wight 15-5, d del motor actual: geometría uniforme.
    B, L, bx, by, d = 7.7216, 2.4384, .4064, .6096, .8314
    P, total = 2135.14637532504, 5337.8659383126
    r = check_punching_shear(P, B, L, bx, by, d, 20.6842719, CODE,
                            offset_x_m=bx/2-B/2, field_P_u_kN=total)
    # Propiedades de tres caras calculadas independientemente en el sistema SI.
    largo, ancho = bx+d/2, by+d
    bo = 2*largo+ancho
    centroide = (largo*largo+ancho*largo)/bo
    descarga = total/(B*L)*largo*ancho
    momento = P*(bx/2-centroide)-descarga*(largo/2-centroide)
    jc = 2*(d*largo**3/12+largo*d**3/12+largo*d*(largo/2-centroide)**2)
    jc += ancho*d*(largo-centroide)**2
    gv = 1-1/(1+(2/3)*math.sqrt(largo/ancho))
    esperado = (P-descarga)/(bo*d)/1000+gv*abs(momento)*centroide/jc/1000
    assert r.unbalanced_moment_present and r.moment_transfer is not None
    assert r.moment_transfer.v_max_MPa == pytest.approx(esperado, rel=1e-10)
    assert r.status is CheckStatus.FAIL
    assert r.moment_transfer.ratio == pytest.approx(1.0238449962, rel=1e-7)
    assert "P_campo" in r.equation_substituted and "CENTROIDE" in r.equation_substituted


def test_simetria_cerrada_sin_momento_conserva_el_cortante_directo():
    r = check_punching_shear(700, 2, 2, .4, .4, .4, 21, CODE)
    assert not r.unbalanced_moment_present and r.moment_transfer is None
    assert r.Vu_kN == pytest.approx(700*(1-.8*.8/4))


@pytest.mark.parametrize("signo", [-1, 1])
def test_reflexion_conserva_aprovechamiento_y_cambia_signo_del_momento_local(signo):
    args = dict(P_u_column_kN=500, B_m=2, L_m=2, bx_m=.4, by_m=.4, d_m=.4,
                fc_MPa=21, code=CODE)
    a = check_punching_shear(**args, offset_x_m=.8, ex_m=.4)
    b = check_punching_shear(**args, offset_x_m=signo*.8, ex_m=signo*.4)
    assert a.moment_transfer.ratio == pytest.approx(b.moment_transfer.ratio)


def test_contacto_parcial_integra_tambien_el_primer_momento_del_suelo():
    # B=L=2, P=1000, ex=.5: q(x)=4000/9*(x+.5) en [-.5,1], cero fuera.
    # Sección de borde X_MAX: [.4,1]×[-.4,.4]. Integrales polinómicas a mano.
    section = build_critical_section(2, 2, .4, .4, .4, .8, 0)
    p = local_punching_equilibrium(
        section=section, P_column_kN=1000, P_field_kN=1000, B_m=2, L_m=2,
        ex_m=.5, ey_m=0, column_x_m=.8, column_y_m=0,
        M_column_x_kNm=0, M_column_y_kNm=0)
    f = .8*(4000/9)*((1**2/2+1/2)-(.4**2/2+.4/2))
    j = .8*(4000/9)*((1**3/3+1**2/4)-(.4**3/3+.4**2/4))
    # Longitudes resistentes: cara x=.4 de .8 y dos caras de .6 con centro x=.7.
    sx = (.8*.4+2*.6*.7)/2
    assert p.Mx_kNm == pytest.approx(1000*(.8-sx)-(j-sx*f), rel=1e-10)
    assert p.My_kNm == 0 and p.field_available


def test_la_resultante_local_ascendente_no_se_convierte_en_pass():
    r = check_punching_shear(100, 2, 2, .4, .4, .4, 21, CODE, field_P_u_kN=2000)
    assert r.Vu_kN == 0  # compatibilidad del cortante directo; no demuestra el alcance.
    assert r.status is CheckStatus.NOT_VERIFIED
    assert "ascendente" in r.equation_substituted


def test_sin_campo_en_equilibrio_no_se_convierte_en_pass():
    r = check_punching_shear(500, 2, 2, .4, .4, .4, 21, CODE, ex_m=1.0)
    assert r.status is CheckStatus.NOT_VERIFIED


def test_combinada_envuelve_punzonamiento_por_aprovechamiento_y_no_por_p():
    from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
    from tests.test_combined_footing_phase2 import _col, _layout, _resolver
    cols = [_col("C1", 1, 900), _col("C2", 7, 900)]
    for col, m in zip(cols, (-1500, 1500)):
        col.loads = LoadCaseSet(service=col.loads.service, factored=col.loads.factored + [
            LoadCombination(name="U2", type=LoadCombinationType.FACTORIZADA, P_kN=900, Mx_kNm=m)])
    r = _resolver(_layout(columns=cols))
    assert r.trace.by_id("punching_C1").governing_combo == "U2"
    assert r.punching[0].moment_transfer.axis_x.Mu_kNm == pytest.approx(1500)
    assert r.punching[0].moment_transfer.ratio > r.punching[0].ratio
    assert r.trace.by_id("punching_C1").result_value == r.punching[0].governing_ratio


def test_aislada_envuelve_punzonamiento_por_aprovechamiento_y_no_por_p():
    from engine.domain.loads import LoadCaseSet, LoadCombination, LoadCombinationType
    from tests.test_offcenter_column_phase1b import _evaluar
    loads = LoadCaseSet(
        service=[LoadCombination(name="S1", type=LoadCombinationType.SERVICIO, P_kN=500)],
        factored=[LoadCombination(name="P_MAYOR", type=LoadCombinationType.FACTORIZADA,
                                 P_kN=900),
                  LoadCombination(name="M_MAYOR", type=LoadCombinationType.FACTORIZADA,
                                 P_kN=700, Mx_kNm=700)],
    )
    r = _evaluar(None, loads)
    assert r.governing_combos.punching == "M_MAYOR"
    assert r.trace.by_id("punching").result_value == r.punching.governing_ratio


def test_esquina_uniforme_tiene_momento_local_en_ambos_ejes():
    section = build_critical_section(2, 2, .4, .4, .4, .8, .8)
    p = local_punching_equilibrium(
        section=section, P_column_kN=500, P_field_kN=500, B_m=2, L_m=2,
        ex_m=0, ey_m=0, column_x_m=.8, column_y_m=.8,
        M_column_x_kNm=0, M_column_y_kNm=0)
    # Dos caras de longitud .6; centroide de caras (.55,.55), área (.7,.7).
    # Pu=500, F=125*.36=45, M=500*.25-45*.15=118.25 kN*m.
    assert p.Mx_kNm == pytest.approx(118.25)
    assert p.My_kNm == pytest.approx(118.25)
