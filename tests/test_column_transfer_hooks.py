"""Ganchos C3: esperados literales independientes y geometría de cada lado."""
from copy import deepcopy
from math import sqrt
import pytest
from tests.test_column_transfer import transfer_payload,run,check
from engine.results.status import CheckStatus as S


def hooked(termination='GANCHO_90',side='support'):
    p=transfer_payload();p['actions'][0]['P_kN']=-200
    p['bars'][0][side+'_anchor'].update(termination=termination,hook=dict(
        bend_axis='X',bend_sign='-',inside_bend_diameter_mm=152.4,
        straight_before_bend_m=.6,tail_length_m=.3048 if termination=='GANCHO_90' else .1016,
        exposure='CONTRA_SUELO' if side=='support' else 'PROTEGIDO',
        clear_cover_m=.075 if side=='support' else .04))
    if side=='supported':
        p['bars'][0][side+'_anchor']['hook']['bend_sign']='+'
        if termination=='GANCHO_90':p['geometry']['column_x_m']=1
    return p


@pytest.mark.parametrize('side,fc',[('support',28),('supported',21)])
def test_180_hook_development_at_each_side_independent(side,fc):
    p=hooked('GANCHO_180',side);r=run(p)
    c=check(r,'anchor:L0:'+side)
    expected=max(.24*420/sqrt(fc)*.0254,8*.0254,.15)
    assert c.demand==pytest.approx(expected,rel=1e-10)
    assert c.capacity==pytest.approx(.6+(.1524+.0254)/2+.0254/2)
    assert c.status==S.PASS and r.overall_status==S.PASS


def test_90_hook_passes_with_valid_geometry_and_other_side_straight():
    r=run(hooked())
    assert check(r,'anchor:L0:support').status==S.PASS
    assert check(r,'anchor:L0:supported').status==S.PASS
    assert r.overall_status==S.PASS


@pytest.mark.parametrize('mode,checkid',[
    ('bend','bend'),('tail','tail'),('no_space','fit'),('projection','projection'),('cover','cover_declared')])
def test_hook_geometry_limits_fail_independently(mode,checkid):
    p=hooked();a=p['bars'][0]['support_anchor'];h=a['hook']
    if mode=='bend':h['inside_bend_diameter_mm']=150
    if mode=='tail':h['tail_length_m']=.30
    if mode=='no_space':h['tail_length_m']=1
    if mode=='projection':a['available_m']=.69
    if mode=='cover':h['clear_cover_m']=.074
    r=run(p)
    assert check(r,'anchor:L0:support:'+checkid).status==S.FAIL
    assert r.overall_status==S.FAIL


def test_missing_hook_geometry_remains_explicit_information_gap():
    p=hooked();p['bars'][0]['support_anchor'].pop('hook')
    r=run(p);c=check(r,'anchor:L0:support')
    assert c.status==S.NOT_VERIFIED and c.missing_data and c.open_tbd is None


def test_actual_embedment_not_empty_available_concrete_controls_development():
    p=hooked();p['bars'][0]['support_anchor']['hook']['straight_before_bend_m']=.2
    r=run(p);c=check(r,'anchor:L0:support')
    assert c.status==S.FAIL and c.capacity==pytest.approx(.3016)
    assert p['bars'][0]['support_anchor']['available_m']==1.1


def test_180_tail_cannot_return_across_interface():
    p=hooked('GANCHO_180');p['bars'][0]['support_anchor']['hook']['tail_length_m']=.7
    assert check(run(p),'anchor:L0:support:tail_side').status==S.FAIL


def test_reversal_demands_compression_of_straight_segment_without_hook_credit():
    p=hooked();p['bars'][0]['support_anchor']['hook']['straight_before_bend_m']=.42
    p['actions'].append(dict(p['actions'][0],name='U2',P_kN=1000))
    r=run(p)
    assert check(r,'anchor:L0:support').status==S.PASS
    c=check(r,'anchor:L0:support:compression')
    assert c.demand==pytest.approx(max(.24*420/sqrt(28)*.0254,.043*420*.0254,.2))
    assert c.status==S.FAIL


def test_compression_only_does_not_treat_hook_as_compression_anchorage():
    p=hooked();p['actions'][0]['P_kN']=1000
    r=run(p)
    assert check(r,'anchor:L0:support').status==S.INFO
    assert check(r,'anchor:L0:support:compression').status==S.PASS
    assert r.overall_status==S.PASS


def test_intersecting_bar_envelopes_never_demonstrate_clearance():
    p=hooked();p['bars'][0]['support_anchor']['hook']['bend_sign']='+'
    r=run(p)
    entries=[c for c in r.checks if ':clearance:' in c.id]
    assert entries and all(c.status==S.NOT_VERIFIED for c in entries)
    assert r.overall_status==S.NOT_VERIFIED


def test_hook_on_both_sides_keeps_independent_concrete_strengths():
    p=hooked('GANCHO_180','supported')
    p['bars'][0]['support_anchor']=deepcopy(p['bars'][0]['supported_anchor'])
    p['bars'][0]['support_anchor'].update(available_m=1.1)
    p['bars'][0]['support_anchor']['hook'].update(exposure='CONTRA_SUELO',clear_cover_m=.075)
    r=run(p)
    assert r.overall_status==S.PASS
    assert check(r,'anchor:L0:supported').demand>check(r,'anchor:L0:support').demand


def test_hook_detail_on_straight_termination_is_rejected():
    from pydantic import ValidationError
    from engine.domain.column_transfer import ColumnTransferRequest
    p=hooked();p['bars'][0]['support_anchor']['termination']='RECTA_CONTINUA'
    with pytest.raises(ValidationError,match='geometría de gancho'):
        ColumnTransferRequest.model_validate(p)


def test_high_fc_cap_and_150mm_minimum_are_not_reduced():
    p=hooked('GANCHO_180')
    p['materials'].update(fc_support_MPa=100,fy_MPa=200)
    b=p['bars'][0];b['designation']='3/8"'
    b['support_anchor']['hook'].update(inside_bend_diameter_mm=57,tail_length_m=.065)
    r=run(p);c=check(r,'anchor:L0:support')
    assert c.demand==pytest.approx(max(.24*200/7.3*.0095,8*.0095,.15),rel=1e-10)
    assert c.demand==.15


def test_hook_api_roundtrip_and_memory_preserve_projected_embedment():
    from fastapi.testclient import TestClient
    from api.server import app
    client=TestClient(app);p=hooked()
    response=client.post('/api/column-transfer/check',json=p)
    assert response.status_code==200,response.text
    data=response.json();c=next(c for c in data['checks'] if c['id']=='anchor:L0:support')
    assert c['capacity']==pytest.approx(.7016)
    report=client.post('/api/column-transfer/report',json=p)
    assert report.status_code==200 and '0.7016' in report.text and '0.3048' in report.text
