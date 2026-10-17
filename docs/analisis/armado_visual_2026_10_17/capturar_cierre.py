"""Registra evidencia sin modificar código ni referencias."""
from pathlib import Path
import datetime,hashlib,importlib.metadata,json,re,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
SOURCE='08a55e6717939e48e8e733d206dcb29d9fc32730'
def git(*args,cwd=ROOT):return subprocess.check_output(['git',*args],cwd=cwd).decode('utf-8').rstrip('\r\n')
def save(name,value):(OUT/name).write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
def suite(name):
 root=ET.parse(OUT/(name+'.xml')).getroot();items=[root] if root.tag=='testsuite' else root.findall('testsuite')
 return {k:sum(float(s.get(k,0)) for s in items) for k in ('tests','failures','errors','skipped','time')}
def main():
 assert git('branch','--show-current')=='codex/tarea'
 assert git('rev-parse','main')=='b39b320483903fe64b97ed0fee5ed6818dd97df3'
 changed=git('diff','--name-only',SOURCE).splitlines();assert all(n.startswith('docs/') for n in changed),changed
 suites={name:suite(name) for name in ('python','dirigidas','api_contratos','freeze')}
 assert suites['python']['tests']==2557 and suites['python']['skipped']==2,suites
 assert suites['dirigidas']['tests']==34 and suites['api_contratos']['tests']==178 and suites['freeze']['tests']==311,suites
 assert all(x['failures']==x['errors']==0 for x in suites.values())
 browser=json.loads((OUT/'e2e.json').read_text(encoding='utf-8-sig'))['stats']
 assert browser['expected']==25 and browser['unexpected']==browser['skipped']==browser['flaky']==0,browser
 assert re.search(r'Tests\s+91 passed',(OUT/'ui.txt').read_text(encoding='utf-8-sig'))
 checks=json.loads((OUT/'ui_exit_codes.json').read_text(encoding='utf-8-sig'));assert all(x==0 for x in checks.values())
 files={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in git('ls-files','engine','api','tests','ui').splitlines() if (ROOT/p).is_file()}
 save('codigo_validado_sha256.json',{'source_commit':SOURCE,'files':files,'build':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'ui/dist').rglob('*') if p.is_file()}})
 save('resultados.json',{'suites':suites,'browser':browser,'ui_passed':91,'node_passed':5,'checks':checks})
 claude=Path('D:/zapata-claude')
 save('cierre_integridad.json',{'captured_at':datetime.datetime.now().astimezone().isoformat(),'source_commit':SOURCE,'head_at_capture':git('rev-parse','HEAD'),'branch':git('branch','--show-current'),'main':git('rev-parse','main'),'claude_head_observed':git('rev-parse','HEAD',cwd=claude),'claude_status_observed':git('status','--porcelain',cwd=claude),'python':sys.version,'node':subprocess.check_output(['node','--version']).decode().strip(),'packages':{p:importlib.metadata.version(p) for p in ('fastapi','pydantic','pytest','uvicorn')},'baseline_hashes':{n:hashlib.sha256((ROOT/'tests/freeze'/n).read_bytes()).hexdigest() for n in ('baseline.json','baseline_connected.json','reference_pre_5a_non_beam.json')}})
 (OUT/'archivos_modificados.txt').write_bytes((git('diff','--name-status','a4b2f06','--','engine','api','tests','ui','docs')+'\n').encode())
 (OUT/'commits.txt').write_bytes((git('log','--format=%H %s','a4b2f06..HEAD')+'\n').encode())
 print(json.dumps({'python':suites['python'],'browser':browser}))
if __name__=='__main__':main()
