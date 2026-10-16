"""Experimento de impacto SOLO EN MEMORIA: mínimo legado phi Mn >= 1.2 Mcr.
No escribe código ni baselines. Ejecutar py -3 -B docs/analisis/c3_c4_ciclo2/impacto_minimo.py
"""
from pathlib import Path
import sys,json,math,hashlib
ROOT=Path(__file__).resolve().parents[3];sys.path.insert(0,str(ROOT))
from engine.beam import connecting_beam as cb
from engine.beam.beam_flexure import beam_minimum_steel
from tests.freeze.test_freeze_isolated import _build_all as isolated
from tests.freeze.test_freeze_connected import _build_all as connected
OUT=Path(__file__).resolve().parent
protected=[ROOT/'tests/freeze/baseline.json',ROOT/'tests/freeze/baseline_connected.json']
hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}

def independent_area(b,d,fc,fy,design_moment,phi):
    nominal=design_moment*1e6/phi
    # T(d-T/(1.7fc b))=Mn, unidades N/mm; raíz menor físicamente útil.
    scale=1.7*fc*b*1000
    disc=(scale*d*1000)**2-4*scale*nominal
    if disc<0:return math.nan
    return ((scale*d*1000-math.sqrt(disc))/2)/fy/1e6


def corrected(*args,**kwargs):
    r=beam_minimum_steel(*args,**kwargs)
    b,h,d,fc,fy=args[:5]
    phi=args[6] if len(args)>6 else kwargs.get('phi_flexure',.9)
    new=independent_area(b,d,fc,fy,1.2*r.Mcr_kNm,phi)
    return r.model_copy(update={'As_min_10_5_1_m2':new,
        'As_min_governing_m2':max(new,r.As_min_10_5_2_m2)})


def collect():return {'baseline':isolated(),'connected':connected()}

def flatten(v,path=''):
    if isinstance(v,dict):
        return {k2:x for k,val in v.items() for k2,x in flatten(val,path+'.'+k if path else k).items()}
    if isinstance(v,list):
        return {k2:x for i,val in enumerate(v) for k2,x in flatten(val,path+f'[{i}]').items()}
    return {path:v}


before=collect()
original=cb.beam_minimum_steel
try:
    cb.beam_minimum_steel=corrected
    after=collect()
finally:
    cb.beam_minimum_steel=original
changes=[]
for group in before:
    for case in before[group]:
        old,new=flatten(before[group][case]),flatten(after[group][case])
        diffs=[dict(key=k,before=old.get(k),proposed=new.get(k)) for k in sorted(old.keys()|new.keys()) if old.get(k)!=new.get(k)]
        if diffs:changes.append(dict(group=group,case=case,changes=diffs))
assert hashes=={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
output=dict(scope='Experimento aislado en memoria; NO aplicado al producto ni a referencias.',
    consumers=['connecting_beam.design_connecting_beam (dos caras)',
               'connected_solver.solve_connected_footing', 'api /design-beam y /design-connected; reportes y métricas',
               'beam_layout: solo usa Mcr y As_min_10_5_2, no el mínimo legado erróneo'],
    compared_cases={group:len(cases) for group,cases in before.items()},
    changed_cases=len(changes),changed_keys=sum(len(r['changes']) for r in changes),
    protected_sha256=hashes,changes=changes)
(OUT/'impacto_minimo.json').write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8')
print(json.dumps({k:v for k,v in output.items() if k not in ('changes','consumers')},ensure_ascii=True))
