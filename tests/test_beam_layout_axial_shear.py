"""C4 compresión-cortante: ecuaciones literales, áreas nominales y límites."""
from math import sqrt
from html import escape
import pytest
from fastapi.testclient import TestClient
from api.server import app
from engine.beam.commercial_shear import commercial_shear_demand
from tests.test_beam_layout import layout_payload,run,ck
from engine.results.status import CheckStatus as S


@pytest.mark.parametrize('pu',[1,100,1000,10000,100000])
def test_axial_compression_shear_literal_oracle_and_upper_cap(pu):
    p=layout_payload();p['actions'][0]['Pu_kN']=pu
    r=run(p);c=ck(r,'U1:V')
    d=.5278;vc=min(.17*sqrt(21)*.4*d*1000*(1+pu/(.4*.6*1000*14)),.42*sqrt(21)*.4*d*1000)
    vs=2*71/1e6*420*d/.15*1000
    expected=.85*(vc+min(vs,.66*sqrt(21)*.4*d*1000))
    assert c.capacity==pytest.approx(expected,rel=1e-10)
    assert c.inputs['Vc_kN']==pytest.approx(vc,rel=1e-10)
    assert c.inputs['Pu_kN']==pu and not any(c.id=='U1:V_axial' for c in r.checks)
    assert r.overall_status!=S.PASS


def test_compression_shear_still_requires_confinement_and_anchorage():
    p=layout_payload();p['actions'][0]['Pu_kN']=100
    r=run(p)
    assert ck(r,'U1:V').status==S.PASS
    assert ck(r,'compression_confinement').status==S.NOT_VERIFIED
    assert ck(r,'anchorage_pending').status==S.NOT_VERIFIED
    assert not r.complete_beam_design


def test_avs_uses_concrete_with_same_axial_combination():
    p=layout_payload();p['actions'][0].update(Pu_kN=1000,Vu_kN=300)
    r=run(p)
    vc=.17*sqrt(21)*.4*.5278*1000*(1+1000/(.24*1000*14))
    resistance=max(300/.85-vc,0)/(420*.5278*1000)
    minimum=max(.062*sqrt(21),.35)*.4/420
    assert ck(r,'U1:Avs').demand==pytest.approx(max(resistance,minimum),rel=1e-10)


def test_spacing_limit_uses_provided_stirrups_even_with_small_shear():
    p=layout_payload();p['stirrup_designation']='1/2"';p['stirrup_spacing_m']=.15
    p['actions'][0].update(Vu_kN=1,Pu_kN=100)
    r=run(p)
    # Av=258mm²; estribo de 1/2 cambia también d a 0.5246m; Vs supera umbral, límite d/4.
    assert ck(r,'U1:stirrup_spacing').capacity==pytest.approx((.6-.05-.0127-.0254/2)/4,rel=1e-10)
    assert ck(r,'U1:stirrup_spacing').status==S.FAIL
    assert ck(r,'U1:V').status==S.PASS


def test_zero_axial_keeps_independent_shear_capacity():
    r=run(layout_payload())
    assert ck(r,'U1:V').capacity==pytest.approx(.85*(.17*sqrt(21)*.4*.5278*1000+142/1e6*420*.5278/.15*1000),rel=1e-10)


def test_tension_not_silently_promoted_to_axial_compression_model():
    with pytest.raises(ValueError):commercial_shear_demand(100,.4,.6,.5278,21,420,-1)
    p=layout_payload();p['actions'][0]['Pu_kN']=-1;r=run(p)
    assert ck(r,'U1:V_axial').status==S.NOT_VERIFIED
    assert not any(c.id=='U1:V' for c in r.checks)


def test_api_and_report_preserve_same_compression_capacity():
    client=TestClient(app);p=layout_payload();p['actions'][0]['Pu_kN']=100
    response=client.post('/api/beam-layout/check',json=p)
    assert response.status_code==200
    data=response.json();c=next(c for c in data['checks'] if c['id']=='U1:V')
    entry=next(c for c in data['trace']['entries'] if c['id']=='U1:V')
    assert entry['result_value']==c['capacity']
    html=client.post('/api/beam-layout/report',json=p)
    assert escape(c['equation_substituted']) in html.text


@pytest.mark.parametrize('pu',[0,1000])
def test_nonprestressed_shear_caps_sqrt_fc_as_section_11_1_2(pu):
    actual=commercial_shear_demand(300,.4,.6,.5278,100,420,pu)
    root=8.3
    vc=min(.17*root*.4*.5278*1000*(1+pu/(.4*.6*1000*14)),.42*root*.4*.5278*1000)
    assert actual.Vc_kN==pytest.approx(vc,rel=1e-10)
    assert actual.Vs_max_kN==pytest.approx(.66*root*.4*.5278*1000,rel=1e-10)
    assert actual.fc_for_sqrt_MPa==pytest.approx(8.3**2)
