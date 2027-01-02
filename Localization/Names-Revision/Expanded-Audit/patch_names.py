from pathlib import Path
import sys,zipfile,json,collections,re,struct,hashlib,csv
import argparse
ap=argparse.ArgumentParser()
ap.add_argument('--repo',type=Path,required=True)
ap.add_argument('--input-dir',type=Path,required=True)
ap.add_argument('--out',type=Path,required=True)
args=ap.parse_args()
S=args.input_dir.resolve();O=args.out.resolve();N=args.repo.resolve()/'Localization/Names-Revision'
assert S.is_dir() and not O.exists() and not O.is_relative_to(S)
expected={'Yakuza3_RU_Manual_1.3.zip':'6aa0b8a57f684ce852423affb09fa3d8ba78009ee28259665a5a54af3f6762f0','Yakuza3_RU_Manual_Polivanov_1.3.zip':'7ebe294de60a3fe32da5393e5d0bfc5b5124f9f807772473e040630b5ec04f09'}
for name,digest in expected.items():
 with (S/name).open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==digest,name
O.mkdir(parents=True)

sys.path.insert(0,str(N))
import build_text_candidate as c
from dialogue_timing_qa import audit
from par_reader import paris
from shop_parse import parse as shop_parse
from shop_rebuild import rebuild_shop
m=json.loads((Path(__file__).parent/'candidate-reading-mismatches.json').read_text('utf8'))
maps={side:{row['from']:row['to'] for row in rs if row['from'] not in ('Якудза','Джон')} for side,rs in m.items()}
maps['default']['Сёё']='Шойо'
maps['default'].update({'Сатико':'Сачико','Кихати':'Кихачи','Ёсукэ':'Йосукэ','Кисигава':'Кишигава','Нисина':'Нишина','Ёрико':'Йорико','Тямпуру':'Чампуру'})
# Source readings from verified JP item/venue/minigame records; common Russian terms remain unchanged.
maps['default'].update({'по-кюсюски':'по-кюшуски','сикуваса':'шикуваса','тясю':'чашу','сидзими':'шиджими','Шима-адзи':'Шима-аджи','тинсуко':'чинсуко','Тё-хан':'Чо-хан','Ойтё-кабу':'Ойчо-кабу'})
maps['default'].update({'Готтин':'Гоччин','сиса':'шиса','тэбити':'тэбичи','сёю':'шою','Рамен сио':'Рамен шио','Сио-рамен':'Шио-рамен','тигэ':'чигэ','тямпуру':'чампуру','сасими':'сашими','Синтого':'Шинтого','кантё':'канчо','маття':'матча','сараси':'сараши','Тэттян':'Тэччан','сикваса':'шикуваса','тянко':'чанко'})
maps['polivanov'].update({'сасими':'сашими','маття':'матча','сикваса':'сикуваса'})
# Reference exact map source: all names in the previous list derive from actual paired JP & EN records.
# Declensions only for already observed name forms; avoid automated inflections of borrowed game names or culinary nouns.
observed={}
for side,forms in maps.items():
 f=dict(forms)
 for a,b in list(forms.items()):
  if a[0].isupper() and '-' not in a:
   if a.endswith('а') and b.endswith('а'):
    for suff in ('ы','е','у','ой','ою'):f[a[:-1]+suff]=b[:-1]+suff
   elif a[-1].lower() in 'бвгджзклмнпрстфхцчшщ':
    for suff in ('а','у','ом','е'):f[a+suff]=b+suff
  if len(a)>1:f[a.upper()]=b.upper()
  if not a[0].isupper():f[a.capitalize()]=b.capitalize()
 observed[side]=f

def h(b):return hashlib.sha256(b).hexdigest()
def patch_armp(b,rel):
 # Follow actual active pool pointers, using the root directory for msg_replacer.
 u=lambda o:struct.unpack_from('<I',b,o)[0];t=u(16)
 tabs=[]
 if rel.endswith(('/msg_replacer.bin','/msg.bin')):
  for i in range(1,u(t)):
   rp=u(u(t+28)+4*i)
   if not rp:continue
   tabs.append(u(rp))
 else:tabs=[t]
 refs=collections.defaultdict(list)
 for tab in tabs:
  ns=u(tab+8);pool=u(tab+36)
  if not 0<=ns<100000 or pool+4*ns>len(b):raise ValueError((rel,tab,ns,pool))
  if not ns:continue
  for i in range(ns):
   pos=pool+4*i;ptr=u(pos)
   if ptr:refs[ptr].append(pos)
 q=bytearray(b);expected={}
 for ptr,ps in sorted(refs.items()):
  raw=b[ptr:b.index(0,ptr)]
  try:old=raw.decode('utf8')
  except UnicodeDecodeError:continue
  new=c.change(old,rel+'::'+str(ptr),False)
  if old==new:continue
  new=c.change(old,rel+'::'+str(ptr))
  if len(new.encode())<=len(old.encode()):c.patch_cstring(q,ptr,old,new);newptr=ptr
  else:
   newptr=len(q);q.extend(new.encode()+b'\0')
   for p in ps:struct.pack_into('<I',q,p,newptr)
  expected[ptr]=new
 out=bytes(q)
 for ptr,ps in refs.items():
  expected_bytes=expected[ptr].encode() if ptr in expected else b[ptr:b.index(0,ptr)]
  for p in ps:
   np=struct.unpack_from('<I',out,p)[0]
   assert out[np:out.index(0,np)]==expected_bytes,(rel,p)
 return out

def patch_mail(b,rel):
 off,n,_,_=struct.unpack_from('>4I',b);assert n==161
 refs=collections.defaultdict(list)
 for i in range(n):
  at=off+32*i;_,_,p,num,*_=struct.unpack_from('>8I',b,at)
  for pos in [at,at+4]+list(range(p,p+4*num,4)):
   ptr=struct.unpack_from('>I',b,pos)[0]
   if ptr:refs[ptr].append(pos)
 q=bytearray(b);expect={}
 for p,ps in refs.items():
  s=b[p:b.index(0,p)].decode('utf8');new=c.change(s,rel+'::'+str(p),False)
  if s==new:continue
  new=c.change(s,rel+'::'+str(p))
  if len(new.encode())<=len(s.encode()):c.patch_cstring(q,p,s,new)
  else:
   ptr=len(q);q.extend(new.encode()+b'\0')
   for pos in ps:struct.pack_into('>I',q,pos,ptr)
  expect[p]=new
 out=bytes(q)
 for p,ps in refs.items():
  v=expect.get(p,b[p:b.index(0,p)].decode('utf8'))
  for pos in ps:
   np=struct.unpack_from('>I',out,pos)[0];assert out[np:out.index(0,np)].decode('utf8')==v
 return out
def par_update(b,ed):
 q=bytearray(b);append={}
 for e in paris(b):
  if e.name not in ed:continue
  v=ed[e.name]
  if e.flags==0 and len(v)==e.length:q[e.offset:e.offset+e.length]=v
  else:append[e.name]=v
 q=bytes(q)
 if append:q=c.append_par(q,append)
 a={e.name:e for e in paris(b)};z={e.name:e for e in paris(q)}
 assert a.keys()==z.keys()
 for k,e in a.items():
  if k in ed:assert z[k].decoded(q)==ed[k]
  else:assert e==z[k] and e.raw(b)==z[k].raw(q)
 return q
# A known growth is safe only when the exact final descriptor has allocated zero padding.
def pac_with_slack(d,member,loc):
 from dialogue_timing_qa import descriptor
 q=bytearray(c.pac(d,member,loc))
 if not member.endswith('pac_STID_ST_KAMURO.bin'):return bytes(q)
 key=loc+'::14273'; hit=[x for x in c.BLOCKED if x['location']==key and x['error']=='PAC growth']
 if not hit:return bytes(q)
 i,dp=14273,88;kk,p,end,n,typ=struct.unpack_from('>IIIHH',d,12+i*16)
 r,cmd=descriptor(d,p,dp);s=r[-1];new=c.change(s,key+'/'+str(dp),False)
 assert s.translate(c.DEC)=='Ну где же Ёкои?' and new.translate(c.DEC)=='Ну где же Йокои?'
 o=p+r[4];old=s.encode();v=new.encode();assert len(v)==len(old)+2 and d[o:o+len(old)]==old
 assert o+len(v)+1<=end and d[o+len(old):end]==bytes(end-o-len(old))
 prev,_=descriptor(d,p,76);assert p+prev[4]+prev[1]+1<=o
 mode=c.REF['mode_overrides'].get(member+':'+str(i)+':'+str(dp),'all_sign');a=c.normalized(s,mode);b=c.normalized(new,mode)
 if len(a)!=len(b):
  assert c.getcap(cmd)==len(a);mp=c.map_positions(a,b);assert all((x&65535) in mp for _,op,x,y,z in cmd)
  for at,op,x,y,z in cmd:struct.pack_into('>I',q,p+at+4,(x&0xffff0000)|mp[x&65535])
 q[o:o+len(v)+1]=v+b'\0';struct.pack_into('>H',q,p+dp,len(v));rr,cc=descriptor(q,p,dp)
 assert rr[-1]==new and len(cc)==len(cmd) and all(aa[0:2]==bb[0:2] and aa[3:]==bb[3:] and (aa[2]>>16)==(bb[2]>>16) for aa,bb in zip(cmd,cc))
 c.change(s,key+'/'+str(dp));c.BLOCKED.remove(hit[0]);return bytes(q)

def ai_popup_scan(d,loc):
 # A raw candidate can be part of a larger unrelated word; accept only after checking all hit-containing C strings.
 for m in c.ENC8.finditer(d):
  start=d.rfind(b'\0',0,m.start())+1;end=d.find(b'\0',m.end());assert end>=0
  try:s=d[start:end].decode('utf8')
  except UnicodeDecodeError:
   # Extract maximal valid suffix starting before the exact match, ending at next NUL.
   for off in range(start,m.start()+1):
    try:s=d[off:end].decode('utf8');break
    except UnicodeDecodeError:continue
   else:c.blocked(loc,'unverified popup byte match');continue
  if c.change(s,loc,False)!=s:c.blocked(loc,'actual popup string requiring structured edit')
 return d

# parse common pursuit descriptors and preserve all command positions through standard remap
def common_pac(d,loc):
 from dialogue_timing_qa import pursuit_ptrs,descriptor
 q=bytearray(d);p=pursuit_ptrs(d)
 for slot,dp in c.REF['common_rows']:
  r,cmd=descriptor(d,p[slot],dp);s=r[-1];new=c.change(s,loc+'::'+str(slot)+'/'+str(dp),False)
  if s==new:continue
  if len(new.encode())>r[1]:c.blocked(loc+'::'+str(slot)+'/'+str(dp),'common PAC growth');continue
  mode=c.REF['mode_overrides'].get('common/pac_encount.bin:'+str(slot)+':'+str(dp),'all_sign')
  a=c.normalized(s,mode);b=c.normalized(new,mode)
  if len(a)!=len(b):
   if c.getcap(cmd)!=len(a):c.blocked(loc,'common PAC anchor mismatch');continue
   mp=c.map_positions(a,b)
   if any((x&65535) not in mp for _,op,x,y,z in cmd):c.blocked(loc,'common PAC position mismatch');continue
   for at,op,x,y,z in cmd:struct.pack_into('>I',q,p[slot]+at+4,(x&0xffff0000)|mp[x&65535])
  c.patch_cstring(q,p[slot]+r[4],s,c.change(s,loc+'::'+str(slot)+'/'+str(dp)))
  struct.pack_into('>H',q,p[slot]+dp,len(new.encode()))
 return bytes(q)

results={}
for side,n in [('default','Yakuza3_RU_Manual_1.3.zip'),('polivanov','Yakuza3_RU_Manual_Polivanov_1.3.zip')]:
 f=observed[side];c.FORMS=f;c.forms=f
 c.PAT=re.compile(r'(?<![А-Яа-яЁё])(?:'+ '|'.join(re.escape(x) for x in sorted(f,key=len,reverse=True))+r')(?![А-Яа-яЁё])')
 c.ENC8=re.compile(b'|'.join(re.escape(x.translate(c.ENC).encode()) for x in sorted(f,key=len,reverse=True)))
 c.COUNTS.clear();c.CONTEXT.clear();c.BLOCKED.clear()
 o=O/side;o.mkdir(exist_ok=True)
 z=zipfile.ZipFile(S/n);manifest=[];wdr=None;common=None
 for rel in z.namelist():
  b=z.read(rel);q=b;ed={}
  if rel.endswith('.par'):
   for e in paris(b):
    suffix=Path(e.name).suffix.lower();loc=rel+'/'+e.name
    if suffix not in ('.csv','.bin','.msg','.txt'):continue
    d=e.decoded(b)
    if rel=='data/auth/subtitle.par' and suffix=='.csv':new=c.subtitle(d,loc)
    elif not c.relevant(d):continue
    elif rel in ('data/bootpar/boot_en.par','data/pausepar/pause_en.par'):new=c.tbl(d,loc)
    elif rel=='data/wdr_par_en/wdr.par' and suffix=='.msg':new=c.message(d,e.name,loc)
    elif rel=='data/wdr_par_en/wdr.par' and '/pac/' in e.name:new=pac_with_slack(d,e.name,loc)
    elif rel=='data/wdr_par_en/common.par' and e.name=='common/ai_popup.bin':new=ai_popup_scan(d,loc)
    elif rel=='data/wdr_par_en/common.par' and e.name=='common/pac_encount.bin':new=common_pac(d,loc)
    elif '/shop/' in e.name:
     _,rs=shop_parse(d);news={i:c.change(v,loc+'::'+str(i)) for i,o,v in rs if o and c.change(v,loc,False)!=v};new=rebuild_shop(d,news)
    else:c.blocked(loc,'unhandled textual member with matching bytes');continue
    if new!=d:ed[e.name]=new
   q=par_update(b,ed)
  elif rel=='data/scenario_en/mail.bin':q=patch_mail(b,rel)
  elif rel.startswith('data/db.ogre3/') and c.relevant(b):q=patch_armp(b,rel)
  if q!=b:
   dest=O/side/'changed'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(q)
   manifest.append({'path':rel,'before':h(b),'after':h(q),'bytes':len(q),'members':len(ed)})
  if rel=='data/wdr_par_en/wdr.par':wdr=q
  if rel=='data/wdr_par_en/common.par':common=q
  print(side,rel,'changed' if b!=q else 'same',len(ed),'blocked',len(c.BLOCKED),flush=True)
 counts=[{'before':k[1],'after':k[2],'count':v,'resource':k[0]} for k,v in c.COUNTS.items()]
 report={'scope':'candidate only, exact staged input ZIP','source_zip':str(z.filename),'changed_assets':manifest,'unique_contexts':len(c.CONTEXT),'count':sum(x['count'] for x in counts),'mapped':maps[side],'expanded_forms':f,'counts':counts,'contexts':c.CONTEXT,'blocked':list(c.BLOCKED)}
 # verify complete timing, include active rows/command count and errors
 report['timing']=audit(wdr,common,c.REF,exact=False)
 from dialogue_timing_qa import all_rows
 pairs=zip(all_rows(z.read('data/wdr_par_en/wdr.par'),z.read('data/wdr_par_en/common.par'),c.REF),all_rows(wdr,common,c.REF))
 checked=0;cmdcount=0
 for (n,r,a),(nn,rr,b) in pairs:
  assert n==nn and r[0]==rr[0] and len(a)==len(b),(n,r[0]);assert all(x[1]==y[1] and x[2]>>16==y[2]>>16 and x[3:]==y[3:] for x,y in zip(a,b)),(n,r[0]);checked+=1;cmdcount+=len(a)
 report['relative_command_parity']={'rows':checked,'commands':cmdcount,'status':'PASS'}
 (O/side/'AUDIT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 results[side]={k:v for k,v in report.items()if k not in ('contexts','counts','expanded_forms','mapped')}
 print('RESULT',side,json.dumps(results[side],ensure_ascii=False),flush=True)
(O/'RESULTS.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),'utf8')
