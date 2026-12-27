from pathlib import Path
import sys,json,hashlib,zipfile,shutil,tempfile
P=Path(__file__).parent;R=P.parent/'r6';PK=P/'package';sys.path.insert(0,str(PK))
from unified_patch import write_payload,reconstruct,sha,file_sha,package_manifest,VERSION,execute_transaction
targets={
 'data/wdr_par_en/wdr.par':(R/'wdr-r6.par',P/'wdr-polish.par'),
 'data/bootpar/boot_en.par':(P/'boot_en.par',P/'boot_en.par.polish'),
 'data/pausepar/pause_en.par':(P/'pause_en.par',P/'pause_en.par.polish'),
 'data/db.ogre3/en/msg.bin':(P/'msg.bin',P/'msg.bin.polish'),
 'data/db.ogre3/en/msg_replacer.bin':(P/'msg_replacer.bin',P/'msg_replacer.bin.polish'),
 'data/scenario_en/mail.bin':(P/'mail.bin',P/'mail.bin.polish')}
b=json.load(open(PK/'baseline.json'));plan=json.load(open(PK/'verification-plan.json'))
m={'version':VERSION,'exe':b['exe'],'targets':[]}
f=P/'Yakuza3_Yui_Linguistic_R1.zip'
with zipfile.ZipFile(f,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
 for i,(rel,(a,q)) in enumerate(targets.items(),1):
  r=write_payload(z,f'payload/{i:02}.bin',q,a);r.update(path=rel,guard={'stock_sha':file_sha(a)},mode='delta')
  assert r['after_sha']==plan['exact'][rel]['expected'][0];m['targets'].append(r)
 d=json.dumps(m,ensure_ascii=False,indent=2).encode();z.writestr('manifest.json',d);z.writestr('manifest.sha256',sha(d)+'\n')
 for x in sorted(PK.iterdir()):
  if x.is_file():z.write(x,x.name)
with tempfile.TemporaryDirectory(dir=P) as td:
 tmp=Path(td);pkg=tmp/'release';pkg.mkdir();g=tmp/'game';w=tmp/'backup'
 with zipfile.ZipFile(f) as z:
  assert z.testzip() is None;z.extractall(pkg)
 for rel,(a,q) in targets.items():
  p=g/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(a,p)
 mm,_,_=package_manifest(pkg);assert mm==m
 for mode,want in [('check',0),('install',1),('check',1),('restore',0)]:
  execute_transaction(g,w,pkg,mode,guard_game=False)
  for rel,paths in targets.items():assert file_sha(g/rel)==file_sha(paths[want])
 print('CHECK/INSTALL/CHECK/RESTORE PASS',flush=True)
print('ZIP',f.stat().st_size,file_sha(f),flush=True)
