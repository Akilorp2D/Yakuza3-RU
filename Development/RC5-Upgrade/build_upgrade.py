from pathlib import Path
import hashlib,json,zipfile,struct,shutil,os,subprocess,copy
R=Path(__file__).resolve().parent;P=R.parent;D=R/'dist';D.mkdir(exist_ok=True)
H=lambda b:hashlib.sha256(b).hexdigest()
def HF(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
full=json.loads((P/'dist/manifest.json').read_text());m=copy.deepcopy(full);C=json.loads((P/'dist/AB-Manifest-RC5.json').read_text());by={t['path']:t for t in C['targets']};m['version']='Yui Yakuza 3 RU RC5 — exact RC4 upgrade';m['note']='Only exact RC4→RC5. Updater checks all 21 assets; 19 already-exact guard-only; two delta changes. No stock or unknown versions; no game EXE/save edits.'
inputs={}
for d,fn in [(P/'patches/root_typography_candidate','PauseRoot-RC4-Fit.patch'),(P/'patches/subtitle_fixes','RC4-Subtitle-Fixes.patch')]:
 f=json.loads((d/'Patch-Manifest.json').read_text());b=(d/fn).read_bytes();assert H(b)==f['payload_sha256'];inputs[f['asset']]=(f,b)
assets={}; audit={'mode':'exact RC4→RC5 only','full_rc5_manifest_sha256':HF(P/'dist/manifest.json'),'changed':{},'preserved':[]}
for i,t in enumerate(m['targets']):
 path=t['path'];q=by[path];assert t['target']==q['ru'];t['accepted']=sorted(set([q['rc4'],q['ru']]));t['allow_absent']=False
 if path not in inputs:
  assert q['rc4']==q['ru'];t['steps']=[{'kind':'already_exact','after':t['target']}];audit['preserved'].append(path);continue
 f,b=inputs[path];assert f['source_sha256']==q['rc4'] and f['target_sha256']==q['ru'];s=q['ru_size'];data=(P/'test/RC4-fixture'/path).read_bytes();assert H(data)==q['rc4'] and len(data)==s
 ops=[];pos=0;cursor=0;out=bytearray()
 for a in f['ranges']:
  x,n,p=a['offset'],a['length'],a['payload_offset'];assert pos<=x and p==cursor and x+n<=s and H(data[x:x+n])==a['before_sha256'] and H(b[p:p+n])==a['after_sha256']
  if x>pos:ops.append(['copy',pos,x-pos]);out+=data[pos:x]
  ops.append(['data',n]);out+=b[p:p+n];pos=x+n;cursor+=n
 if pos<s:ops.append(['copy',pos,s-pos]);out+=data[pos:]
 assert cursor==len(b) and len(out)==s and H(out)==q['ru']
 n=f'payload/{i:02d}.delta';assets[n]=b;t['steps']=[{'kind':'delta','after':q['ru'],'stock':q['rc4'],'sources':[q['rc4']],'payload':n,'payload_sha':H(b),'size':s,'ops':ops}];audit['changed'][path]={'before':q['rc4'],'after':q['ru'],'payload_bytes':len(b),'ops':len(ops)}
assert len(audit['preserved'])==19 and len(audit['changed'])==2
M=D/'manifest.json';M.write_text(json.dumps(m,ensure_ascii=False,indent=2));Z=D/'release-payload.zip'
with zipfile.ZipFile(Z,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for n,b in assets.items():z.writestr(n,b)
 z.write(M,'manifest.json')
with zipfile.ZipFile(Z) as z:assert z.testzip() is None and len(z.namelist())==3
G=P/'go';go=G/'bin/go';env=dict(os.environ,GOARCH='amd64',CGO_ENABLED='0',GO111MODULE='off',GOCACHE=str(P/'go-cache'),GOROOT=str(G),GOTOOLCHAIN='local');loader=D/'loader.exe';native=D/'installer-linux';exe=D/'Yakuza3_Yui_RC4_to_RC5.exe';ld=f'-s -w -X main.manifestSHA={HF(M)} -X main.payloadSHA={HF(Z)}'
for platform,target in [('linux',native),('windows',loader)]:subprocess.run([str(go),'build','-trimpath','-ldflags',ld,'-o',str(target),'.'],cwd=R/'source/installer',env=dict(env,GOOS=platform),check=True)
b=loader.read_bytes();assert HF(M).encode() in b and HF(Z).encode() in b and b'Yakuza3-Yui-RC5-Upgrade-Backup' in b;assert b[:2]==b'MZ';pe=struct.unpack_from('<I',b,0x3c)[0];assert b[pe:pe+4]==b'PE\x00\x00' and struct.unpack_from('<H',b,pe+4)[0]==0x8664
with exe.open('wb') as f:f.write(b);f.write(Z.read_bytes());f.write(b'YUI3RUPAYLOAD-V1'+struct.pack('<Q',len(b)))
with zipfile.ZipFile(exe) as z:assert z.testzip() is None and z.read('manifest.json')==M.read_bytes()
audit.update(exe_sha256=HF(exe),exe_bytes=exe.stat().st_size,manifest_sha256=HF(M),payload_sha256=HF(Z),windows_runtime='NOT TESTED');(D/'Build-Audit-RC5-Upgrade.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2));print(json.dumps(audit),flush=True)
