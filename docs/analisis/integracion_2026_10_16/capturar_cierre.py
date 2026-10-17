"""Captura reproducible de cierre, sin modificar código ni referencias."""
from pathlib import Path
import datetime,hashlib,importlib.metadata,json,platform,re,subprocess,sys,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[3];OUT=Path(__file__).parent
VALIDATED='ea2016e0b73e8420089446bc5ba635baf6482725'
def git(*args,cwd=ROOT):return subprocess.check_output(['git',*args],cwd=cwd).decode('utf-8').rstrip('\r\n')
def save(name,value):(OUT/name).write_bytes((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
def xml(name):
 root=ET.parse(OUT/name).getroot();suites=[root] if root.tag=='testsuite' else list(root.findall('testsuite'))
 return {key:sum(float(s.get(key,0)) for s in suites) for key in ('tests','failures','errors','skipped','time')}
def main():
 assert git('branch','--show-current')=='codex/tarea'
 assert git('rev-parse','main')=='b39b320483903fe64b97ed0fee5ed6818dd97df3'
 changed=git('diff','--name-only',VALIDATED).splitlines()
 assert all(n.startswith('docs/') for n in changed),changed
 suites={n:xml(n+'.xml') for n in ('python','freeze','api_contratos')}
 assert suites['python']['tests']==2523 and suites['python']['skipped']==2,suites
 assert all(s['failures']==s['errors']==0 for s in suites.values()),suites
 browser=json.loads((OUT/'e2e.json').read_text(encoding='utf-8-sig'))['stats']
 assert browser['expected']==21 and browser['unexpected']==browser['skipped']==browser['flaky']==0,browser
 unit=(OUT/'test.txt').read_text(encoding='utf-8-sig');assert re.search(r'Tests\s+86 passed',unit),unit[-1200:]
 audit=json.loads((OUT/'npm_audit.json').read_text(encoding='utf-8-sig'));assert audit['metadata']['vulnerabilities']['total']==0
 checks=json.loads((OUT/'ui_comprobaciones_finales.json').read_text(encoding='utf-8-sig'));assert all(c['exit_code']==0 for c in checks.values())
 code={}
 for name in git('ls-files','engine','api','tests','ui').splitlines():
  p=ROOT/name
  if p.is_file():code[name]=hashlib.sha256(p.read_bytes()).hexdigest()
 save('codigo_validado_sha256.json',{'validated_source_commit':VALIDATED,'files':code,'build_files':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'ui/dist').rglob('*') if p.is_file()}})
 save('resultados.json',{'python':suites['python'],'freeze':suites['freeze'],'api_contracts':suites['api_contratos'],'ui_unit':{'passed':86,'workers':1,'timeout_changed':False},'node':{'passed':5},'browser':browser,'checks':checks,'build':{'exit_code':0,'log':'build.txt','warning':'three chunk 683.57 kB'},'npm_vulnerabilities':audit['metadata']['vulnerabilities']})
 claude=Path('D:/zapata-claude')
 pending=git('status','--porcelain',cwd=claude)
 save('cierre_integridad.json',{'captured_at':datetime.datetime.now().astimezone().isoformat(),'branch':git('branch','--show-current'),'head_at_capture':git('rev-parse','HEAD'),'validated_source_commit':VALIDATED,'merge':'8db284c0bd2f5ae244f98af34b2d6f7cfa3f85c3','main':git('rev-parse','main'),'claude_head_observed':git('rev-parse','HEAD',cwd=claude),'claude_status_observed':pending,'claude_pending_hashes':{line[3:]:hashlib.sha256((claude/line[3:]).read_bytes()).hexdigest() for line in pending.splitlines() if (claude/line[3:]).is_file()},'own_changes_after_validated_commit':changed,'python':sys.version,'node':subprocess.check_output(['node','--version']).decode().strip(),'packages':{n:importlib.metadata.version(n) for n in ('fastapi','pydantic','pytest','uvicorn')},'baseline_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (ROOT/'tests/freeze').glob('*.json')}})
 (OUT/'archivos_modificados.txt').write_bytes((git('diff','--name-status','ac19f2c', '--','engine','api','tests','ui','docs','.gitignore')+'\n').encode())
 (OUT/'commits_incorporados.txt').write_bytes((git('log','--format=%H %s','ac19f2c..HEAD')+'\n').encode())
 print(json.dumps({'suites':suites,'browser':browser},ensure_ascii=True))
if __name__=='__main__':main()
