from pathlib import Path
import json,re,hashlib,struct,collections,shutil,zipfile,difflib
from par_reader import paris
from quest import entry_values,cmds,footers
from table_reader import fields
from deep_audit import menu_rows,signature
P=Path(__file__).parent;R=P.parent/'r6';BASE=R/'base';PK=P/'package';PK.mkdir(exist_ok=True)
SHA=lambda b:hashlib.sha256(b).hexdigest()
def read(n):return json.load(open(BASE/n,encoding='utf-8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf-8')
g=read('glyphmap.json');enc=str.maketrans(g);dec=str.maketrans({v:k for k,v in g.items()})
TOKEN=re.compile(r'<[^<>\n\r]+>|%(?:\d+\$)?[sdf]|\$\{[^}]+\}')
SPECIAL=re.compile('[\u2460-\u249b\u3251-\u325f\u32b1-\u32bf♪☆]')
def chars(s,mode=False):return (re.sub(r'<[^<>\n\r]+>','',s) if mode else s).replace('\r\n','\n').replace('\r','\n')
def dash(s):return s.replace('—','⑬').replace('–','⑬')
def normalize(s):
 # Native full-width dash slot proven by actual screenshot.
 return dash(s).replace('„','"').replace('“','"').replace('\r\n','\n').replace('\n','\r\n')
def mapped(a,b,x):
 if x==len(a):return len(b)
 for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
  if i<=x<j:
   if tag=='equal':return k+x-i
   if tag=='delete':return k
   return k+min(l-k,round((x-i)*(l-k)/max(1,j-i)))
 return min(x,len(b))
def append_par(old,changes):
 q=bytearray(old);ms=paris(old)
 for e in ms:
  if e.name not in changes:continue
  d=changes[e.name];p=(len(q)+2047)//2048*2048;q.extend(bytes(p-len(q)));q.extend(d)
  struct.pack_into('>4I',q,e.record,0,len(d),len(d),p)
 q.extend(bytes((-len(q))%2048));q=bytes(q)
 aa=paris(q);assert len(ms)==len(aa)
 for a,b in zip(ms,aa):
  assert a.name==b.name
  if a.name in changes:assert b.decoded(q)==changes[a.name]
  else:assert a==b and a.raw(old)==b.raw(q)
 return q
def edits_from_reviews():
 ed={};review_count={}
 for source,glob in [('candidates.json','review_*.json'),('early-street.json','street_review_*.json')]:
  rows=json.load(open(P/source));review_count[source]=len(rows)
  for f in P.glob(glob):
   for k,v in json.load(open(f)).items():
    n,at,old,_,_,_=rows[int(k)];assert (n,at) not in ed
    ed[n,at]=(old,v)
 # Exact reported defects, with JP checked and byte budget enforced below.
 exact={
 ('wdr_en/msg/uid00e60098.msg',124):'Ты ведь тоже тяжело пострадал, а уже как новенький! Из чего ты только сделан?',
 ('wdr_en/msg/uid00e60064.msg',136):'Стройку такого масштаба отменили. Рабочие на годы остались без работы. Тяжело им теперь придётся…',
 ('wdr_en/msg/uid018300ca.msg',180):'Синяя шкала в левом верхнем углу ⑬ <Color:109,193,240,255>шкала пыла<Color:Default>.\r\nОна заполняется, когда вы атакуете врагов.\r\nНабрав достаточно пыла, вы войдёте в <Color:109,193,240,255>режим пыла<Color:Default>.\r\nОн даёт преимущества, а вокруг Кирю появится синяя аура.'
 }
 for k,v in exact.items():
  if k in ed:ed[k]=(ed[k][0],v)
  else:ed[k]=(None,v)
 return ed,review_count
def adjust_wdr(old):
 ed,review_count=edits_from_reviews()
 refs=read('event-reference-updated.json');source=read('source-reference.json')['wdr']
 pa=read('punctuation-audit.json');past={(n,p):i for i,(n,p,*_) in enumerate(pa['changes'])}
 pp=read('pac-patch.json');ep=read('encount-patch.json');sp=read('shop-patch.json')
 pp_by=collections.defaultdict(list);ep_by=collections.defaultdict(list);sp_by=collections.defaultdict(list)
 for r in pp['rows']:pp_by[r[0]].append(r)
 for r in ep['rows']:ep_by[r[0]].append(r)
 for r in sp['rows']:sp_by[r[0]].append(r)
 change={};audit=[];counts=collections.Counter();problems=[]
 for e in paris(old):
  name=e.name;rel=name.split('/',1)[1]
  if '/msg/' in name:
   d=e.decoded(old);v=entry_values(d);c={at:(op,x,y,z) for at,op,x,y,z in cmds(d)}
   if not v:continue
   p=sorted(set(r[5] for r in v));end=dict(zip(p,p[1:]+[min(r[4] for r in v)]))
   q=bytearray(d);changed={};positions={};text_ptrs={}
   for r in v:
    at,sz,voice,flags,off,start,s=r
    if not s:continue
    human=s.translate(dec);z=human
    if (name,at) in ed:
     prior,z=ed[name,at]
     if prior is not None:assert prior==human
     z=normalize(z)
    else:z=dash(z).replace('„','"').replace('“','"')
    if z==human:continue
    if TOKEN.findall(z)!=TOKEN.findall(human) or [a for a in SPECIAL.findall(z) if a!='⑬']!=[a for a in SPECIAL.findall(human) if a!='⑬']:
     raise ValueError(('tags/special',name,at,human,z))
    # Preserve bytes of unchanged glyphs by using exact substitution for glyph-only edits.
    # Otherwise use the R6 map for ordinary text.
    t=z.translate(enc)
    if (name,at) not in ed:t=dash(s).replace('„','"').replace('“','"')
    if len(t.encode())>sz:
     problems.append([name,at,human,z,'byte limit']);continue
    assert len(s.encode())==sz and t.translate(dec)==z
    if off in text_ptrs:assert text_ptrs[off]==(s,t)
    text_ptrs[off]=(s,t);changed[at]=(r,t)
    # Any text length change must preserve exact terminal event positions.
    if len(chars(s))!=len(chars(t)) or len(chars(s,True))!=len(chars(t,True)):
     a0,b0=chars(s),chars(t);a1,b1=chars(s,True),chars(t,True)
     for cp in range(start,end[start],16):
      if cp not in c:continue
      op,x,y,zv=c[cp];known=str(cp) in refs.get(name,{})
      known_pos=op in (0x0201000a,0x02010014,0x01000000,0x01000001,0x01000002,0x01000003,0x01000005,0x02070007,0x02070008,0x02080000,0x02090000,0x02140000,0x02150000) or op>>16==0x10f
      if known:
       assert refs[name][str(cp)]==[op,x]
       if x==len(a0):nx=len(b0)
       elif x==len(a1):nx=len(b1)
       else:raise ValueError(('event ref',name,at,cp,x,len(a0),len(a1)))
      elif op==0x010e0000 and (x&65535) in (len(a0),len(a1)):
       nx=(x&0xffff0000)|(len(b0) if (x&65535)==len(a0) else len(b1))
      elif known_pos:
       if x==len(a0):nx=len(b0)
       elif x==len(a1):nx=len(b1)
       elif 0<x<len(a1):nx=mapped(a1,b1,x)
       elif 0<x<len(a0):nx=mapped(a0,b0,x)
       else:nx=x
      else:nx=x
      if nx!=x:
       if cp in positions:assert positions[cp]==(x,nx)
       positions[cp]=(x,nx)
       if known:refs[name][str(cp)]=[op,nx]
    audit.append([name,at,human,z,SHA(t.encode())])
    if (name,at) in past:pa['changes'][past[name,at]][-1]=SHA(t.encode())
    counts['msg_rows']+=1;counts['dash_marks']+=human.count('—')+human.count('–')
   footer_original=footers(d);footer_edits={}
   for off,ft in footer_original[2]:
    nt=dash(ft)
    if ft.translate(dec)=='Фуюми «4–5–6»':nt=ft.replace('–','-')
    if nt!=ft:
     assert off not in text_ptrs and len(nt.encode())<=len(ft.encode())
     footer_edits[off]=(ft,nt);counts['footer_names']+=1
   if not changed and not footer_edits:continue
   for r in v:
    if r[4] in text_ptrs and r[1] and r[0] not in changed:raise ValueError(('alias',name,r[0]))
   assert not any(off in text_ptrs for off,t in footer_original[2])
   for off,(s,t) in footer_edits.items():
    oldtxt=s.encode();newtxt=t.encode();assert d[off:off+len(oldtxt)+1]==oldtxt+b'\0';q[off:off+len(oldtxt)+1]=newtxt+bytes(len(oldtxt)+1-len(newtxt))
   for off,(s,t) in text_ptrs.items():
    oldstr=s.encode();new=t.encode();assert d[off:off+len(oldstr)+1]==oldstr+b'\0'
    q[off:off+len(oldstr)+1]=new+bytes(len(oldstr)+1-len(new))
   for at,(r,t) in changed.items():struct.pack_into('>H',q,at,len(t.encode()))
   for cp,(x,nx) in positions.items():assert struct.unpack_from('>I',q,cp+4)[0]==x;struct.pack_into('>I',q,cp+4,nx)
   q=bytes(q);vv=entry_values(q);cc={x[0]:x[1:] for x in cmds(q)}
   for a,b in zip(v,vv):
    if a[0] in changed:assert a[0]==b[0] and a[2:6]==b[2:6] and b[-1]==changed[a[0]][1]
    else:assert a==b
   af=footers(q);assert footer_original[:2]==af[:2] and [(off,footer_edits.get(off,(t,t))[1]) for off,t in footer_original[2]]==af[2]
   for cp,oldc in c.items():assert cc[cp]==(oldc[0],positions[cp][1],*oldc[2:]) if cp in positions else cc[cp]==oldc
   ev=source[name]['end'];by={x[0]:x[-1] for x in vv}
   for at,(cp,modes) in ev.items():assert cc[cp][1] in {len(chars(by[int(at)],m)) for m in modes},(name,at,cc[cp][1])
   for cp,zv in refs.get(name,{}).items():assert cc[int(cp)][:2]==tuple(zv),(name,cp,cc[int(cp)],zv)
   change[name]=q
  elif '/pac/' in name:
   d=e.decoded(old);q=bytearray(d);nm=Path(name).name
   for row in pp_by[nm]:
    _,idx,k,dp,src,want,h=row
    if '—' not in want and '–' not in want:continue
    kk,p,end,n,typ=struct.unpack_from('>IIIHH',d,12+idx*16);assert kk==k
    nn,_,_,ptr,_=struct.unpack_from('>HBBII',d,p+dp);o=p+ptr
    s=d[o:o+nn];assert SHA(s)==h
    new=dash(s.decode()).encode();assert len(new)==len(s);q[o:o+nn]=new
    row[5]=new.decode().translate(dec);row[6]=SHA(new);counts['pac_rows']+=1
   # Only references to active permitted text strings are changed.
   if q!=d:
    q=bytes(q);change[name]=q;pp['members'][nm]['after']=SHA(q)
    if rel in ep['members']:ep['members'][rel]['after']=SHA(q)
  elif '/encount/' in name:
   d=e.decoded(old);q=bytearray(d);r={x[0]:x for x in entry_values(d)}
   for row in ep_by[rel]:
    _,at,v,h=row
    if '—' not in v and '–' not in v:continue
    x=r[at];ptr=x[4];s=x[-1].encode();assert SHA(s)==h
    n=dash(x[-1]).encode();assert len(n)==len(s)
    q[ptr:ptr+len(n)]=n;row[2]=n.decode().translate(dec);row[3]=SHA(n);counts['encount_rows']+=1
   if q!=d:q=bytes(q);change[name]=q;ep['members'][rel]['after']=SHA(q)
  elif '/shop/' in name:
   d=e.decoded(old);q=bytearray(d)
   for row in sp_by[rel]:
    _,at,v,h=row
    if '—' not in v and '–' not in v:continue
    p=struct.unpack_from('>I',d,at)[0];s=d[p:d.index(0,p)];assert SHA(s)==h
    n=dash(s.decode()).encode();assert len(n)==len(s)
    q[p:p+len(n)]=n;row[2]=n.decode().translate(dec);row[3]=SHA(n);counts['shop_rows']+=1
   if q!=d:q=bytes(q);change[name]=q;sp['members'][rel]['after']=SHA(q)
 out=append_par(old,change)
 for q in (pa,pp,ep,sp):q['after']=SHA(out)
 for n,q in [('punctuation-audit.json',pa),('pac-patch.json',pp),('encount-patch.json',ep),('shop-patch.json',sp),('event-reference-updated.json',refs),('event-reference.json',refs)]:save(PK/n,q)
 save(P/'wdr-revision-audit.json',{'counts':dict(counts),'audit':audit,'skips':problems,'review_count':review_count,'members':len(change)})
 print('WDR',counts,'members',len(change),'skips',len(problems),problems[:3],flush=True)
 return out
if __name__=='__main__':
 old=(R/'wdr-r6.par').read_bytes();out=adjust_wdr(old);(P/'wdr-polish.par').write_bytes(out);print(SHA(out))
