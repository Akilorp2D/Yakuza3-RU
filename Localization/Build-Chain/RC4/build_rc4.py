"""Reproducibly retarget the exact previous Yui installer. No original-game payload is added."""
from pathlib import Path
import hashlib, json, zipfile, struct, shutil, sys, os, copy
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'visual'))
from par_reader import paris
H=lambda b:hashlib.sha256(b).hexdigest()
def HF(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def zhash(z,n):
 with z.open(n) as f:return hashlib.file_digest(f,'sha256').hexdigest()
B=R/'base/Yakuza3_Yui_RU_Setup_1.0.exe';D=R/'dist';D.mkdir(exist_ok=True)
old=zipfile.ZipFile(B); m0=json.loads(old.read('manifest.json'));m=copy.deepcopy(m0)
gamepad=json.loads((R/'gamepad/manifest.json').read_text()); visual=json.loads((R/'visual/manifest.json').read_text());intro=json.loads((R/'intro/manifest.json').read_text())
updates={t['path']:(k,t['variants'][0]) for k,a in [('gamepad',gamepad),('visual',visual),('intro',intro)] for t in a['targets'] if not(k=='visual' and t['path']=='data/2d/first_load_picture_en.par')}
assert len(updates)==4 and updates['data/2d/first_load_picture_en.par'][0]=='gamepad'
CANON={'data/2d/cse_en.par':'798691fec18ad16724f65c8e63e8fc8cbc0fb1b9441b038b8b5cad61eabe577b','data/2d/first_load_picture_en.par':'0120b188c41165009e75e27df04d9ab922f83151880d0b0f8c88bd90039da6e2','data/db.ogre3/en/middle_file_reactive_obj_name.bin':'b7cf193cdd5e8badf7c51858cd4d88d2828d15428463cd9eb1774704e15927aa','data/effect.par':'ea7fbb63f0763e9675ce1eca1ce602d1e0734fb70db10b094c8e99510d73648c'}
assert set(CANON)==set(updates) and all(CANON[p]==v['after'] for p,(k,v) in updates.items())
assert H((R/'gamepad/payload/firstload_yakuza_pad.dds').read_bytes())=='8c6ccb3e8034b077406201a68ee1a87f5f39f9846d119389f860a8d8debb705f'
# Implement exact Go member transform, including append-on-alias and verification of every unrelated member.
def edit_members(old_data,s,read):
 assert H(old_data)==s['before'] and len(old_data)==s['source_size']
 es={e.name:e for e in paris(old_data)};out=bytearray(old_data);changes={}
 for x in sorted(s['members'],key=lambda x:x['name']):
  e=es[x['name']];assert x['name'] not in changes and H(e.raw(old_data))==x['before']
  for field,attr in [('old_flags','flags'),('old_length','length'),('offset','offset')]:
   if field in x:assert x[field]==getattr(e,attr)
  b=read(x['payload']);assert H(b)==x['after'] and x['flags']==0 and len(b)==x['length']
  orig_len=len(e.raw(old_data));shared=any(y.name!=e.name and y.offset<e.offset+orig_len and e.offset<y.offset+len(y.raw(old_data)) for y in es.values())
  assert not(shared and s.get('no_alias_append'))
  if not shared and len(b)<=orig_len:
   off=e.offset;out[off:off+orig_len]=b+bytes(orig_len-len(b))
  else:
   off=(len(out)+2047)//2048*2048;out.extend(bytes(off-len(out)));out.extend(b);out.extend(bytes((-len(out))%2048))
  struct.pack_into('>4I',out,e.record,x['flags'],len(b),len(b),off);changes[x['name']]=x
 after={e.name:e for e in paris(out)};assert es.keys()==after.keys()
 for n,e in es.items():
  y=after[n]
  if n in changes:assert H(y.raw(out))==changes[n]['after'] and y.length==changes[n]['length'] and y.flags==changes[n]['flags']
  else:assert y==e and y.raw(out)==e.raw(old_data),(n,'unrelated changed')
 assert H(out)==s['after'];return out,{'members':len(es),'changed':len(changes),'unchanged':len(es)-len(changes)}
def delta(old_data,s,read):
 oldhash=H(old_data);assert oldhash in s['sources'];lit=read(s['payload']);assert H(lit)==s['payload_sha'];p=0;out=bytearray()
 for op in s['ops']:
  if op[0]=='data':n=op[1];assert n>0 and p+n<=len(lit);out+=lit[p:p+n];p+=n
  else:
   _,a,n=op
   if oldhash!=s['stock']:a=len(out)
   assert a>=0 and n>0 and a+n<=len(old_data);out+=old_data[a:a+n]
 assert p==len(lit) and len(out)==s['size'] and H(out)==s['after'];return out
m['version']='Yui Yakuza 3 RU RC4'
m['note']='RC4 = exact RC3 + gamepad Atlas R6 + 25 scene thumbnail members + five introduction captions + Black Shaft HUD name. Static validation only; full game A/B not tested. No original-game backup files distributed.'
replacement={};added={};audit={'rc3_base_sha256':HF(B),'changed_targets':{},'preserved_targets':[], 'stock_fixture_test':{},'runtime':'NOT TESTED'}
# Full replacement targets: retain prior accepted source list and add exact RC3, so installing from the original or any known prior source works directly.
for t in m['targets']:
 p=t['path'];
 if p not in updates:audit['preserved_targets'].append(p);continue
 k,v=updates[p];old_target=t['target'];assert v['before']==old_target
 t['target']=v['after'];t['accepted']=sorted(set(t['accepted']+[old_target,v['after']]))
 read=lambda n:(R/k/n).read_bytes()
 if len(t['steps'])==1 and t['steps'][0]['kind']=='full':
  s=t['steps'][0];b=old.read(s['payload']);assert H(b)==old_target and len(b)==v['source_size']
  if v['kind']=='members':out,a=edit_members(b,v,read)
  else:
   assert v['ops']==[['data',v['target_size']]];out=read(v['payload']);assert H(out)==v['literal_sha']==v['after'];a={'full_replacement':True}
  path=D/(s['payload'].split('/')[-1]);path.write_bytes(out);assert HF(path)==v['after'];replacement[s['payload']]=path;s.update(after=v['after'],payload_sha=v['after'],size=len(out))
  audit['changed_targets'][p]={'before':old_target,'after':v['after'],'size':len(out),**a}
  del b,out
 else:
  # The existing delta keeps unmodified original effect bytes out of the release payload.
  assert p=='data/effect.par' and t['steps'][-1]['after']==old_target and v['kind']=='members'
  b=delta((R/'fixture'/p).read_bytes(),t['steps'][0],old.read);assert H(b)==old_target
  out,a=edit_members(b,v,read)
  members=[]
  for i,x in enumerate(v['members']):
   n=f'payload/rc4-effect-{i:02d}.member';added[n]=R/k/x['payload']; assert HF(added[n])==x['after']
   y={f:x[f] for f in ('name','before','after','flags','length')};y['payload']=n;members.append(y)
  t['steps'].append({'kind':'members','before':old_target,'after':v['after'],'source_size':len(b),'members':members})
  audit['changed_targets'][p]={'before':old_target,'after':v['after'],'size':len(out),**a};del b,out
  print('updated',p,audit['changed_targets'][p],flush=True)
 assert len(t['steps'])>=1 and t['steps'][-1]['after']==t['target']
assert len(m['targets'])==21 and len(audit['preserved_targets'])==17
# Preserve exact all known stock checks; stock record sizes historically unreliable, use SHA as authority.
stock=json.loads(zipfile.ZipFile(R/'Yakuza3_Yui_Release_Stock_Collector.zip').read('stock-manifest.json'))
stock_by={r['path']:r['sha256'] for r in stock}
assert set(stock_by)=={t['path'] for t in m['targets'] if not t['allow_absent']} and all(stock_by[t['path']] in t['accepted'] for t in m['targets'] if t['path'] in stock_by)
raw=json.dumps(m,ensure_ascii=False,indent=2).encode();(D/'manifest.json').write_bytes(raw)
payload=D/'release-payload.zip'
with zipfile.ZipFile(payload,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
 for n in old.namelist():
  if n=='manifest.json':continue
  with (replacement[n].open('rb') if n in replacement else old.open(n)) as a,w.open(n,'w') as dst:shutil.copyfileobj(a,dst,1<<20)
 for n,p in added.items():w.write(p,n)
 w.writestr('manifest.json',raw)
print('packed payload',payload.stat().st_size,flush=True)
# Exact 21 outputs: all 16 full payloads + all five original-source delta chains. Validate every referenced payload and unchanged prior member hashes.
with zipfile.ZipFile(payload) as z:
 assert z.testzip() is None
 unchanged=[n for n in old.namelist() if n not in replacement and n!='manifest.json']
 for n in unchanged:assert zhash(z,n)==zhash(old,n)
 audit['unchanged_zip_members']=len(unchanged)
 outputs={}
 for t in m['targets']:
  p=t['path'];steps=t['steps'];b=None
  if steps[0]['kind']=='delta':
   stock_path=R/'fixture'/p;b=stock_path.read_bytes();assert H(b)==stock_by[p]
  for s in steps:
   if s['kind']=='full':b=z.read(s['payload']);assert H(b)==s['payload_sha'] and len(b)==s['size']
   elif s['kind']=='delta':b=delta(b,s,z.read)
   elif s['kind']=='members':b,_=edit_members(b,s,z.read)
   else:raise AssertionError(s)
  assert H(b)==t['target'];outputs[p]={'sha256':H(b),'size':len(b),'mode':'stock_delta_chain' if steps[0]['kind']=='delta' else 'full_payload'}
  print('verified',p,outputs[p]['size'],flush=True)
  if steps[0]['kind']=='delta':audit['stock_fixture_test'][p]='PASS'
  del b
 audit['verified_output_hashes']=outputs
# Retarget prior, authorized exact PE loader: only two 64-char SHA literals and exact UI/default backup versions change, code section not touched.
marker=b'YUI3RUPAYLOAD-V1';footer_len=len(marker)+8
with B.open('rb') as f:
 f.seek(-footer_len,2);ft=f.read();assert ft[:len(marker)]==marker;start=struct.unpack('<Q',ft[-8:])[0];f.seek(0);loader=f.read(start)
 h=hashlib.sha256();left=B.stat().st_size-start-footer_len
 while left:
  b=f.read(min(1<<20,left));assert b;left-=len(b);h.update(b)
 old_payload_sha=h.hexdigest()
old_manifest_sha=H(old.read('manifest.json'));new_manifest_sha=H(raw);new_payload_sha=HF(payload)
assert old_manifest_sha=='87a2a2e503ed89d587e9e787e61856cd544dcfadda91da0b6330038e313aacb2' and old_payload_sha=='44873b4b9ee2215e32fe4cdfe48fd8708dccca50974eb15cc8226b5c1c77afca'
patches=[(old_manifest_sha.encode(),new_manifest_sha.encode()),(old_payload_sha.encode(),new_payload_sha.encode()),('Русификатор Yui — Yakuza 3 Remastered. Версия 1.0.'.encode(),'Русификатор Yui — Yakuza 3 Remastered. Версия RC4.'.encode()),(b'Yakuza3-Yui-1.0-Backup',b'Yakuza3-Yui-RC4-Backup')]
newloader=loader;changes=[]
for before,after in patches:
 assert len(before)==len(after) and newloader.count(before)==1
 pos=newloader.index(before);newloader=newloader[:pos]+after+newloader[pos+len(before):];changes.append({'offset':pos,'length':len(before)})
# PE section checks: every substitution must fall entirely in non-executable section; original machine code identical.
pe=struct.unpack_from('<I',loader,0x3c)[0];assert loader[pe:pe+4]==b'PE\x00\x00';machine,sects=struct.unpack_from('<HH',loader,pe+4);assert machine==0x8664
opt=struct.unpack_from('<H',loader,pe+20)[0];st=pe+24+opt;sections=[]
for i in range(sects):
 o=st+i*40;name=loader[o:o+8].split(b'\0')[0].decode('ascii');sz,off=struct.unpack_from('<II',loader,o+16);flags=struct.unpack_from('<I',loader,o+36)[0]
 sections.append((name,off,sz,flags));
 if flags&0x20000000:assert loader[off:off+sz]==newloader[off:off+sz]
for c in changes:
 s=next((x for x in sections if x[1]<=c['offset'] and c['offset']+c['length']<=x[1]+x[2]),None);assert s and not s[3]&0x20000000;c['section']=s[0]
# Release payload and manifest hashes pinned and footer offset correct. No code change from RC3.
out=D/'Yakuza3_Yui_RU_Setup_RC4.exe'
with out.open('wb') as f:
 f.write(newloader)
 with payload.open('rb') as a:shutil.copyfileobj(a,f,1<<20)
 f.write(marker+struct.pack('<Q',len(newloader)))
assert out.stat().st_size==len(newloader)+payload.stat().st_size+footer_len and payload.stat().st_size<=512*1024*1024
with zipfile.ZipFile(out) as z:assert z.read('manifest.json')==raw and z.namelist()==list(zipfile.ZipFile(payload).namelist())
audit['loader']={'before':H(loader),'after':H(newloader),'patched_fields':changes,'machine':'PE x64','executable_sections_identical':True,'compiled_new':False,'old_payload_sha':old_payload_sha,'old_manifest_sha':old_manifest_sha,'payload_sha':new_payload_sha,'manifest_sha':new_manifest_sha,'exe_sha256':HF(out),'size':out.stat().st_size}
# Contract: stock 19 exact and absent mod files; RC4 complete exact 21.
contract={'version':'RC4','exe':m['exe'],'targets':[{'path':t['path'],'en':stock_by.get(t['path']),'rc3':next(q['target'] for q in m0['targets'] if q['path']==t['path']),'ru':t['target'],'ru_size':outputs[t['path']]['size']} for t in m['targets']], 'stock_size_authority':'SHA-256; old stock-manifest byte counts can be stale','installer':{'exe':'Yakuza3_Yui_RU_Setup_RC4.exe','backup':'Yakuza3-Yui-RC4-Backup','journal':'journal.json','mode':['check','install','test','restore'],'cli':'-mode install -game PATH -backup PATH'}}
(D/'AB-Manifest-RC4.json').write_text(json.dumps(contract,ensure_ascii=False,indent=2));(D/'Build-Audit-RC4.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print('BUILD PASS',audit['loader'],flush=True)
