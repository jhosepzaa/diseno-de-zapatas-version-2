"""Oráculos independientes de reparto, proyección y extremos; no se cambia el solver."""
from copy import deepcopy
from math import pi,hypot
from pathlib import Path
import json
import pytest
from fastapi.testclient import TestClient
from api.server import app
from engine.visualization.steel_detail import SteelScene,SteelChoice,spread_group,beam_scene,transfer_scene
from engine.reinforcement.beam_layout import BeamLayoutRequest,check_beam_layout
from engine.domain.column_transfer import ColumnTransferRequest
from engine.foundation.column_transfer import check_column_transfer
from tests.test_beam_layout import layout_payload
from tests.test_column_transfer_hooks import hooked
ROOT=Path(__file__).resolve().parents[1]


def synthetic(**kwargs):
    scene=SteelScene(source_key='ref',alternative_id='A',source_status='NO VERIFICADO')
    params=dict(id='X',label='X',choices=[SteelChoice(key='bar',designation='ref',diameter_m=.02,count=11,nominal_spacing_m=.2,source_status='PASS')],selection=None,
        axis='X',span=3.,width=2.,cover=.075,z=.085,h=.5,source_d=.415)
    params.update(kwargs);spread_group(scene,**params);return scene


def test_uniform_distribution_preserves_count_diameter_and_free_cover_independent():
    scene=synthetic();group=scene.groups[0]
    assert group.count==11 and len(scene.paths)==11
    assert group.nominal_spacing_m==.2
    assert group.physical_spacing_m==pytest.approx(.183)
    assert scene.paths[0].points==[(-1.425,-.915,.085),(1.425,-.915,.085)]
    assert scene.paths[-1].points[0][1]==pytest.approx(.915)
    assert group.total_length_m==pytest.approx(31.35)
    assert not scene.complete_detail and scene.source_status=='NO VERIFICADO'
    assert all(p.diameter_m==.02 and p.length_m==2.85 for p in scene.paths)


@pytest.mark.parametrize('mode',['width','span','z','count','collision'])
def test_impossible_geometry_never_produces_paths(mode):
    data={'width':dict(width=.15),'span':dict(span=.15),'z':dict(z=.07),'count':dict(choices=[SteelChoice(key='bad',designation='ref',diameter_m=.02,count=1,source_status='PASS')]),'collision':dict(width=.2)}[mode]
    s=synthetic(**data);assert not s.paths and not s.groups[0].drawable


def test_no_layer_order_has_no_invented_z():
    s=synthetic(z=None);assert not s.paths and 'orden' in s.groups[0].notes[0]


def test_unknown_choice_is_an_error_not_fallback():
    with pytest.raises(ValueError,match='inexistente'):synthetic(selection='invented')


@pytest.mark.parametrize('axis',['X','Y'])
def test_axes_transposed_without_resizing(axis):
    s=synthetic(axis=axis)
    p=s.paths[0]
    assert abs(p.points[1][0 if axis=='X' else 1]-p.points[0][0 if axis=='X' else 1])==pytest.approx(2.85)


@pytest.mark.parametrize('side,sign',[('support',-1),('supported',1)])
@pytest.mark.parametrize('termination,angle,tail',[('GANCHO_90',pi/2,.3048),('GANCHO_180',pi,.1016)])
def test_hook_coordinates_and_analytic_length_independent(side,sign,termination,angle,tail):
    p=hooked(termination,side);r=check_column_transfer(ColumnTransferRequest.model_validate(p))
    before=r.model_dump_json();s=transfer_scene(r);assert r.model_dump_json()==before
    path=next(p for p in s.paths if p.id=='L0:'+side)
    radius=.0889
    assert path.length_m==pytest.approx(.6+radius*angle+tail)
    assert max(sign*q[2] for q in path.points)==pytest.approx(.6889)
    direction=-1 if side=='support' else 1
    origin=(p['bars'][0]['x_m'],p['bars'][0]['y_m'])
    assert path.points[0]==(*origin,0)
    expected_dx=direction*(radius+tail if angle<pi else 2*radius)
    assert path.points[-1][0]-origin[0]==pytest.approx(expected_dx)
    assert path.points[-1][2]==pytest.approx(sign*(.6889 if angle<pi else .6-tail))


def test_hook_failure_and_missing_termination_omit_only_that_side():
    p=hooked();p['bars'][0]['support_anchor']['hook']['tail_length_m']=1
    s=transfer_scene(check_column_transfer(ColumnTransferRequest.model_validate(p)))
    assert not any(q.id=='L0:support' for q in s.paths)
    p=hooked();p['bars'][0]['support_anchor'].pop('hook')
    s=transfer_scene(check_column_transfer(ColumnTransferRequest.model_validate(p)))
    assert not any(q.id=='L0:support' for q in s.paths)


def test_c4_geometry_reuses_positions_exactly_and_does_not_invent_anchors():
    r=check_beam_layout(BeamLayoutRequest.model_validate(layout_payload()));before=r.model_dump_json();s=beam_scene(r)
    assert r.model_dump_json()==before and not s.complete_detail
    assert len(s.paths)==6
    for p,b in zip(s.paths,r.bars):
        assert p.points==[(0,b.x_m,.6-b.z_from_top_m),(4,b.x_m,.6-b.z_from_top_m)]
        assert p.diameter_m==b.diameter_mm/1000 and p.length_m==4
    assert any('Estribos' in n for n in s.notes)


def test_invalid_c4_never_publishes_bars():
    p=layout_payload();p['b_m']=.15
    r=check_beam_layout(BeamLayoutRequest.model_validate(p));assert not r.geometry_valid
    assert not beam_scene(r).paths


@pytest.fixture(scope='module')
def client():return TestClient(app)
def source(typ):return json.loads((ROOT/f'docs/contratos/c3_c4_ciclo2/{typ}_contexto_entrada.json').read_text(encoding='utf-8-sig'))


@pytest.mark.parametrize('typ,id',[('aislada','ALT-001'),('combinada','COMB-001'),('conectada','CONN-001')])
def test_actual_proposals_and_unknown_alternative_contract(client,typ,id):
    body={'source':source(typ),'alternative_id':id,'combined_bottom_order':'LONGITUDINAL_ABAJO'}
    response=client.post('/api/reinforcement/proposal',json=body);assert response.status_code==200,response.text
    s=response.json();assert s['paths'] and s['alternative_id']==id and s['complete_detail'] is False
    assert all(g['physical_spacing_m']>0 for g in s['groups'] if g['drawable'])
    assert client.post('/api/reinforcement/proposal',json={**body,'alternative_id':'UNKNOWN'}).status_code==422
    assert client.post('/api/reinforcement/proposal',json={**body,'calculation_key':'old'}).status_code==422
    assert client.post('/api/reinforcement/proposal',json={**body,'choices':{'absent':'none'}}).status_code==422


@pytest.mark.parametrize('order',[None,'LONGITUDINAL_ABAJO','TRANSVERSAL_ABAJO'])
def test_combined_explicit_order_and_physical_layers(client,order):
    r=client.post('/api/reinforcement/proposal',json={'source':source('combinada'),'alternative_id':'COMB-001','combined_bottom_order':order})
    assert r.status_code==200,r.text;s=r.json();groups={g['id']:g for g in s['groups']}
    if order is None:
        assert not groups['long:inferior']['drawable'] and not groups['strip:C1']['drawable']
        assert groups['long:superior']['drawable']
    else:
        assert groups['long:inferior']['drawable'] and groups['strip:C2']['drawable']
        assert not groups['strip:C1']['drawable']  # Columna al borde: no se recorta ni se traslada su franja automáticamente.
        paths={p['group']:p for p in s['paths']}
        low=paths['long:inferior']['points'][0][2];cross=paths['strip:C2']['points'][0][2]
        assert (low<cross)==(order=='LONGITUDINAL_ABAJO')
        assert any('d de la propuesta' in n for g in groups.values() for n in g['notes'])


def test_reordered_combined_columns_keep_groups_attached_by_label(client):
    original=source('combinada');reordered=deepcopy(original);reordered['design']['columns'].reverse()
    # El canonicalizador conserva identidad al reordenar el mismo modelo nativo.
    a=client.post('/api/reinforcement/proposal',json={'source':original,'alternative_id':'COMB-001','combined_bottom_order':'LONGITUDINAL_ABAJO'})
    b=client.post('/api/reinforcement/proposal',json={'source':reordered,'alternative_id':'COMB-001','combined_bottom_order':'LONGITUDINAL_ABAJO'})
    if b.status_code==200:
        assert a.json()['source_key']==b.json()['source_key']
        assert {p['id']:p['points'] for p in a.json()['paths']}=={p['id']:p['points'] for p in b.json()['paths']}
        assert {g['id'] for g in b.json()['groups']}=={g['id'] for g in a.json()['groups']}
    else:assert b.status_code==422  # El modelo nativo puede rechazar el origen reordenado.


def test_isolated_choice_key_is_revalidated_and_spacing_is_not_nominal(client):
    body={'source':source('aislada'),'alternative_id':'ALT-001'}
    a=client.post('/api/reinforcement/proposal',json=body).json();g=a['groups'][0]
    assert g['physical_spacing_m']!=g['nominal_spacing_m']
    assert client.post('/api/reinforcement/proposal',json={**body,'choices':{g['id']:'bad'}}).status_code==422
    if len(g['choices'])>1:
        selected=g['choices'][1]
        b=client.post('/api/reinforcement/proposal',json={**body,'choices':{g['id']:selected['key']}})
        assert b.status_code==200,b.text
        target=next(x for x in b.json()['groups'] if x['id']==g['id'])
        assert target['count']==selected['count'] and target['diameter_m']==selected['diameter_m']


@pytest.mark.parametrize('route,payload',[('/api/column-transfer/scene',lambda:hooked()),('/api/beam-layout/scene',layout_payload)])
def test_detail_api_geometry_and_status_stay_explicit(client,route,payload):
    response=client.post(route,json=payload());assert response.status_code==200,response.text
    assert response.json()['complete_detail'] is False and response.json()['paths']


def test_edge_strip_can_be_declared_inside_without_changing_analytic_result(client):
    body={'source':source('combinada'),'alternative_id':'COMB-001','combined_bottom_order':'LONGITUDINAL_ABAJO'}
    a=client.post('/api/reinforcement/proposal',json=body).json()
    group=next(g for g in a['groups'] if g['id']=='strip:C1')
    assert not group['drawable']
    declared={group['id']:group['suggested_center_m']}
    b=client.post('/api/reinforcement/proposal',json={**body,'strip_centers_m':declared}).json()
    target=next(g for g in b['groups'] if g['id']==group['id'])
    assert target['drawable'] and target['count']==group['count']
    assert b['source_status']==a['source_status'] and b['source_key']==a['source_key']
    assert any('requieren revisión' in n for n in target['notes'])


@pytest.mark.parametrize('typ',['aislada','combinada','conectada'])
def test_associated_scene_reuses_exact_selection_and_rejects_wrong_support(client,typ):
    body=json.loads((ROOT/f'docs/contratos/c3_c4_ciclo2/{typ}_asociada_entrada.json').read_text(encoding='utf-8-sig'))
    good=client.post('/api/column-transfer/associated/scene',json=body)
    assert good.status_code==200,good.text
    body['selection']['support_key']='unknown'
    bad=client.post('/api/column-transfer/associated/scene',json=body)
    assert bad.status_code==200,bad.text
    assert bad.json()['paths']==[] and bad.json()['source_status']!='PASS'


def test_graphic_report_has_three_views_and_escapes_user_text(client):
    p=layout_payload();p['section_id']='<script>alert(1)</script>'
    r=client.post('/api/beam-layout/detail-report',json=p)
    assert r.status_code==200 and r.text.count('<svg ')==3
    assert r.text.count('<circle ')==6
    assert '<script>' not in r.text and '&lt;script&gt;' in r.text
    assert 'NO ES PLANO DE CONSTRUCCION' in r.text


@pytest.mark.parametrize('typ,id,field',[('combinada','COMB-001','longitudinal_direction'),('conectada','CONN-001','longitudinal_axis')])
def test_native_y_orientation_keeps_physical_groups_inside_their_footprints(client,typ,id,field):
    src=source(typ)
    if typ=='combinada':
        src['design']['search'][field]='Y'
        for col in src['design']['columns']:
            col['bx_m'],col['by_m']=col['by_m'],col['bx_m']
            for c in col['combinations']:
                c['Mx_kNm'],c['My_kNm']=c['My_kNm'],c['Mx_kNm']
                c['Hx_kN'],c['Hy_kN']=c['Hy_kN'],c['Hx_kN']
    else:
        src['design'][field]='Y'
        src['design']['anchor']['edge']='Y_MIN'
    response=client.post('/api/reinforcement/proposal',json={'source':src,'alternative_id':id,'combined_bottom_order':'LONGITUDINAL_ABAJO'})
    assert response.status_code==200,response.text
    data=response.json();assert data['paths']
    for path in data['paths']:
        if typ=='combinada':solid=next(s for s in data['solids'] if s['id']=='footing')
        else:solid=next(s for s in data['solids'] if s['id']==path['group'].split(':')[0]+'_footing')
        for point in path['points']:
            for i,name in enumerate(['x','y','z']):
                assert abs(point[i]-solid['box']['center'][name])<=solid['box']['size'][name]/2+1e-10
