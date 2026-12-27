"""Repack exact RC2 installer with only the user-verified RC3 DLL."""
from pathlib import Path
import zipfile,json,hashlib,struct,shutil
H=lambda b:hashlib.sha256(b).hexdigest()
ROOT=Path(__file__).parent
old=ROOT/'old/Yakuza3_Yui_RU_Setup_RC2.exe'
out=ROOT/'dist/release-payload.zip'
rc3=ROOT/'rc3-footer.dll';new=rc3.read_bytes()
assert H(new)=='aeb5e1b9cb7c5532b697fbec0194674985c638ce1f3f8d2f91ad94b2ea48ea5a'
assert H(old.read_bytes())=='675ced6e752fd94a24a1d39baaf0fb99bd8c8bb59a27fda784ce61824540c32a'
with zipfile.ZipFile(old) as z,zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
 raw=z.read('manifest.json');assert H(raw)=='495e1a1dbfd0f3429b21c640a18680ede0fc450ae4f8e3aae6e11b32c40acd0d'
 m=json.loads(raw);m['version']='Yui Yakuza 3 RU 1.0 (RC3 accepted)';m['note']='Exact RC3 target: prior RC2 resources unchanged; 2026-12-25 targeted Windows inventory footer verified through 7 real captures; full-game exhaustive runtime not tested.'
 t=next(t for t in m['targets'] if t['path']=='dinput8.dll');assert t['target']=='63cc4cffdfc71eb9f7d2e0499103a6d3be849727a98774e6ee02132f19c92fa1'
 st=t['steps'][0];assert st['kind']=='full' and H(z.read(st['payload']))==t['target']
 t['accepted']=sorted(set(t['accepted']+[t['target'],H(new)]));t['target']=H(new);st.update(after=H(new),payload_sha=H(new),size=len(new))
 p=st['payload']
 for i in z.infolist():
  if i.filename=='manifest.json':continue
  if i.filename==p:w.writestr(p,new);continue
  with z.open(i) as a,w.open(i.filename,'w') as dst:shutil.copyfileobj(a,dst,1<<20)
 raw=json.dumps(m,ensure_ascii=False,indent=2).encode();w.writestr('manifest.json',raw)
(ROOT/'dist/manifest.json').write_bytes(raw)
with zipfile.ZipFile(old) as z,zipfile.ZipFile(out) as w:
 assert set(z.namelist())==set(w.namelist());assert w.testzip() is None
 def zh(z,p):
  h=hashlib.sha256()
  with z.open(p) as f:
   for b in iter(lambda:f.read(1<<20),b''):h.update(b)
  return h.hexdigest()
 same=[n for n in z.namelist() if n not in (p,'manifest.json')]
 for n in same:assert zh(z,n)==zh(w,n)
 assert zh(w,p)==H(new)
 for t in m['targets']:
  for step in t['steps']:
   if step['kind'] in ('full','delta'):assert zh(w,step['payload'])==step['payload_sha']
 report=json.loads((ROOT/'release-assets.json').read_text());report['asset_hashes_before']=report['files']
 assert len(m['targets'])==21 and all(report['asset_hashes_before'][t['path']]==t['target'] for t in m['targets'])
 assert report['asset_hashes_before']['Yakuza3.exe']==m['exe'] and report['assets_unchanged'] and report['original_save_restored']
print('21/21 RC3 runtime targets exact, 30 unchanged ZIP members',len(same))
print('manifest',H(raw),'payload',H(out.read_bytes()),'size',out.stat().st_size)
