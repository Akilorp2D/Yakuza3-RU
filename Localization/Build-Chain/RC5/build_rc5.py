"""Build RC5 from exact RC4 installer and two reviewed, hash-guarded patches."""
from pathlib import Path
import hashlib,json,zipfile,struct,shutil,sys,copy,os,subprocess,importlib.util
R=Path(__file__).resolve().parent; W=R.parent;D=R/'dist';P=D/'release-payload.zip'
H=lambda b:hashlib.sha256(b).hexdigest()
def HF(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def zhash(z,n):
 with z.open(n) as f:return hashlib.file_digest(f,'sha256').hexdigest()
B=R/'base/Yakuza3_Yui_RU_Setup_RC4.exe';old=zipfile.ZipFile(B); m0=json.loads(old.read('manifest.json'));m=copy.deepcopy(m0)
assert m0==json.loads((R/'source-audit/manifest-RC4.json').read_text())
contract=json.loads((R/'source-audit/AB-Manifest-RC4-Corrected.json').read_text()); assert len(contract['targets'])==21
baseAudit=json.loads((R/'source-audit/Build-Audit-RC4.json').read_text());assert HF(B)==baseAudit['loader']['exe_sha256']
# Exact prior fixture delta and member reconstruction, with independent PAR parser.
sys.path.insert(0,str(R/'visual'));from par_reader import paris
exec((R/'source-audit/previous-build_rc4.py').read_text().split('def edit_members',1)[1].split("m['version']",1)[0].join(['def edit_members','']))
fixes={};audit={'base_rc4_exe_sha256':HF(B),'changed_targets':{},'preserved_targets':[], 'runtime':'NOT TESTED','stock_guard_correction':{}}
for d,payload in [(R/'patches/root_typography_candidate','PauseRoot-RC4-Fit.patch'),(R/'patches/subtitle_fixes','RC4-Subtitle-Fixes.patch')]:
 spec=importlib.util.spec_from_file_location('patch_'+payload.replace('.','_'),d/'apply.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
 manifest=json.loads((d/'Patch-Manifest.json').read_text());fixes[manifest['asset']]=(manifest,mod,(d/payload).read_bytes())
assert set(fixes)=={'data/2d/tex_common_en.par','data/auth/subtitle.par'}
true_cse='9b0ddbeae6e73b458f72e900a911607092e530a6069683336d14ced45b81380e';intermediate='fe9550dbaa607c69674b0911e8bcd3996ad6f6981458f3e58b9643a9062903c3'
assert HF(R/'base/EN-cse_en.par')==true_cse
si={t['path']:t for t in contract['targets']}; replacements={}
m['version']='Yui Yakuza 3 RU RC5';m['note']='Exact RC4 + eight pause root typography labels + four source-verified subtitle rows. Actual RC5 game runtime NOT TESTED; no stock resources distributed. True original CSE hash corrected; old intermediate accepted only as known prior source.'
for t in m['targets']:
 p=t['path']; q=si[p];assert t['target']==q['ru'];q['rc4']=q.pop('ru'); q.pop('rc3',None)
 if p=='data/2d/cse_en.par':
  assert q['en']==true_cse and intermediate in t['accepted'];t['accepted']=sorted(set(t['accepted']+[true_cse]));audit['stock_guard_correction']={'path':p,'true_en':true_cse,'prior_intermediate':intermediate,'accepted_compatibility_retained':True}
 assert (q['en'] in t['accepted']) if q['en'] else t['allow_absent']
 if p in fixes:
  f,mod,b=fixes[p]; s=t['steps'][0];assert len(t['steps'])==1 and s['kind']=='full' and s['after']==t['target']==f['source_sha256']
  prior=old.read(s['payload']);out=mod.patch_bytes(prior,f,b);assert H(out)==f['target_sha256'];new=out
  replacements[s['payload']]=new;t['accepted']=sorted(set(t['accepted']+[t['target'],f['target_sha256']]));t['target']=f['target_sha256'];s.update(after=t['target'],payload_sha=t['target'],size=len(new));audit['changed_targets'][p]={'before':f['source_sha256'],'after':f['target_sha256'],'size':len(new),'range_count':len(f['ranges'])}
 else:audit['preserved_targets'].append(p)
 q['ru']=t['target']
assert len(audit['preserved_targets'])==19
mraw=json.dumps(m,ensure_ascii=False,indent=2).encode();(D/'manifest.json').write_bytes(mraw)
with zipfile.ZipFile(P,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
 for n in old.namelist():
  if n=='manifest.json':continue
  if n in replacements:w.writestr(n,replacements[n]);continue
  with old.open(n) as a,w.open(n,'w') as dst:shutil.copyfileobj(a,dst,1<<20)
 w.writestr('manifest.json',mraw)
print('packed payload',P.stat().st_size,flush=True)
# Real original delta fixture, reconstruct RC4 exact for native CLI upgrade check.
fixture=zipfile.ZipFile(R/'base/Yakuza3_Release_Stock_Fixture.zip');G=R/'test'/'RC4-fixture';G.mkdir(parents=True,exist_ok=True)
shutil.copyfile(R/'base/Yakuza3.exe',G/'Yakuza3.exe');assert HF(G/'Yakuza3.exe')==m['exe'];(G/'savegame.sav').write_bytes(b'synthetic save sentinel, not actual save')
outputs={}
with zipfile.ZipFile(P) as z:
 assert z.testzip() is None
 unchanged=[n for n in old.namelist() if n not in replacements and n!='manifest.json']
 for n in unchanged:assert zhash(z,n)==zhash(old,n)
 audit['unchanged_zip_members']=len(unchanged)
 for t,q in zip(m['targets'],m0['targets']):
  p=t['path'];assert p==q['path'];steps=t['steps']; b=None
  if steps[0]['kind']=='delta':b=fixture.read(p);assert H(b)==si[p]['en']
  for s in steps:
   if s['kind']=='full':b=z.read(s['payload']);assert H(b)==s['payload_sha'] and len(b)==s['size']
   elif s['kind']=='delta':b=delta(b,s,z.read)
   elif s['kind']=='members':b,_=edit_members(b,s,z.read)
   else:raise AssertionError(s)
  assert H(b)==t['target'];outputs[p]={'sha256':H(b),'size':len(b),'mode':'stock_delta_chain' if steps[0]['kind']=='delta' else 'full_payload'}
  prior=old.read(q['steps'][0]['payload']) if p in fixes else b
  assert H(prior)==q['target'];dst=G/p;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(prior);assert HF(dst)==q['target'];print('verified',p,len(b),flush=True);del b,prior
 audit['verified_output_hashes']=outputs
contract['version']='RC5';contract['installer'].update(exe='Yakuza3_Yui_RU_Setup_RC5.exe',backup='Yakuza3-Yui-RC5-Backup')
(D/'AB-Manifest-RC5.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2));(D/'Build-Audit-RC5.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print('ALL 21 OUTPUTS AND 5 STOCK DELTA CHAINS VERIFIED',flush=True)
