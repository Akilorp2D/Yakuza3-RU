from pathlib import Path
import collections,json,hashlib,struct,re
from par_reader import paris
from pac_rebuild import rebuild_record,desc,U,H,norm
from punctuation.remap_wdr import strings_popup
P=Path(__file__).parent
ROOT=P.parent.parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
raw=(P/'common-final.par').read_bytes()
assert SHA(raw)=='6e6006b93b48018941dcaae682932b08645121734d6db7164d5d242287b19bd5'
m=json.load(open(ROOT/'r5/glyphmap.json'));enc=str.maketrans(m);dec=str.maketrans({v:k for k,v in m.items()})
pu=json.load(open(P/'popup_ru.json'));su=json.load(open(P/'common_shop_ru.json'))
def ptrs(d):
 a,c,h,end=struct.unpack_from('>HHII',d);assert (a,c,h,end)==(4,29,12,1268)
 out={}
 for i in range(a):
  n,p=struct.unpack_from('>II',d,h+8*i)
  for j in range(n):
   count,o,flag=struct.unpack_from('>III',d,p+12*j)
   for k in range(count):
    at=o+4*k;pt=U(d,at);assert at not in out;out[at]=pt
 assert len(out)==175 and len(set(out.values()))==175
 return out
def pac(d):
 pp=ptrs(d);starts=sorted(pp.values());assert all(x%16==0 for x in starts)
 out=bytearray(d[:starts[0]]);mapping={};audit=[]
 for a,b in zip(starts,starts[1:]+[len(d)]):
  v=d[a:b];rows=desc(v);ed={q:pu[t].translate(enc) for q,o,cp,t,c in rows}
  assert rebuild_record(v,{q:t for q,o,cp,t,c in rows})==v if rows else True
  nn=rebuild_record(v,ed) if ed else v
  mapping[a]=len(out);out.extend(nn);out.extend(bytes((-len(out))%16))
  for q,o,cp,t,c in rows:audit.append([a,q,t,pu[t],SHA(ed[q].encode())])
 for at,p in pp.items():struct.pack_into('>I',out,at,mapping[p])
 out=bytes(out)
 # Independently match each translated descriptor to its new stable record slot.
 for a,q,t,ru,h in audit:
  na=mapping[a];o=U(out,na+q+4);n=H(out,na+q);st=out[na+o:na+o+n]
  assert SHA(st)==h and st.decode().translate(dec)==ru
 assert len(audit)==156
 return out,audit
def shop(d,n):
 if 'armsshop' in n:positions=[8,12,16,20,24,28];opaque=U(d,32)
 elif 'sale' in n:positions=[12,16,20,24,28];opaque=len(d)
 elif 'present' in n:positions=[12,16,20,24,28];opaque=len(d)
 else:positions=[8,12,16,20];opaque=len(d)
 pool=U(d,positions[0]);out=bytearray(d[:pool]);pos=pool;audit=[]
 for p in positions:
  start=U(d,p);assert start==pos
  end=d.index(0,start);t=d[start:end].decode();pos=end+1
  v=su[t];assert t.count('%s')==v.count('%s')
  struct.pack_into('>I',out,p,len(out));x=v.translate(enc).encode();out.extend(x+b'\0');audit.append([p,t,v,SHA(x)])
 assert pos==opaque
 if 'armsshop' in n:
  # CP932 category names are preserved, only their pointer is relocated.
  struct.pack_into('>I',out,32,len(out));out.extend(d[opaque:])
 out=bytes(out)
 for p,t,ru,h in audit:
  st=U(out,p);data=out[st:out.index(0,st)];assert data.decode().translate(dec)==ru and SHA(data)==h
 return out,audit
out=bytearray(raw);changed={};audits={}
for e in paris(raw):
 d=e.decoded(raw)
 if e.name=='common/ai_popup.bin':
  v=strings_popup(d);assert not any(re.search('[a-zA-Z]{2} [a-zA-Z]{2}',t) for t,k in v.values());print('ai_popup live text refs',len(v),'untranslated phrases 0');continue
 if e.name=='common/pac_encount.bin':b,a=pac(d)
 elif '/shop/' in e.name:b,a=shop(d,e.name)
 else:raise ValueError(e.name)
 off=(len(out)+2047)//2048*2048;out.extend(bytes(off-len(out)));out.extend(b)
 struct.pack_into('>4I',out,e.record,0,len(b),len(b),off)
 changed[e.name]={'before':SHA(d),'after':SHA(b)};audits[e.name]=a
out.extend(bytes((-len(out))%2048));out=bytes(out)
for a,b in zip(paris(raw),paris(out)):
 assert a.name==b.name
 if a.name in changed:assert SHA(b.decoded(out))==changed[a.name]['after']
 else:assert a==b and a.raw(raw)==b.raw(out)
(P/'common-new.par').write_bytes(out)
patch={'before':SHA(raw),'after':SHA(out),'before_size':len(raw),'after_size':len(out),'changes':[[i,x,y] for i,(x,y) in enumerate(zip(raw,out)) if x!=y],'members':changed,'audit':audits,'counts':{n:len(v) for n,v in audits.items()}}
pkg=P/'package';pkg.mkdir(exist_ok=True)
(pkg/'common-patch.json').write_text(json.dumps(patch,ensure_ascii=False,indent=2));(pkg/'append.bin').write_bytes(out[len(raw):])
print('PASS',patch['counts'],SHA(out))
