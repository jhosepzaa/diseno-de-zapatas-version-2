"""Oráculos analíticos independientes C3: SI, tolerancia 1e-10 solo aritmética.
No usa funciones productivas para calcular los valores esperados.
"""
from copy import deepcopy
from html import escape
from math import sqrt
import json
import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from api.server import app
from engine.domain.column_transfer import ColumnTransferRequest, ColumnTransferResult
from engine.foundation.column_transfer import check_column_transfer, bearing_geometry
from engine.results.status import CheckStatus as S


def transfer_payload():
    bars=[]
    for i,(x,y) in enumerate([(-.12,-.12),(-.12,.12),(.12,-.12),(.12,.12)]):
        bars.append(dict(id=f'L{i}',designation='1"',coating='SIN_TRATAMIENTO',x_m=x,y_m=y,role='LONGITUDINAL',
            supported_anchor=dict(termination='RECTA_CONTINUA',available_m=1.4),
            support_anchor=dict(termination='RECTA_CONTINUA',available_m=1.1)))
    return dict(foundation_type='aislada',interface_id='C1',alternative_id='caso-analitico',element_type='COLUMNA',
        construction='EN_OBRA',fixed_base=False,
        geometry=dict(column_x_m=.4,column_y_m=.4,support_x_m=2,support_y_m=2,support_depth_m=1.2,
            supported_height_m=2,offset_x_m=0,offset_y_m=0,bottom_clear_cover_m=.075),
        materials=dict(fc_supported_MPa=21,fc_support_MPa=28,fy_MPa=420,concrete_type='NORMAL'),bars=bars,
        actions=[dict(name='U1',type='FACTORIZADA',P_kN=1000,Mx_kNm=0,My_kNm=0,Hx_kN=0,Hy_kN=0,includes_seismic_loads=False)])


def add_friction(p):
    for i,(x,y) in enumerate([(0,-.12),(0,.12),(-.12,0),(.12,0)]):
        b=deepcopy(p['bars'][0]); b.update(id=f'F{i}',designation='1/2"',x_m=x,y_m=y,role='FRICCION')
        p['bars'].append(b)
    p['surface']=dict(kind='NO_RUGOSA',clean_and_laitance_free=True,specified_in_construction_documents=True)
    return p


def run(p):
    return check_column_transfer(ColumnTransferRequest.model_validate(p))


def check(r, id):
    return next(c for c in r.checks if c.id==id)


@pytest.mark.parametrize('typology',['aislada','combinada','conectada'])
def test_concentric_controlled_compression_and_two_surfaces(typology):
    p=transfer_payload(); p['foundation_type']=typology
    r=run(p)
    # Cuatro barras de catálogo de 510 mm²; no llamamos al catálogo productivo.
    ac=.4*.4*1e6-4*510
    assert check(r,'U1:bearing_supported').capacity==pytest.approx(.7*.85*21*ac/1000,rel=1e-10)
    assert check(r,'U1:bearing_support').capacity==pytest.approx(.7*.85*28*ac*2/1000,rel=1e-10)
    assert check(r,'minimum_steel').demand==pytest.approx(800)
    assert r.overall_status==S.PASS and r.verified and r.compliant
    assert r.foundation_compliance_assessed is False
    assert check(r,'U1:shear_friction').applicable is False
    assert check(r,'anchor:L0:supported').demand==pytest.approx(max(.24*420*.0254/sqrt(21),.043*420*.0254,.2),rel=1e-10)


def test_tension_plus_vector_shear_independent_oracle():
    p=add_friction(transfer_payload()); p['actions'][0].update(P_kN=-200,Hx_kN=-60,Hy_kN=80)
    r=run(p)
    assert r.overall_status==S.PASS
    assert check(r,'U1:tension_steel').capacity==pytest.approx(.9*420*2040/1000)
    c=check(r,'U1:shear_friction')
    assert c.demand==100
    assert c.capacity==pytest.approx(.85*516*420*.6/1000,rel=1e-10)
    # Fricción nunca consume el acero que ya se usó para transmitir tracción.
    assert c.inputs['Avf_mm2']==516
    assert check(r,'anchor:L0:supported').demand==pytest.approx(420*.0254/(1.1*sqrt(21)*(0.06/.0254)),rel=1e-10)
    assert check(r,'U1:bearing').applicable is False


@pytest.mark.parametrize('sign',[-1,1])
def test_shear_signs_and_axial_concurrency(sign):
    p=add_friction(transfer_payload()); p['actions'][0].update(Hx_kN=60*sign,Hy_kN=80*sign)
    r=run(p)
    assert r.overall_status==S.PASS
    assert check(r,'U1:shear_friction').demand==100


def test_shear_requires_additional_steel_not_longitudinal_reuse():
    p=transfer_payload(); p['actions'][0].update(P_kN=-200,Hx_kN=1)
    p['surface']=dict(kind='NO_RUGOSA',clean_and_laitance_free=True,specified_in_construction_documents=True)
    r=run(p)
    assert check(r,'U1:tension_steel').status==S.PASS
    assert check(r,'U1:shear_friction').status==S.FAIL
    assert check(r,'U1:shear_friction').capacity==0 and check(r,'U1:shear_friction').ratio is None
    json.loads(r.model_dump_json())


def test_insufficient_tension_while_other_checks_pass():
    p=transfer_payload(); p['actions'][0]['P_kN']=-800
    r=run(p)
    assert r.overall_status==S.FAIL
    assert [c.id for c in r.checks if c.status==S.FAIL]==['U1:tension_steel']


def test_excess_compression_not_disguised_as_bearing_pass():
    p=transfer_payload(); p['actions'][0]['P_kN']=4000
    r=run(p)
    c=check(r,'U1:compression_steel')
    assert c.demand==pytest.approx(4000-.7*.85*21*(160000-2040)/1000)
    assert c.status==S.FAIL and r.overall_status==S.FAIL
    assert check(r,'U1:compression_detail').status==S.NOT_VERIFIED


def test_compression_excess_capacity_alone_does_not_prove_confinement():
    p=transfer_payload(); p['actions'][0]['P_kN']=2100
    r=run(p)
    assert check(r,'U1:compression_steel').status==S.PASS
    assert r.overall_status==S.NOT_VERIFIED


@pytest.mark.parametrize('side',['support','supported'])
def test_development_fails_each_side(side):
    p=transfer_payload(); p['actions'][0]['P_kN']=-100
    p['bars'][0][side+'_anchor']['available_m']=.1
    r=run(p)
    assert r.overall_status==S.FAIL
    assert check(r,'anchor:L0:'+side).status==S.FAIL
    assert check(r,'U1:tension_steel').status==S.PASS


@pytest.mark.parametrize('termination',['GANCHO_90','GANCHO_180','TRASLAPE','MECANICO'])
def test_no_assumed_hook_or_splice_capacity(termination):
    p=transfer_payload(); p['bars'][0]['support_anchor']['termination']=termination
    r=run(p)
    assert r.overall_status==S.NOT_VERIFIED and not r.compliant
    c=check(r,'anchor:L0:support')
    if termination.startswith('GANCHO'):
        assert c.open_tbd is None and c.missing_data
    else:
        assert c.open_tbd=='TBD-C14'


@pytest.mark.parametrize('element,rho',[('COLUMNA',.005),('PEDESTAL',.005),('MURO',.0015)])
def test_minimum_depends_on_supported_element(element,rho):
    p=transfer_payload(); p['element_type']=element; p['bars']=[]
    r=run(p)
    assert check(r,'minimum_steel').demand==pytest.approx(rho*160000)
    assert check(r,'minimum_steel').status==S.FAIL


@pytest.mark.parametrize('field',['fc_supported_MPa','fc_support_MPa','fy_MPa','concrete_type'])
def test_missing_material_never_becomes_pass(field):
    p=transfer_payload(); del p['materials'][field]
    r=run(p)
    assert r.overall_status==S.NOT_VERIFIED
    assert 'materials.'+field in r.missing_data


def test_unknown_bars_differs_from_explicit_no_bars():
    p=transfer_payload(); del p['bars']
    assert run(p).overall_status==S.NOT_VERIFIED
    p['bars']=[]
    assert run(p).overall_status==S.FAIL


@pytest.mark.parametrize('moments',[(20,0),(-20,0),(0,-20),(20,-30)])
def test_combined_action_signs_preserved_and_no_false_pass(moments):
    p=transfer_payload(); p['actions'][0].update(Mx_kNm=moments[0],My_kNm=moments[1])
    r=run(p)
    c=check(r,'U1:combined_actions')
    assert c.inputs['Mx_kNm']==moments[0] and c.inputs['My_kNm']==moments[1]
    assert c.status==S.NOT_VERIFIED and not r.compliant
    assert not any(c.id.startswith('U1:bearing') for c in r.checks)


def test_asymmetric_axial_steel_is_not_treated_as_concentric():
    p=transfer_payload(); p['bars'][0]['x_m']=-.10
    assert run(p).overall_status==S.NOT_VERIFIED


def test_multiple_combinations_keep_identity_and_worst_status():
    p=transfer_payload(); a=deepcopy(p['actions'][0]); a.update(name='U2',P_kN=-800);p['actions'].append(a)
    r=run(p)
    assert r.overall_status==S.FAIL
    assert check(r,'U1:bearing_supported').combination=='U1'
    assert check(r,'U2:tension_steel').combination=='U2'
    assert len({(c.scope,c.id) for c in r.checks})==len(r.checks)


def test_different_concretes_support_can_govern():
    p=transfer_payload(); p['materials'].update(fc_supported_MPa=42,fc_support_MPa=17)
    r=run(p)
    assert check(r,'U1:bearing_support').capacity < check(r,'U1:bearing_supported').capacity


@pytest.mark.parametrize('offset,depth,expected_a2,expected_factor',[(.8,1.2,.16,1),(0,.05,.36,1.5),(0,1.2,4,2)])
def test_a2_is_contained_and_depth_and_edge_limited(offset,depth,expected_a2,expected_factor):
    p=transfer_payload(); p['geometry'].update(offset_x_m=offset,support_depth_m=depth,bottom_clear_cover_m=.02)
    p['bars']=[]
    g=ColumnTransferRequest.model_validate(p).geometry
    _, a2, factor, _=bearing_geometry(g)
    assert a2==pytest.approx(expected_a2) and factor==pytest.approx(expected_factor)


def test_approved_rough_joint_limit_b_governs():
    p=transfer_payload(); p['materials'].update(fc_supported_MPa=42,fc_support_MPa=49)
    p['surface']=dict(kind='RUGOSA',clean_and_laitance_free=True,roughness_mm=6,specified_in_construction_documents=True)
    p['bars']=[]
    for i in range(6):
        for j in range(6):
            p['bars'].append(dict(id=f'F{i}-{j}',designation='1"',coating='SIN_TRATAMIENTO',role='FRICCION',
                x_m=-.15+.06*i,y_m=-.15+.06*j,support_anchor=dict(termination='RECTA_CONTINUA',available_m=1.1),
                supported_anchor=dict(termination='RECTA_CONTINUA',available_m=1.4)))
    p['actions'][0].update(P_kN=0,Hx_kN=1000)
    r=run(p); c=check(r,'U1:shear_friction')
    assert c.inputs['Vn_limit_kN']==pytest.approx(1065.6,rel=1e-10)
    assert c.capacity==pytest.approx(905.76,rel=1e-10) and c.status==S.FAIL


@pytest.mark.parametrize('field,value,status',[('roughness_mm',5,S.FAIL),('roughness_mm',None,S.NOT_VERIFIED),
    ('clean_and_laitance_free',False,S.FAIL),('specified_in_construction_documents',None,S.NOT_VERIFIED)])
def test_preparation_is_mandatory(field,value,status):
    p=add_friction(transfer_payload());p['surface'].update(kind='RUGOSA',roughness_mm=6);p['surface'][field]=value
    p['actions'][0]['Hx_kN']=10
    assert run(p).overall_status==status


@pytest.mark.parametrize('change',[
    lambda p:p['geometry'].update(column_x_m=-1),lambda p:p['geometry'].update(offset_x_m=2),
    lambda p:p['materials'].update(fc_supported_MPa=-21),lambda p:p['actions'][0].update(type='SERVICIO'),
    lambda p:p['actions'][0].update(P_kN=float('nan')),lambda p:p['geometry'].update(support_depth_m=float('inf')),
    lambda p:p['bars'][0]['support_anchor'].update(available_m=-1),
    lambda p:p['bars'][0]['support_anchor'].update(available_m=2),
    lambda p:p['bars'][0].update(x_m=.25),lambda p:p['bars'].append(deepcopy(p['bars'][0])),
    lambda p:p['actions'].append(deepcopy(p['actions'][0])),lambda p:p.update(units='tonf'),
    lambda p:p['bars'][0].update(coating='EPOXICO'),lambda p:p['materials'].update(typo_fc=21),
])
def test_invalid_data_are_rejected(change):
    p=transfer_payload(); change(p)
    with pytest.raises(ValidationError): ColumnTransferRequest.model_validate(p)


def test_contract_api_trace_and_report_are_one_result():
    p=transfer_payload();p['interface_id']='<script>alert(1)</script>'
    client=TestClient(app)
    response=client.post('/api/column-transfer/check',json=p)
    assert response.status_code==200
    r=ColumnTransferResult.model_validate(response.json())
    assert r.model_dump(mode='json')==run(p).model_dump(mode='json')
    html=client.post('/api/column-transfer/report',json=p)
    assert html.status_code==200 and 'INTERFAZ LOCAL' in html.text
    assert '<script>alert(1)</script>' not in html.text
    for c,t in zip(r.checks,r.trace.entries,strict=True):
        assert c.id==t.id and c.status==t.status and c.equation_substituted==t.equation_substituted
        assert c.hypotheses and c.code_reference
        assert escape(c.equation_substituted) in html.text
        assert f'data-check="{escape(c.id)}"' in html.text
    assert ColumnTransferResult.model_validate_json(r.model_dump_json())==r


def test_missing_required_input_api_field_location():
    p=transfer_payload(); del p['actions'][0]['P_kN']
    r=TestClient(app).post('/api/column-transfer/check',json=p)
    assert r.status_code==422
    assert r.json()['detail'][0]['loc']==['body','actions',0,'P_kN']


def test_zero_available_anchor_is_finite_fail():
    p=transfer_payload(); p['bars'][0]['support_anchor']['available_m']=0
    r=run(p); c=check(r,'anchor:L0:support')
    assert c.status==S.FAIL and c.ratio is None
    assert 'Infinity' not in r.model_dump_json()


@pytest.mark.parametrize('construction',['PREFABRICADA','ARTICULADA'])
def test_other_construction_never_passes(construction):
    p=transfer_payload();p['construction']=construction
    assert run(p).overall_status==S.NOT_VERIFIED


def test_seismic_fixed_base_requires_full_tension_development():
    p=transfer_payload();p['fixed_base']=True
    r=run(p)
    assert check(r,'anchor:L0:supported').demand==pytest.approx(420*.0254/(1.1*sqrt(21)*2.5))


def test_interface_pass_does_not_override_rejected_footing():
    # Resultado real histórico de combinada (fallo por otras condiciones), sin mutarlo.
    from engine.domain.column import Column
    from tests.test_combined_footing_phase2 import _col, _layout, _resolver
    columns = [_col("C1",1,1400), _col("C2",7,1400)]
    for col in columns:
        col.placement.column=Column(shape="cuadrada",bx_m=.9,by_m=.9)
    footing=_resolver(_layout(columns=columns),h=.5)
    before=footing.model_dump_json()
    p=transfer_payload();p['foundation_type']='combinada'
    p['geometry'].update(column_x_m=.9,column_y_m=.9,support_x_m=8,support_y_m=3.6,
                         support_depth_m=.5,offset_x_m=-3)
    p['materials'].update(fc_supported_MPa=21,fc_support_MPa=21)
    p['actions'][0]['P_kN']=1960
    p['bars']=[]
    for i,x in enumerate([-.3,-.1,.1,.3]):
        for j,y in enumerate([-.3,-.1,.1,.3]):
            p['bars'].append(dict(id=f'L{i}-{j}',designation='3/4"',coating='SIN_TRATAMIENTO',role='LONGITUDINAL',
                x_m=x,y_m=y,support_anchor=dict(termination='RECTA_CONTINUA',available_m=.425),
                supported_anchor=dict(termination='RECTA_CONTINUA',available_m=1.4)))
    local=run(p)
    assert local.overall_status==S.PASS and not local.foundation_compliance_assessed
    assert footing.overall_status==S.FAIL and footing.model_dump_json()==before


def test_low_strength_concrete_is_not_conforming():
    p=transfer_payload();p['materials']['fc_supported_MPa']=10
    assert run(p).overall_status==S.FAIL


def test_asymmetric_friction_distribution_is_pending():
    p=add_friction(transfer_payload());p['bars'][-1]['x_m']=.13;p['actions'][0]['Hx_kN']=10
    assert run(p).overall_status==S.NOT_VERIFIED


def test_oracle_detects_mutated_bearing_amplification(monkeypatch):
    import engine.foundation.column_transfer as module
    original=module.bearing_geometry
    def mutated(g):
        a1,a2,k,edge=original(g)
        return a1,a2,1,edge
    monkeypatch.setattr(module,'bearing_geometry',mutated)
    with pytest.raises(AssertionError):test_concentric_controlled_compression_and_two_surfaces('aislada')


def test_oracle_detects_omitted_development_check(monkeypatch):
    import engine.foundation.column_transfer as module
    monkeypatch.setattr(module,'_anchor_checks',lambda *args:None)
    with pytest.raises(AssertionError):test_development_fails_each_side('support')


def test_seismic_anchorage_does_not_certify_missing_seismic_detail():
    p=transfer_payload();p['actions'][0]['includes_seismic_loads']=True
    r=run(p)
    assert check(r,'anchor:L0:supported').status==S.PASS
    assert check(r,'seismic_detail').status==S.NOT_VERIFIED
    assert not r.compliant
