"""Cortante de sección comercial con compresión axial, E.060 §11.3.1.2.

No cambia el helper ni los consumidores históricos. Tracción axial sigue fuera
hasta decidir/representar su modelo completo; concreto normal y torsión ausente.
"""
from math import sqrt
from engine.beam.beam_shear import check_beam_shear, av_min_over_spacing_m
from engine.results.mechanism import EngineeringModel

SHEAR_SQRT_FC_CAP = 8.3  # E.060 §11.1.2, no preesforzado.


class CommercialShearDemand(EngineeringModel):
    Vc_kN: float
    fc_for_sqrt_MPa: float
    Vs_max_kN: float
    Av_over_s_governing_m: float
    code_reference: str
    equation_substituted: str


def commercial_shear_demand(Vu_kN,b_m,h_m,d_m,fc_MPa,fyt_MPa,Pu_kN):
    if Pu_kN<0:
        raise ValueError('Cortante con tracción axial fuera de este modelo.')
    effective_fc=min(fc_MPa,SHEAR_SQRT_FC_CAP**2)
    base=check_beam_shear(abs(Vu_kN),b_m,h_m,d_m,effective_fc,fyt_MPa)
    vc=base.Vc_kN
    if Pu_kN>0:
        axial_stress=Pu_kN/(b_m*h_m*1000)
        vc=min(.17*sqrt(effective_fc)*b_m*d_m*1000*(1+axial_stress/14),
               .42*sqrt(effective_fc)*b_m*d_m*1000)
        required=max(abs(Vu_kN)/.85-vc,0)/(fyt_MPa*d_m*1000)
        exempt=h_m<=max(.25,.5*b_m)
        minimum=av_min_over_spacing_m(effective_fc,b_m,fyt_MPa) if abs(Vu_kN)>.5*.85*vc and not exempt else 0
        avs=max(required,minimum)
        ref='§11.3.1.2, ec.11-4; §11.5.6/11.5.7'
        sub=f'Nu/Ag={axial_stress:.12g} MPa; Vc=min(0.17 sqrt(fc) bw d (1+Nu/(14Ag)),0.42 sqrt(fc) bw d)={vc:.12g} kN'
    else:
        avs=base.Av_over_s_governing_m
        ref='§11.3.1.1, ec.11-3; §11.5.6/11.5.7'
        sub=f'Vc=0.17 sqrt(fc) bw d={vc:.12g} kN'
    return CommercialShearDemand(Vc_kN=vc,fc_for_sqrt_MPa=effective_fc,Vs_max_kN=base.Vs_max_kN,
        Av_over_s_governing_m=avs,code_reference=ref+'; §11.1.2',equation_substituted=sub+f'; sqrt(fc)_usada={sqrt(effective_fc):.12g} <= 8.3 MPa^0.5')
