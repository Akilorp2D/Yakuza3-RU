from pathlib import Path
import tempfile,sys,shutil,json,zipfile
R=Path('release').absolute();sys.path.insert(0,str(R))
import unified_patch as u
from deep_audit import audit
from verify_shop import verify as wdr_verify
from verify_common import verify as common_verify
from glyph_audit import audit as glyph_audit
from dialogue_timing_qa import audit as timing_audit
m,_,b=u.package_manifest(R);after={x['path']:x['after_sha'] for x in m['targets']}
old=zipfile.ZipFile('test-input/Yakuza3_Yui_RU_Unified_R9.zip');oldmanifest=json.loads(old.read('manifest.json'))
for n,h in json.load(open(R/'qa-reference-sha256.json')).items():assert u.file_sha(R/n)==h,n
def seed(g):
 g.mkdir(parents=True,exist_ok=True)
 shutil.copyfile('test-input/Yakuza3.exe',g/'Yakuza3.exe')
 for r in oldmanifest['targets']:
  if any(x[0]=='copy' for x in r['ops']):continue
  p=g/r['path'];p.parent.mkdir(parents=True,exist_ok=True)
  with old.open(r['payload']) as lit,p.open('wb') as out:u.reconstruct(r,None,lit,out)
 shutil.copyfile('base/payload/02.bin',g/'data/wdr_par_en/wdr.par')
 shutil.copyfile('base/payload/01.bin',g/'data/wdr_par_en/common.par')
def hashes(g):return {r:u.file_sha(g/r) for r in after}
ref=json.load(open(R/'timing-reference.json'))
neg=timing_audit(Path('base/payload/02.bin').read_bytes(),Path('base/payload/01.bin').read_bytes(),ref,exact=False)
assert neg['status']=='FAIL' and neg['problems']['pause_inside_phrase']==25140,neg
print('NEGATIVE R1',neg['problems'],flush=True)
with tempfile.TemporaryDirectory(dir='.') as t:
 t=Path(t).absolute();g=t/'game';w=t/'backup';seed(g)
 before=hashes(g)
 u.execute_transaction(g,w,R,'check');assert hashes(g)==before
 u.execute_transaction(g,w,R,'install');assert hashes(g)==after
 u.execute_transaction(g,w,R,'install');assert hashes(g)==after
 x=audit(g,json.load(open(R/'source-reference.json')));assert x['status']=='PASS',x
 print('LEGACY DEEP PASS',x['counts'],flush=True)
 x=wdr_verify((g/'data/wdr_par_en/wdr.par').read_bytes());print('LEGACY WDR PASS',x,flush=True)
 x=common_verify((g/'data/wdr_par_en/common.par').read_bytes());print('COMMON PASS',x,flush=True)
 x=glyph_audit(g);assert x['status']=='PASS',x;print('GLYPH PASS',flush=True)
 x=timing_audit((g/'data/wdr_par_en/wdr.par').read_bytes(),(g/'data/wdr_par_en/common.par').read_bytes(),ref);assert x['status']=='PASS',x;assert x['counts']['phrase_boundary_waits']==95508
 print('TIMING PASS',x['counts'],flush=True)
 u.execute_transaction(g,w,R,'restore');assert hashes(g)==before
 print('RESTORE PASS',flush=True)
 (g/'data/wdr_par_en/wdr.par').write_bytes(b'unknown');before=hashes(g)
 try:u.execute_transaction(g,t/'unknown-backup',R,'install')
 except ValueError:pass
 else:raise AssertionError
 assert hashes(g)==before and not (t/'unknown-backup').exists()
 print('UNKNOWN GUARD PASS',flush=True)
print('COMPLETE: actual two-file install, no-op, restore; no Windows/game launch; unchanged deltas absent for entire final file QA',flush=True)
