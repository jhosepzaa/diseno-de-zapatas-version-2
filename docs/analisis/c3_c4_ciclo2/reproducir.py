"""Capturas reales, oráculos literales e integridad del ciclo C3/C4-2.
Desde raíz: py -3 -B docs/analisis/c3_c4_ciclo2/reproducir.py
"""
from pathlib import Path
import sys,json,hashlib,time,subprocess,math
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from fastapi.testclient import TestClient
from api.server import app
from tests.test_column_transfer_adapter import source_payload,associated_payload
from tests.test_column_transfer_hooks import hooked
from tests.test_beam_layout import layout_payload
OUT=Path(__file__).resolve().parent
CONTRACT=ROOT/'docs/contratos/c3_c4_ciclo2';CONTRACT.mkdir(parents=True,exist_ok=True)
client=TestClient(app)

def save(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
def post(path,body):
    response=client.post(path,json=body)
    assert response.status_code==200,(path,response.text)
    return response.json()

timings=[]
for kind in ('aislada','combinada','conectada'):
    source=source_payload(kind)
    t=time.perf_counter();context=post('/api/column-transfer/association-context',source);context_t=time.perf_counter()-t
    req=associated_payload(source,context)
    t=time.perf_counter();result=post('/api/column-transfer/associated/check',req);check_t=time.perf_counter()-t
    assert result['association_status']=='PASS'
    save(CONTRACT/(kind+'_contexto_entrada.json'),source);save(CONTRACT/(kind+'_contexto_salida.json'),context)
    save(CONTRACT/(kind+'_asociada_entrada.json'),req);save(CONTRACT/(kind+'_asociada_salida.json'),result)
    response=client.post('/api/column-transfer/associated/report',json=req)
    assert response.status_code==200
    (CONTRACT/(kind+'_memoria.html')).write_text(response.text,encoding='utf8')
    timings.append(dict(typology=kind,context_seconds=context_t,check_seconds=check_t,
                        alternatives=len(context['alternatives']),elements=len(context['elements'])))
    if kind=='aislada':
        req['selection']['support_key']='inexistente'
        rejected=post('/api/column-transfer/associated/check',req)
        assert rejected['overall_status']=='FAIL' and rejected['verification'] is None
        save(CONTRACT/'rechazo_apoyo_entrada.json',req);save(CONTRACT/'rechazo_apoyo_salida.json',rejected)

source=source_payload('combinada');source['design']['columns'][1]['label']='C1'
response=client.post('/api/column-transfer/association-context',json=source)
assert response.status_code==422
save(CONTRACT/'ambiguo_422.json',response.json())
h=hooked('GANCHO_180','supported')
from copy import deepcopy
h['bars'][0]['support_anchor']=deepcopy(h['bars'][0]['supported_anchor'])
h['bars'][0]['support_anchor']['available_m']=1.1
h['bars'][0]['support_anchor']['hook'].update(exposure='CONTRA_SUELO',clear_cover_m=.075)
hook_result=post('/api/column-transfer/check',h)
assert hook_result['overall_status']=='PASS'
save(CONTRACT/'gancho_bilateral_entrada.json',h);save(CONTRACT/'gancho_bilateral_salida.json',hook_result)
response=client.post('/api/column-transfer/report',json=h);assert response.status_code==200
(CONTRACT/'gancho_bilateral_memoria.html').write_text(response.text,encoding='utf8')
b=layout_payload();b['actions'][0]['Pu_kN']=100
beam_result=post('/api/beam-layout/check',b)
save(CONTRACT/'viga_compresion_entrada.json',b);save(CONTRACT/'viga_compresion_salida.json',beam_result)
response=client.post('/api/beam-layout/report',json=b);assert response.status_code==200
(CONTRACT/'viga_compresion_memoria.html').write_text(response.text,encoding='utf8')
save(CONTRACT/'openapi.json',app.openapi())

def ck(result,id):return next(c for c in result['checks'] if c['id']==id)
expected={
    'gancho_elemento_ld_m':max(.24*420/math.sqrt(21)*.0254,8*.0254,.15),
    'gancho_apoyo_ld_m':max(.24*420/math.sqrt(28)*.0254,8*.0254,.15),
    'proyeccion_gancho_m':.6+(.1524+.0254)/2+.0254/2,
    'Vc_compresion_kN':.17*math.sqrt(21)*.4*.5278*1000*(1+100/(.4*.6*1000*14)),
    'phiVn_compresion_kN':.85*(.17*math.sqrt(21)*.4*.5278*1000*(1+100/(.4*.6*1000*14))+142/1e6*420*.5278/.15*1000),
}
observed={
    'gancho_elemento_ld_m':ck(hook_result,'anchor:L0:supported')['demand'],
    'gancho_apoyo_ld_m':ck(hook_result,'anchor:L0:support')['demand'],
    'proyeccion_gancho_m':ck(hook_result,'anchor:L0:support')['capacity'],
    'Vc_compresion_kN':ck(beam_result,'U1:V')['inputs']['Vc_kN'],
    'phiVn_compresion_kN':ck(beam_result,'U1:V')['capacity'],
}
comparisons=[]
for key,value in expected.items():
    assert math.isclose(value,observed[key],rel_tol=1e-10,abs_tol=1e-10),(key,value,observed[key])
    comparisons.append(dict(magnitude=key,expected=value,actual=observed[key],abs_error=abs(value-observed[key])))
save(OUT/'oraculo.json',dict(tolerance='rel 1e-10, abs 1e-10: redondeo aritmético, no tolerancias históricas.',comparisons=comparisons))
save(OUT/'tiempos_api.json',dict(note='Mediciones de estos ejemplos de una geometría, sin comparación antes/después ni afirmación de mejora.',runs=timings))
protected=['tests/freeze/baseline.json','tests/freeze/baseline_connected.json','tests/freeze/reference_pre_5a_non_beam.json']
save(OUT/'integridad.json',dict(base='75f6b5160ff972ddb6f81aa945f4b999e0e860a9',
    head_al_capturar=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),
    main=subprocess.check_output(['git','rev-parse','main'],text=True).strip(),
    claude_observado=subprocess.check_output(['git','rev-parse','claude/tarea'],text=True).strip(),
    protected={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in protected},
    normativa_sha256=hashlib.sha256((ROOT/'docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf').read_bytes()).hexdigest()))
paths=['api/column_transfer.py','api/column_transfer_association.py','engine/domain/column_transfer.py',
    'engine/foundation/column_transfer.py','engine/foundation/column_transfer_adapter.py','engine/reinforcement/column_anchors.py',
    'engine/reinforcement/beam_layout.py','engine/beam/commercial_shear.py',
    'tests/test_column_transfer.py','tests/test_column_transfer_adapter.py','tests/test_column_transfer_hooks.py',
    'tests/test_beam_layout.py','tests/test_beam_layout_axial_shear.py']
save(OUT/'codigo_validado_sha256.json',{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths})
print(json.dumps(dict(typologies=3,associated_requests=3,rejected_support=1,ambiguous_422=1,
    independent_comparisons=len(comparisons)),ensure_ascii=True))
