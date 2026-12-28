from pathlib import Path
import hashlib,json,zipfile,sys,struct,subprocess,shutil,tempfile
R=Path(__file__).resolve().parent;Z=R/'release-inputs';U=R/'inputs-unpacked';B=R/'baseline-R1';B.mkdir(exist_ok=True)
sys.path.insert(0,str(U/'R14'))
from par_reader import paris
H=lambda b:hashlib.sha256(b).hexdigest()
M=json.loads((U/'R14/manifest.json').read_text());EXPECT=json.loads((R/'broad-r1/runtime-assets.json').read_text())['files'];log=[]

def zip_(name):return zipfile.ZipFile(Z/f'Yakuza3_Yui_{name}.zip')
def path(rel):return B/rel

def write(rel,b,goal=None,stage=''):
 h=H(b)
 if goal:assert h==goal,(rel,stage,h,goal)
 p=path(rel);p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);log.append((stage,rel,h));print(stage,rel,h,flush=True)

def delta(b,lit,ops):
 pos=0;out=bytearray()
 for op in ops:
  if op[0]=='data':out.extend(lit[pos:pos+op[1]]);pos+=op[1]
  else:out.extend(b[op[1]:op[1]+op[2]])
 assert pos==len(lit);return bytes(out)

def members(b,entries,z):
 old={e.name:e for e in paris(b)};out=bytearray(b)
 for m in sorted(entries,key=lambda x:x['name']):
  e=old[m['name']];assert H(e.raw(b))==m['before'];raw=z.read(m['payload']);assert H(raw)==m['after'];flags=m['flags'];length=m['length'];size=len(raw);s=len(e.raw(b));shared=any(x.name!=e.name and x.offset<e.offset+s and e.offset<x.offset+len(x.raw(b)) for x in old.values())
  if not shared and size<=s:off=e.offset;out[off:off+s]=raw+bytes(s-size)
  else:off=(len(out)+2047)//2048*2048;out.extend(bytes(off-len(out)));out.extend(raw);out.extend(bytes((-len(out))%2048))
  struct.pack_into('>4I',out,e.record,flags,length,size,off)
 es={e.name:e for e in paris(out)};plan={x['name']:x for x in entries};assert old.keys()==es.keys()
 for name,e in old.items():
  a=es[name]
  if name in plan:assert H(a.raw(out))==plan[name]['after'] and len(a.decoded(out))==plan[name]['length']
  else:assert a==e and a.raw(out)==e.raw(b)
 return bytes(out)

def stage(name):
 with zip_(name) as z:
  m=json.loads(z.read('manifest.json'))
  for t in m['targets']:
   rel=t['path'];p=path(rel)
   if not p.exists():print('DEFERRED',rel,name,flush=True);continue
   b=p.read_bytes();v=next((v for v in t['variants'] if v['before']==H(b)),None);assert v is not None,(name,rel,H(b));assert len(b)==v['source_size']
   if v.get('kind')=='members':out=members(b,v['members'],z)
   elif v.get('kind')=='member':raise RuntimeError('picture fixture missing')
   else:lit=z.read(v['payload']);assert H(lit)==v['literal_sha'];out=delta(b,lit,v['ops']);assert len(out)==v['target_size']
   write(rel,out,v['after'],name)

def run_script(name,script,*args):
 p=U/name;p.mkdir(exist_ok=True)
 with zip_(name) as z:z.extractall(p)
 subprocess.run([sys.executable,str(p/script),*map(str,args)],check=True,cwd=p)

def change_offsets(rel,rows,goal,name,keys=('offset','before','after')):
 b=bytearray(path(rel).read_bytes())
 for r in rows:
  if isinstance(r,list):a,x,y=r
  else:a,x,y=(r[k] for k in keys)
  x=bytes.fromhex(x);y=bytes.fromhex(y);assert len(x)==len(y) and b[a:a+len(x)]==x,(name,a)
  b[a:a+len(y)]=y
 write(rel,b,goal,name)

# Exact R14 full payloads; four stock-dependent archives are deliberately not fabricated.
shutil.copyfile(Z/'Yakuza3.exe',B/'Yakuza3.exe')
assert H((B/'Yakuza3.exe').read_bytes())==M['exe']
for t in M['targets']:
 rel=t['path'];lit=(U/'R14'/t['payload']).read_bytes();assert H(lit)==t['lit_sha'];
 if all(op[0]=='data' for op in t['ops']):b=lit
 elif rel=='data/2d/first_load_picture_en.par':
  orig=(Z/'first_load_picture_en.par').read_bytes();b=delta(orig,lit,t['ops']) # output exact SHA below, fixture copy spans
 else:print('DEFERRED_STOCK',rel,flush=True);continue
 write(rel,b,t['sha'],'R14')
# Earlier user-applied known variants reconstructed, not guessed.
rel='data/2d/cse_en.par'
with zip_('Hostess_NewBadge_R1') as z:
 m=json.loads(z.read('plan.json'));assert H(path(rel).read_bytes())==m['before'];change_offsets(rel,[x for r in m['rows'] for x in r['patches']],m['after'],'Hostess_NewBadge_R1',('offset','old','new'))
for n in ['Blog_Layout_R1','Idle_Names_R1','Journal_Names_R1']:
 run_script(n,'install.py','--game',B,'--mode','install');log.append((n,'data/bootpar/boot_en.par',H(path('data/bootpar/boot_en.par').read_bytes())))
rel='data/wdr_par_en/wdr.par'
for n in ['Calibrated_Layout_R1','Calibrated_Layout_R2','Language_Exercise_R1']:
 with zip_(n) as z:
  t=next(t for t in json.loads(z.read('Plan.json'))['targets'] if t['path']==rel);change_offsets(rel,t['variants'][H(path(rel).read_bytes())],t['goal'],n)
with zip_('Percent_Dialogue_R2') as z:
 m=json.loads(z.read('plan.json'));assert H(path(rel).read_bytes())==m['before'];change_offsets(rel,m['edits'],m['after'],'Percent_Dialogue_R2')
for n in ['Combined_1_10_R2','Corrections_11_R1','Menu_Combat_R2','Startup_Loading_R1','Caption_Coliseum_R1','Coliseum_Layout_R2']:
 stage(n)
run_script('Travel_Names_R2','patch.py','--game',B,'--backup',R/'travel-fixture-backup','--mode','install')
ini=path('YuiRuntime.ini').read_bytes().replace(b'HUD=0',b'HUD=1').replace(b'Name=0',b'Name=1');write('YuiRuntime.ini',ini,EXPECT['YuiRuntime.ini'],'Installed settings reconstructed')
rows=[]
for t in M['targets']:
 rel=t['path'];h=H(path(rel).read_bytes()) if path(rel).exists() else None;rows.append({'path':rel,'actual':h,'expected':EXPECT[rel],'status':'PASS' if h==EXPECT[rel] else 'MISSING_STOCK' if h is None else 'FAIL'})
print(json.dumps(rows,indent=2));(R/'baseline-build-audit.json').write_text(json.dumps({'stages':log,'files':rows},indent=2));assert not any(x['status']=='FAIL' for x in rows)
