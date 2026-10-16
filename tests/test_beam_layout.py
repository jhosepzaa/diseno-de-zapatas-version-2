"""C4: oráculos independientes de geometría, bloque de concreto y cortante."""
from copy import deepcopy
from math import sqrt
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from api.server import app
from engine.reinforcement.beam_layout import BeamLayoutRequest, BeamLayoutResult, check_beam_layout
from engine.results.status import CheckStatus as S


def layout_payload():
    return dict(section_id='V1',b_m=.4,h_m=.6,clear_span_m=4,fc_MPa=21,fy_MPa=420,fyt_MPa=420,
        exposure='PROTEGIDO',side_cover_m=.04,top_cover_m=.04,bottom_cover_m=.05,aggregate_max_mm=19,
        top=dict(designation='3/4"',count=3),bottom=dict(designation='1"',count=3),
        stirrup_designation='3/8"',stirrup_spacing_m=.15,closed_stirrups=True,
        part_of_lateral_force_system=False,deep_beam_effects=False,
        actions=[dict(name='U1',type='FACTORIZADA',Pu_kN=0,Mu_kNm=150,Vu_kN=100),
                 dict(name='U2',type='FACTORIZADA',Pu_kN=0,Mu_kNm=-90,Vu_kN=-100)])


def run(p): return check_beam_layout(BeamLayoutRequest.model_validate(p))
def ck(r,id): return next(c for c in r.checks if c.id==id)


def pure_capacity_independent(p, negative=False):
    # Solver analítico independiente de equilibrio, sin helpers del motor.
    # Dos capas con áreas nominales manuales, Es=200000, eps_c=.003.
    b,h=.4,.6
    z1=.04+.0095+.0191/2; z2=.6-.05-.0095-.0254/2
    layers=[(z1,3*284/1e6),(z2,3*510/1e6)]
    if negative: layers=[(h-z,area) for z,area in layers]
    def forces(c):
        depth=min(.85*c,h)
        cforce=.85*21*b*depth*1000
        force=cforce; moment=cforce*(h/2-depth/2)
        for z,area in layers:
            fs=max(-420,min(420,200000*.003*(c-z)/c))
            # Descontar concreto desplazado por acero dentro del bloque.
            if z<depth: fs-=.85*21
            force+=fs*area*1000;moment+=fs*area*1000*(h/2-z)
        return force,moment
    lo,hi=1e-7,2*h
    for _ in range(100):
        mid=(lo+hi)/2
        if forces(mid)[0]>0: hi=mid
        else: lo=mid
    return .9*forces((lo+hi)/2)[1]


def test_real_geometry_capacity_and_no_complete_design_claim():
    p=layout_payload();r=run(p)
    assert r.geometry_valid and len(r.bars)==6
    assert r.section.d_m==pytest.approx(.5278)
    assert r.section.d_prime_m==pytest.approx(.05905)
    assert r.section.As_bottom_m2==pytest.approx(.001530)
    assert ck(r,'spacing:bottom').capacity==pytest.approx((.4-2*(.04+.0095+.0254/2))/2-.0254)
    assert ck(r,'U1:PM').capacity==pytest.approx(pure_capacity_independent(p),rel=1e-9)
    assert ck(r,'U2:PM').capacity==pytest.approx(pure_capacity_independent(p,True),rel=1e-9)
    # Equilibrio refinado: 1e-9 de precisión aritmética contra solver independiente.
    vc=.17*sqrt(21)*400*527.8/1000
    vs=(2*71)*420*527.8/150/1000
    assert ck(r,'U1:V').capacity==pytest.approx(.85*(vc+vs),rel=1e-10)
    assert ck(r,'minimum_moment:bottom').demand==pytest.approx(1.2*.62*sqrt(21)*.4*.6**2/6*1000)
    assert r.section_status==S.PASS
    assert r.overall_status==S.NOT_VERIFIED and not r.complete_beam_design


def test_capacity_uses_moment_sign_and_actual_asymmetric_bars():
    p=layout_payload();p['actions'][1]['Mu_kNm']=-180
    r=run(p)
    assert ck(r,'U1:PM').status==S.PASS
    assert ck(r,'U2:PM').status==S.FAIL
    assert r.overall_status==S.FAIL


@pytest.mark.parametrize('change',[
    lambda p:p['bottom'].update(count=12),lambda p:p.update(b_m=.12),
    lambda p:p.update(h_m=.13),lambda p:p.update(aggregate_max_mm=90),
    lambda p:p.update(exposure='CONTRA_SUELO'),
])
def test_unbuildable_geometry_no_fictitious_scene(change):
    p=layout_payload();change(p);r=run(p)
    assert not r.geometry_valid and not r.bars and r.section is None
    assert r.overall_status==S.FAIL
    assert not any(c.id=='U1:PM' for c in r.checks)


def test_stirrup_spacing_and_closed_shape_enforced():
    p=layout_payload();p['stirrup_spacing_m']=.5;p['closed_stirrups']=False
    r=run(p)
    assert ck(r,'U1:stirrup_spacing').status==S.FAIL
    assert ck(r,'closed_stirrups').status==S.FAIL
    assert r.overall_status==S.FAIL


def test_large_shear_does_not_pass_by_adding_unlimited_stirrups():
    p=layout_payload();p['actions'][0]['Vu_kN']=2000;p['stirrup_spacing_m']=.01
    r=run(p)
    assert ck(r,'U1:V').status==S.FAIL


@pytest.mark.parametrize('axial',[-100,100])
def test_axial_moment_computed_but_axial_shear_is_not_claimed(axial):
    p=layout_payload();p['actions'][0]['Pu_kN']=axial
    r=run(p)
    assert ck(r,'U1:PM').calculated
    assert ck(r,'U1:V_axial').status==S.NOT_VERIFIED
    assert not any(c.id=='U1:V' for c in r.checks)
    assert r.overall_status!=S.PASS


def test_tensile_axial_over_capacity_is_finite_fail():
    p=layout_payload();p['actions'][0]['Pu_kN']=-10000
    r=run(p)
    assert ck(r,'U1:PM').status==S.FAIL
    assert 'Infinity' not in r.model_dump_json()


@pytest.mark.parametrize('change',[lambda p:p.update(clear_span_m=2),lambda p:p.update(deep_beam_effects=True)])
def test_deep_beam_does_not_use_slender_capacity(change):
    p=layout_payload();change(p);r=run(p)
    assert ck(r,'deep_beam_scope').status==S.NOT_VERIFIED
    assert not any(c.id=='U1:PM' for c in r.checks)


def test_api_roundtrip_and_missing_fields():
    p=layout_payload();client=TestClient(app)
    reply=client.post('/api/beam-layout/check',json=p)
    assert reply.status_code==200
    r=BeamLayoutResult.model_validate(reply.json())
    assert r==run(p)
    assert r==BeamLayoutResult.model_validate_json(r.model_dump_json())
    for c,t in zip(r.checks,r.trace.entries,strict=True):
        assert c.id==t.id and c.equation_substituted==t.equation_substituted and c.status==t.status
    del p['aggregate_max_mm']
    reply=client.post('/api/beam-layout/check',json=p)
    assert reply.status_code==422 and reply.json()['detail'][0]['loc']==['body','aggregate_max_mm']


@pytest.mark.parametrize('change',[
    lambda p:p.update(fyt_MPa=500),lambda p:p['top'].update(count=2.5),
    lambda p:p.update(b_m=float('nan')),lambda p:p.update(stirrup_spacing_m=0),
    lambda p:p['actions'].append(deepcopy(p['actions'][0])),lambda p:p['bottom'].update(designation='8"'),
    lambda p:p.update(units='tonf'),lambda p:p.update(d_m=.55),
])
def test_input_not_coerced_or_silently_defaulted(change):
    p=layout_payload();change(p)
    with pytest.raises(ValidationError):BeamLayoutRequest.model_validate(p)


def test_ductility_blocks_excess_steel_even_if_capacity_passes():
    p=layout_payload();p.update(b_m=1,h_m=.3);p['bottom']['count']=10
    p['actions']=p['actions'][:1];p['actions'][0].update(Mu_kNm=20,Vu_kN=5)
    r=run(p)
    assert ck(r,'U1:PM').status==S.PASS
    assert ck(r,'U1:ductility').status==S.FAIL


def test_minimum_cracking_strength_compares_design_capacity_with_phi():
    p=layout_payload();p['bottom']=dict(designation='3/4"',count=2);p['bottom_cover_m']=.20
    p['actions'][0].update(Mu_kNm=1,Vu_kN=5)
    r=run(p)
    assert ck(r,'minimum_area:bottom').status==S.PASS
    assert ck(r,'minimum_moment:bottom').status==S.FAIL
    assert r.overall_status==S.FAIL


def test_nonconverged_equilibrium_never_passes(monkeypatch):
    import engine.reinforcement.beam_layout as module
    original=module.check_commercial_section
    def mutated(*args):
        r,_=original(*args)
        return r,False
    monkeypatch.setattr(module,'check_commercial_section',mutated)
    r=run(layout_payload())
    assert ck(r,'U1:PM').status==S.NOT_VERIFIED
    assert r.section_status==S.NOT_VERIFIED


def test_beam_memory_preserves_checks_and_coordinates():
    from html import escape
    p=layout_payload();p['section_id']='<script>x</script>'
    client=TestClient(app);r=run(p)
    html=client.post('/api/beam-layout/report',json=p)
    assert html.status_code==200 and 'No constituye armado completo' in html.text
    assert '<script>x</script>' not in html.text
    for c in r.checks:
        assert escape(c.equation_substituted) in html.text
    for b in r.bars:
        assert f'<td>{b.x_m:.6g}</td><td>{b.z_from_top_m:.6g}</td>' in html.text
