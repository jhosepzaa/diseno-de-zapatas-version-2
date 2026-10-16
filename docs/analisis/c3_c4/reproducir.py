"""Evidencia reproducible C3/C4: API real en proceso y oráculos sin helpers productivos.
Ejecutar desde raíz: py -3 -B docs/analisis/c3_c4/reproducir.py
"""
from pathlib import Path
import sys, json, math, hashlib, subprocess
ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from fastapi.testclient import TestClient
from api.server import app
from tests.test_column_transfer import transfer_payload, add_friction
from tests.test_beam_layout import layout_payload, pure_capacity_independent

OUT=Path(__file__).resolve().parent
CONTRACT=ROOT/'docs/contratos/c3_c4'
CONTRACT.mkdir(parents=True,exist_ok=True)
client=TestClient(app)


def save(path,data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def capture(name,path,payload):
    response=client.post(path+'/check',json=payload)
    assert response.status_code==200,(name,response.text)
    document=client.post(path+'/report',json=payload)
    assert document.status_code==200
    save(CONTRACT/(name+'_entrada.json'),payload)
    save(CONTRACT/(name+'_salida.json'),response.json())
    (CONTRACT/(name+'_memoria.html')).write_text(document.text,encoding='utf-8')
    return response.json()


c=transfer_payload()
r=capture('compresion','/api/column-transfer',c)
t=add_friction(transfer_payload());t['actions'][0].update(P_kN=-200,Hx_kN=-60,Hy_kN=80)
rt=capture('traccion_cortante','/api/column-transfer',t)
m=transfer_payload();m['actions'][0].update(Mx_kNm=40,My_kNm=-20)
capture('momento_pendiente','/api/column-transfer',m)
f=transfer_payload();f['bars'][0]['support_anchor']['available_m']=.1
capture('anclaje_falla','/api/column-transfer',f)
p=layout_payload();rb=capture('viga_comercial','/api/beam-layout',p)
missing=transfer_payload();del missing['actions'][0]['P_kN']
error=client.post('/api/column-transfer/check',json=missing)
assert error.status_code==422
save(CONTRACT/'error_422.json',error.json())
save(CONTRACT/'openapi.json',app.openapi())


def ck(result,id):return next(c for c in result['checks'] if c['id']==id)

# Valores manuales SI: NO llamar helpers de cálculo de engine para el esperado.
manual={
    'C3_Ac_neta_mm2':160000-4*510,
    'C3_apoyo_elemento_kN':.7*.85*21*(160000-4*510)/1000,
    'C3_apoyo_zapata_kN':.7*.85*28*(160000-4*510)*2/1000,
    'C3_minimo_columna_mm2':.005*160000,
    'C3_traccion_kN':.9*420*(4*510)/1000,
    'C3_cortante_kN':.85*.6*420*(4*129)/1000,
    'C3_demanda_H_kN':math.hypot(-60,80),
    'C3_ld_traccion_elemento_m':420*.0254/(1.1*math.sqrt(21)*(.06/.0254)),
    'C3_limite_rugoso_fc42_Ac160000_kN':min(.2*42,3.3+.08*42,11)*160,
    'C4_d_inferior_m':.6-.05-.0095-.0254/2,
    'C4_d_superior_m':.6-(.04+.0095+.0191/2),
    'C4_As_inferior_mm2':3*510,
    'C4_phiMn_positivo_kNm':pure_capacity_independent(p),
    'C4_phiMn_negativo_kNm':pure_capacity_independent(p,True),
    'C4_phiVn_kN':.85*(.17*math.sqrt(21)*400*527.8/1000+142*420*527.8/150/1000),
    'C4_resistencia_minima_kNm':1.2*.62*math.sqrt(21)*.4*.6**2/6*1000,
}
observed={
    'C3_apoyo_elemento_kN':ck(r,'U1:bearing_supported')['capacity'],
    'C3_apoyo_zapata_kN':ck(r,'U1:bearing_support')['capacity'],
    'C3_minimo_columna_mm2':ck(r,'minimum_steel')['demand'],
    'C3_traccion_kN':ck(rt,'U1:tension_steel')['capacity'],
    'C3_cortante_kN':ck(rt,'U1:shear_friction')['capacity'],
    'C3_demanda_H_kN':ck(rt,'U1:shear_friction')['demand'],
    'C3_ld_traccion_elemento_m':ck(rt,'anchor:L0:supported')['demand'],
    'C4_d_inferior_m':rb['section']['d_m'],
    'C4_As_inferior_mm2':rb['section']['As_bottom_m2']*1e6,
    'C4_phiMn_positivo_kNm':ck(rb,'U1:PM')['capacity'],
    'C4_phiMn_negativo_kNm':ck(rb,'U2:PM')['capacity'],
    'C4_phiVn_kN':ck(rb,'U1:V')['capacity'],
    'C4_resistencia_minima_kNm':ck(rb,'minimum_moment:bottom')['demand'],
}
comparisons=[]
for key,value in observed.items():
    expected=manual[key]
    assert math.isclose(value,expected,rel_tol=1e-9,abs_tol=1e-10),(key,value,expected)
    comparisons.append(dict(magnitud=key,esperado=expected,obtenido=value,error_abs=abs(value-expected)))
save(OUT/'oraculo.json',dict(hipotesis='Casos analíticos sintéticos, no datos de un proyecto real.',
    ecuaciones='Ver pruebas y acta c3_c4_2026_10_15.md. Tolerancia relativa 1e-9 y absoluta 1e-10, redondeo aritmético.',
    referencias_manual=manual,comparaciones=comparisons))
protected=['tests/freeze/baseline.json','tests/freeze/baseline_connected.json','tests/freeze/reference_pre_5a_non_beam.json']
save(OUT/'integridad.json',dict(head_referencia='bca23ed2db4697bbeb72ba69076b7fd2136d044e',
    head_al_capturar=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
    main=subprocess.check_output(['git','rev-parse','main'],cwd=ROOT,text=True).strip(),
    protected={path:hashlib.sha256((ROOT/path).read_bytes()).hexdigest() for path in protected},
    normativa_sha256=hashlib.sha256((ROOT/'docs/normativa/fuentes/e.060-concreto-armado-sencico.pdf').read_bytes()).hexdigest()))
print(json.dumps(dict(comparaciones=len(comparisons),casos_api=5,errores_api=1),ensure_ascii=False))
