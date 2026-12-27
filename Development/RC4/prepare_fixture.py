from pathlib import Path
# Reuse independent parser/model definitions, not the build side effects.
f=Path(__file__).with_name('build_rc4.py');namespace={'__file__':str(f)}
exec(f.read_text().split("m['version']='Yui Yakuza 3 RU RC4'")[0],namespace)
R=namespace['R'];old=namespace['old'];m0=namespace['m0'];H=namespace['H'];HF=namespace['HF'];delta=namespace['delta'];edit_members=namespace['edit_members']
import shutil,json,hashlib
G=R/'test'/'RC3-fixture';G.mkdir(parents=True,exist_ok=True)
assert HF(R/'Yakuza3.exe')==m0['exe'];shutil.copyfile(R/'Yakuza3.exe',G/'Yakuza3.exe')
(G/'savegame.sav').write_bytes(b'regression sentinel, never a real game save')
for t in m0['targets']:
 p=t['path'];dst=G/p;dst.parent.mkdir(parents=True,exist_ok=True);steps=t['steps'];b=None
 if steps[0]['kind']=='delta':b=(R/'fixture'/p).read_bytes()
 for s in steps:
  if s['kind']=='full':b=old.read(s['payload']);assert H(b)==s['payload_sha']
  elif s['kind']=='delta':b=delta(b,s,old.read)
  elif s['kind']=='members':b,_=edit_members(b,s,old.read)
  else:raise AssertionError(s)
 assert H(b)==t['target'];dst.write_bytes(b);assert HF(dst)==t['target'];del b
 print('fixture',p,flush=True)
print('RC3 exact 21 resources + uploaded exact EXE staged',flush=True)
