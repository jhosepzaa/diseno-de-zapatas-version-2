"""Refinamiento P-M para sección comercial nueva, sin alterar solvers congelados.

Reutiliza constitutivas, phi y límites del motor; resuelve phi Pn(c)=Pu por
bisección en lugar de interpolar entre dos muestras del diagrama histórico.
"""
from engine.beam.axial_flexure import (
    SectionGeometry, InteractionPoint, check_axial_flexure, nominal_at_neutral_axis,
    phi_for, _balanced_point,
)


def check_commercial_section(section, fc_MPa, fy_MPa, Pu_kN, Mu_kNm):
    result=check_axial_flexure(section,fc_MPa,fy_MPa,Pu_kN,Mu_kNm)
    if not result.axial_cap_ok:
        return result, True
    working=section
    if Mu_kNm<0:
        working=SectionGeometry(b_m=section.b_m,h_m=section.h_m,
            d_m=section.h_m-section.d_prime_m,d_prime_m=section.h_m-section.d_m,
            As_bottom_m2=section.As_top_m2,As_top_m2=section.As_bottom_m2)
    pb,_=_balanced_point(working,fc_MPa,fy_MPa)
    def evaluate(c):
        pn,mn,eps=nominal_at_neutral_axis(working,fc_MPa,fy_MPa,c)
        phi=phi_for(pn,fc_MPa,working.Ag_m2,pb)
        return min(phi*pn,result.phi_Pn_max_kN),phi*mn,pn,mn,eps,phi
    lo,hi=1e-12,2*working.h_m
    # La discontinuidad del bloque concentrado al atravesar una barra puede
    # impedir un equilibrio exacto. No se inventa un punto si el residual no cierra.
    if not evaluate(lo)[0] <= Pu_kN <= evaluate(hi)[0]:
        return result, False
    for _ in range(90):
        mid=(lo+hi)/2
        if evaluate(mid)[0]<Pu_kN: lo=mid
        else: hi=mid
    c=(lo+hi)/2
    pd,md,pn,mn,eps,phi=evaluate(c)
    residual=pd-Pu_kN
    if abs(residual)>1e-7*max(1,abs(Pu_kN)):
        return result, False
    result.capacity_at_Pu=InteractionPoint(c_m=c,Pn_kN=pn,Mn_kNm=mn,phi=phi,phi_Pn_kN=pd,
        phi_Mn_kNm=md,eps_t=eps,sense='compresión' if pn>0 else 'tracción' if pn<0 else 'flexión pura')
    result.demand_ratio=abs(Mu_kNm)/md if md>0 else float('inf')
    result.inside_diagram=md>0 and abs(Mu_kNm)<=md
    result.status_ok=result.axial_cap_ok and result.inside_diagram
    result.message=f'Capacidad con el armado comercial: phi Mn={md:.12g} kN·m a Pu={Pu_kN:.12g} kN; residual axial={residual:.6g} kN.'
    result.equation_substituted=f'c={c:.12g} m; phi={phi:.12g}; phi Pn={pd:.12g} kN; phi Mn={md:.12g} kN·m; Mu={Mu_kNm:.12g}; epsilon_t={eps:.12g}'
    return result, True
