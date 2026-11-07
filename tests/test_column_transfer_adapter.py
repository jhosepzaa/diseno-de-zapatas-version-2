"""Asociación C3: identidad por contenido, integridad de acciones y apoyo real."""
from copy import deepcopy
import json
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from api.server import app
from engine.domain.column_transfer import ColumnTransferRequest
from engine.foundation.column_transfer_adapter import (
    AssociationContext,AssociationElement,AssociationSelection,make_alternative,
    ReceivingSupport,check_associated_transfer,content_key,
)
from engine.results.status import CheckStatus as S
from tests.test_column_transfer import transfer_payload

client=TestClient(app)


def fixture():
    p=transfer_payload();p['alternative_id']=None
    source=AssociationElement(key='element:controlled',label='C-real',source_role='column',actions=p['actions'])
    support=ReceivingSupport(key='support:controlled',element_key=source.key,role='footing',
        **{k:v for k,v in p['geometry'].items() if k not in ('bottom_clear_cover_m','supported_height_m')},fc_support_MPa=28)
    alt=make_alternative('calculation:controlled','ALT-unstable',S.PASS,[support])
    context=AssociationContext(calculation_key='calculation:controlled',foundation_type='aislada',
        elements=[source],alternatives=[alt])
    selection=AssociationSelection(calculation_key=context.calculation_key,alternative_key=alt.key,
                                    element_key=source.key,support_key=support.key)
    return context,selection,p


def evaluate(c,s,p):return check_associated_transfer(c,s,ColumnTransferRequest.model_validate(p))


def test_valid_association_carries_full_provenance():
    c,s,p=fixture();r=evaluate(c,s,p)
    assert r.association_status==S.PASS and r.overall_status==S.PASS
    assert r.verification.request.alternative_id==s.alternative_key
    assert r.provenance['element_label']=='C-real'
    assert r.provenance['combinations']['U1']==content_key('combination',c.elements[0].actions[0])
    assert not r.foundation_compliance_assessed
    assert len(r.trace.entries)==len(r.association_checks)+len(r.verification.trace.entries)
    assert r.trace.entries[0].hypotheses[1].find(s.element_key)>=0


@pytest.mark.parametrize('field',['calculation_key','alternative_key','element_key','support_key'])
def test_unknown_or_stale_keys_never_fall_back(field):
    c,s,p=fixture();s=s.model_copy(update={field:'inexistente'})
    r=evaluate(c,s,p)
    assert r.overall_status==S.FAIL and r.verification is None


@pytest.mark.parametrize('mode',['no_support','multiple_supports','ambiguous_element','ambiguous_alternative'])
def test_missing_or_ambiguous_correspondence_is_not_verified(mode):
    c,s,p=fixture()
    if mode=='no_support':c.alternatives[0].supports=[]
    if mode=='multiple_supports':c.alternatives[0].supports.append(c.alternatives[0].supports[0].model_copy(update={'key':'other'}))
    if mode=='ambiguous_element':c.elements.append(c.elements[0])
    if mode=='ambiguous_alternative':c.alternatives.append(c.alternatives[0])
    r=evaluate(c,s,p)
    assert r.overall_status==S.NOT_VERIFIED and r.verification is None
    if mode=='multiple_supports':assert r.association_checks[0].open_tbd=='TBD-C14'
    if mode=='no_support':assert r.association_checks[0].open_tbd is None


def test_rejected_alternative_never_emits_local_pass():
    c,s,p=fixture();c.alternatives[0].status=S.FAIL
    r=evaluate(c,s,p)
    assert r.association_status==S.FAIL and r.verification is None


def test_unverified_source_remains_visible_despite_local_pass():
    c,s,p=fixture();c.alternatives[0].status=S.NOT_VERIFIED
    r=evaluate(c,s,p)
    assert r.association_status==S.PASS and r.verification.overall_status==S.PASS
    assert r.overall_status==S.NOT_VERIFIED


@pytest.mark.parametrize('path,value',[
    ('offset_x_m',.01),('support_depth_m',1.3),('support_x_m',2.1),('column_y_m',.41)])
def test_geometry_mismatch_blocks_association(path,value):
    c,s,p=fixture();p['geometry'][path]=value
    r=evaluate(c,s,p);assert r.overall_status==S.FAIL and r.verification is None


@pytest.mark.parametrize('change',['P','M','H','seismic','name','material','wall','pedestal','id'])
def test_actions_material_and_element_type_are_not_inferred(change):
    c,s,p=fixture()
    if change in ['P','M','H']:p['actions'][0][{'P':'P_kN','M':'Mx_kNm','H':'Hx_kN'}[change]]+=1
    elif change=='seismic':p['actions'][0]['includes_seismic_loads']=True
    elif change=='name':p['actions'][0]['name']='other'
    elif change=='material':p['materials']['fc_support_MPa']=21
    elif change in ['wall','pedestal']:p['element_type']='MURO' if change=='wall' else 'PEDESTAL'
    else:p['alternative_id']='ALT-unstable'
    assert evaluate(c,s,p).overall_status==S.FAIL


def test_unknown_material_does_not_get_silent_default():
    c,s,p=fixture();p['materials']['fc_support_MPa']=None
    r=evaluate(c,s,p);assert r.overall_status==S.NOT_VERIFIED and r.verification is None


def source_payload(typology):
    req=json.loads(Path('docs/contratos/ejemplos/'+typology+'.zapata.json').read_text(encoding='utf8'))['peticion']
    return dict(foundation_type=typology,design=req)


def associated_payload(source,context,role=None):
    alt=next(a for a in context['alternatives'] if a['status']!='FAIL')
    element=next(e for e in context['elements'] if role is None or e['source_role']==role)
    support=next(s for s in alt['supports'] if s['element_key']==element['key'])
    p=transfer_payload();p.update(alternative_id=None,foundation_type=source['foundation_type'],actions=element['actions'])
    for k in ['column_x_m','column_y_m','support_x_m','support_y_m','support_depth_m','offset_x_m','offset_y_m']:
        p['geometry'][k]=support[k]
    p['materials']['fc_support_MPa']=support['fc_support_MPa']
    for b in p['bars']: b['support_anchor']['available_m']=support['support_depth_m']-.075
    return dict(source=source,selection=dict(calculation_key=context['calculation_key'],alternative_key=alt['key'],
        element_key=element['key'],support_key=support['key']),transfer=p)


@pytest.mark.parametrize('typology',['aislada','combinada','conectada'])
def test_real_api_context_association_and_report(typology):
    source=source_payload(typology)
    response=client.post('/api/column-transfer/association-context',json=source)
    assert response.status_code==200,response.text
    context=response.json();assert context['alternatives']
    req=associated_payload(source,context)
    response=client.post('/api/column-transfer/associated/check',json=req)
    assert response.status_code==200,response.text
    r=response.json();assert r['association_status']=='PASS' and r['verification'] is not None
    assert r['verification']['request']['actions']==context['elements'][0]['actions']
    html=client.post('/api/column-transfer/associated/report',json=req)
    assert html.status_code==200 and req['selection']['alternative_key'] in html.text


def test_reordering_combined_columns_preserves_content_identity():
    source=source_payload('combinada')
    first=client.post('/api/column-transfer/association-context',json=source).json()
    source['design']['columns'].reverse()
    second=client.post('/api/column-transfer/association-context',json=source).json()
    assert first['calculation_key']==second['calculation_key']
    assert {a['key'] for a in first['alternatives']}=={a['key'] for a in second['alternatives']}
    assert {e['key'] for e in first['elements']}=={e['key'] for e in second['elements']}
    req=associated_payload(source,first)
    assert client.post('/api/column-transfer/associated/check',json=req).json()['association_status']=='PASS'


def test_duplicate_native_labels_rejected_explicitly():
    source=source_payload('combinada');source['design']['columns'][1]['label']='C1'
    response=client.post('/api/column-transfer/association-context',json=source)
    assert response.status_code==422 and 'ambigua' in response.text


def test_edited_project_rejects_old_context_even_if_display_id_survives():
    source=source_payload('aislada')
    context=client.post('/api/column-transfer/association-context',json=source).json()
    req=associated_payload(source,context)
    req['source']['design']['project_name']='Editado'
    response=client.post('/api/column-transfer/associated/check',json=req)
    assert response.status_code==200 and response.json()['overall_status']=='FAIL'
    assert response.json()['verification'] is None


def test_connected_uses_original_column_actions_and_explicit_role():
    source=source_payload('conectada')
    ctx=client.post('/api/column-transfer/association-context',json=source).json()
    req=associated_payload(source,ctx,'interior')
    response=client.post('/api/column-transfer/associated/check',json=req).json()
    assert response['association_status']=='PASS'
    expected=next(a for a in source['design']['interior']['combinations'] if a['type']=='FACTORIZADA')
    actual=response['verification']['request']['actions'][0]
    assert actual['P_kN']==expected['P_kN'] and actual['Mx_kNm']==expected['Mx_kNm']
    wrong=next(s['key'] for a in ctx['alternatives'] if a['key']==req['selection']['alternative_key']
               for s in a['supports'] if s['role']=='exterior_footing')
    req['selection']['support_key']=wrong
    assert client.post('/api/column-transfer/associated/check',json=req).json()['overall_status']=='FAIL'


def test_source_units_are_normalized_once_in_engine_mapping():
    source=source_payload('aislada')
    rewrite=client.post('/api/units/rewrite',json=dict(typology='aislada',
        units=dict(force='kN',moment='kN·m',pressure='kPa',strength='MPa',length='cm',unit_weight='kN/m³'),
        request=source['design']))
    assert rewrite.status_code==200,rewrite.text
    source['design']=rewrite.json()['request']
    context=client.post('/api/column-transfer/association-context',json=source)
    assert context.status_code==200,context.text
    data=context.json();support=data['alternatives'][0]['supports'][0]
    assert support['column_x_m']==pytest.approx(.4)
    assert support['support_x_m']==pytest.approx(2)
    req=associated_payload(source,data)
    assert client.post('/api/column-transfer/associated/check',json=req).json()['association_status']=='PASS'


def test_no_client_context_can_override_recomputed_source():
    source=source_payload('aislada')
    context=client.post('/api/column-transfer/association-context',json=source).json()
    req=associated_payload(source,context);req['context']=context
    assert client.post('/api/column-transfer/associated/check',json=req).status_code==422


def test_case_mode_derivation_preserves_original_actions_without_refactoring():
    source=source_payload('aislada');d=source['design']
    d['combinations']=[]
    d['load_cases']=[dict(name='D',kind='CM',P_kN=300,Mx_kNm=10),dict(name='L',kind='CV',P_kN=100,Mx_kNm=-4)]
    d['combination_definitions']=[dict(name='S',type='SERVICIO',factors={'D':1,'L':1}),
        dict(name='U',type='FACTORIZADA',factors={'D':1.4,'L':1.7})]
    context=client.post('/api/column-transfer/association-context',json=source)
    assert context.status_code==200,context.text
    ctx=context.json();action=ctx['elements'][0]['actions'][0]
    assert action['P_kN']==pytest.approx(1.4*300+1.7*100)
    assert action['Mx_kNm']==pytest.approx(1.4*10-1.7*4)
    req=associated_payload(source,ctx)
    assert client.post('/api/column-transfer/associated/check',json=req).json()['association_status']=='PASS'


def test_real_concentric_design_can_pass_local_transfer_without_global_claim():
    source=source_payload('aislada');d=source['design']
    d['search'].update(h_min_m=.8,h_max_m=.8)
    for a in d['combinations']:
        a.update(P_kN=100 if a['type']=='SERVICIO' else 140,Mx_kNm=0,My_kNm=0,Hx_kN=0,Hy_kN=0)
    response=client.post('/api/column-transfer/association-context',json=source)
    assert response.status_code==200,response.text
    req=associated_payload(source,response.json())
    result=client.post('/api/column-transfer/associated/check',json=req)
    assert result.status_code==200,result.text
    data=result.json()
    assert data['association_status']=='PASS' and data['verification']['overall_status']=='PASS'
    assert data['foundation_compliance_assessed'] is False


@pytest.mark.parametrize('place',['design','column','combination','soil'])
def test_new_association_rejects_unsupported_fields_ignored_by_legacy(place):
    source=source_payload('aislada')
    if place=='design':source['design']['supports']=['F1','F2']
    # 2026-11-07 (P12-20): `element_type` ya es un campo del contrato (Fase 12, P12-1: COLUMNA
    # o PLACA), así que no sirve como campo no representado. Se usa uno que sigue sin existir.
    elif place=='column':source['design']['column']['wall_length_m']=3.0
    elif place=='combination':source['design']['combinations'][0]['support_id']='no-existe'
    else:source['design']['soil']['unknown_parameter']=10
    response=client.post('/api/column-transfer/association-context',json=source)
    assert response.status_code==422 and 'campos no representados' in response.text


def test_retired_weights_field_is_accepted_and_ignored_but_not_elsewhere():
    """2026-10-27: los pesos de optimización se retiraron. Un proyecto anterior que todavía
    trae `design.weights` describe el mismo modelo y se acepta; el mismo nombre en otro nivel
    sigue siendo un campo no representado."""
    source=source_payload('aislada')
    source['design']['weights']={'w_concrete_volume':0.35,'w_steel_mass':0.3,'w_max_dimension':0.2,'w_constructive_complexity':0.15}
    sin=source_payload('aislada'); sin['design'].pop('weights',None)
    a=client.post('/api/column-transfer/association-context',json=source)
    b=client.post('/api/column-transfer/association-context',json=sin)
    assert a.status_code==200 and b.status_code==200
    assert a.json()['calculation_key']==b.json()['calculation_key']
    source['design']['soil']['weights']=1
    assert client.post('/api/column-transfer/association-context',json=source).status_code==422
