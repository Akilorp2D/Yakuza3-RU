from pathlib import Path
import json,re,hashlib,struct,collections,shutil
from par_reader import paris
from shop_rebuild import rebuild_shop
from shop_parse import parse
P=Path(__file__).parent
ROOT=P.parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
raw=(P/'wdr-encount-final.par').read_bytes()
assert SHA(raw)=='391a2ee1a4c73d473a51a2623e0b8289fc049b30d1f91d1ac8b7f96def88ac9e'
m=json.load(open(ROOT/'r5/glyphmap.json'));enc=str.maketrans(m);dec=str.maketrans({v:k for k,v in m.items()})
rows=json.load(open(P/'shop_rows.json'));groups=json.load(open(P/'shop_groups.json'));rus={}
for f in P.glob('shop_ru*.json'):
 for k,v in json.load(open(f)).items():
  assert k not in rus;rus[k]=v
assert set(rus)=={str(i) for i in range(len(groups))},len(rus)
rus.update(json.load(open(P/'shop_polish.json')))
if (P/'shop_width_patch.json').is_file():rus.update(json.load(open(P/'shop_width_patch.json')))
tags=re.compile(r'<[^<>\n\r]+>|%(?:\d+\$)?[sdf]')
def norm(s):return re.sub(r'<[^<>\n\r]+>','',s).replace('\r\n','\n')
def wrap(s,limit=47):
 # Menu description window in source has up to 3 lines, ~60 ASCII chars.
 # Wrap using a stricter character budget (estimate, not runtime proof).
 words=re.findall(r'<[^<>]+>|[^\s<>]+|\s+|[<>]',re.sub(r'\s+',' ',s).strip())
 lines=[];buf=''
 for word in words:
  if word.isspace():
   if buf and not buf.endswith(' '):buf+=' '
  elif len(norm(buf+word))>limit and buf.strip() and buf.endswith(' '):
   lines.append(buf.rstrip());buf=word
  else:buf+=word
 lines.append(buf.rstrip());return '\n'.join(lines)
# Group -> original unique ids: exact Japanese and tokens were used to dedupe.
ids={}
for i,x in enumerate(groups):
 for k in x['ids']:assert k not in ids;ids[k]=i
g=collections.defaultdict(dict);plan=[];width=[]
for n,at,ptr,s,ja,u in rows:
 v=rus[str(ids[u])]
 # This group may use source %s but empty Japanese: exact placeholder remains.
 v=wrap(v)
 if tags.findall(s)!=tags.findall(v):raise ValueError(('tags',ids[u],s,v))
 assert re.search('[А-Яа-яЁё]',v) or not re.search('[a-zA-Z\u3040-\u9fff]',s),(n,at,v)
 assert not re.search('[\u3040-\u9fff]',v),(n,at,v)
 t=v.translate(enc);assert t.translate(dec)==v
 g[n][at]=t;plan.append([n,at,v,SHA(t.encode())])
 width.append([ids[u],max(len(norm(z)) for z in v.splitlines()),len(v.splitlines())])
out=bytearray(raw);changed={};es=paris(raw)
for e in es:
 rel=e.name.split('/',1)[1]
 if '/shop/' not in e.name:continue
 a=e.decoded(raw);b=rebuild_shop(a,g.get(rel,{}))
 if a==b:continue
 off=(len(out)+2047)//2048*2048;out.extend(bytes(off-len(out)));out.extend(b)
 struct.pack_into('>4I',out,e.record,0,len(b),len(b),off)
 changed[rel]={'before':SHA(a),'after':SHA(b)}
out.extend(bytes((-len(out))%2048));out=bytes(out)
after=paris(out);assert len(es)==len(after)
for a,b in zip(es,after):
 assert a.name==b.name
 rel=a.name.split('/',1)[1]
 if rel in changed:assert SHA(b.decoded(out))==changed[rel]['after']
 else:assert a==b and a.raw(raw)==b.raw(out)
by={e.name.split('/',1)[1]:e for e in after};cache={n:by[n].decoded(out) for n in changed}
vr={n:{r[0]:r[2] for r in parse(b)[1]} for n,b in cache.items()}
for n,at,v,h in plan:assert SHA(vr[n][at].encode())==h and vr[n][at].translate(dec)==v
pkg=P/'shop_package';pkg.mkdir(exist_ok=True)
for f in (P/'encount_package').iterdir():
 if f.is_file() and f.name not in ('append.bin','EncounterFix.py','README-RU.txt','Install-Yui-Yakuza3-Encounter.ps1'):shutil.copyfile(f,pkg/f.name)
for f in ('pac-patch.json','punctuation-audit.json','encount-patch.json'):
 q=json.load(open(pkg/f));q['after']=SHA(out);(pkg/f).write_text(json.dumps(q,ensure_ascii=False,indent=2))
patch={'before':SHA(raw),'after':SHA(out),'before_size':len(raw),'after_size':len(out),'changes':[[i,x,y] for i,(x,y) in enumerate(zip(raw,out)) if x!=y],'members':changed,'rows':plan,'layout':{'max_chars':max(w[1] for w in width),'max_lines':max(w[2] for w in width),'over_3_lines':sorted({w[0] for w in width if w[2]>3})}}
(pkg/'shop-patch.json').write_text(json.dumps(patch,ensure_ascii=False,indent=2));(pkg/'append.bin').write_bytes(out[len(raw):])
(P/'wdr-shop-final.par').write_bytes(out)
print('PASS',len(plan),len(changed),SHA(out),patch['layout'])
