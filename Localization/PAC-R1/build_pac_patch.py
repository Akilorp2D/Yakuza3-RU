from pac_rebuild import *
from par_reader import paris
import zipfile,shutil
P=Path(__file__).parent
ROOT=P.parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
raw=(ROOT/'punctuation/wdr-punctuation.par').read_bytes()
assert SHA(raw)=='ba0e126463d2efc70f4e1ce28a621649fcb8777038eb6658dec7597e432a8043'
rows=json.load(open(P/'desc_rows.json'));rus={}
for f in sorted(P.glob('pac_ru*.json')):
 for k,v in json.load(open(f)).items():
  assert k not in rus;rus[k]=v
assert set(rus)=={str(i) for i in range(len(rows))},len(rus)
m=json.load(open(ROOT/'r5/glyphmap.json'));enc=str.maketrans(m);dec=str.maketrans({v:k for k,v in m.items()})
tags=re.compile(r'<[^<>\n\r]+>|%(?:\d+\$)?[sdf]')
# Use names actually present in the R5 ability table, not fresh invented variants.
subs={'Обезоруживание Комаки':'Разоружение Комаки','обезоруживание Комаки':'разоружение Комаки','Парные короткие мечи: призрачный волк':'Два клинка: хитрый волк','парные короткие мечи: призрачный волк':'два клинка: хитрый волк','Приём пыла царя драконов':'Приём царя драконов Комаки','приём пыла царя драконов':'приём царя драконов Комаки','Тафнесс Z':'Таффнесс Зет','Тафнесс ZZ':'Таффнесс Зет-Зет'}
def wrap(s,limit=38):
 # Tags stay exactly in sequence; measure only visible text. Existing manual
 # break retained unless its line needs further wrapping.
 lines=[]
 for line in s.replace('\r\n','\n').split('\n'):
  if len(norm(line))<=limit:lines.append(line);continue
  # tokenize tag+visible words; only split on whitespace outside tags
  words=re.findall(r'<[^<>]+>|[^\s<>]+|\s+|[<>]',line)
  buf=''
  for word in words:
   if word.isspace():
    if buf and not buf.endswith(' '):buf+=' '
   elif len(norm(buf+word))>limit and buf.strip():
    # If we're in the middle of word separated by a tag, don't sever it.
    if buf.endswith(' '):
     lines.append(buf.rstrip());buf=word
    else:buf+=word
   else:buf+=word
  lines.append(buf.rstrip())
 return '\r\n'.join(lines)
# Exact screenshot has primary Japanese 心配だわ…; normalize this one explicitly.
for i,row in enumerate(rows):
 if row[7]=="I'm freaking out...!":rus[str(i)]='Я волнуюсь…!'
g=collections.defaultdict(lambda:collections.defaultdict(dict));plan=[];width=[]
for i,row in enumerate(rows):
 name,idx,k,off,dp,tp,cp,s,cmd,ja=row
 v=rus[str(i)]
 for a,z in sorted(subs.items(),key=lambda x:-len(x[0])):v=v.replace(a,z)
 v=wrap(v)
 if not v.strip() or tags.findall(s)!=tags.findall(v):raise ValueError(('tags',i,s,v))
 # Non-Russian names / punctuation are preserved; Japanese chars in tagged
 # item labels must not survive accidentally.
 if re.search('[\u3040-\u9fff]',v):raise ValueError(('Japanese remains',i,v))
 encoded=v.translate(enc)
 assert encoded.translate(dec)==v,(i,v,encoded.translate(dec))
 assert re.search('[А-Яа-яЁё]',v),(i,v)
 g[name][idx][dp]=encoded
 plan.append([name,idx,k,dp,s,v,SHA(encoded.encode())])
 width.append([i,max((len(norm(x)) for x in v.splitlines()),default=0),len(v.splitlines())])
members={Path(e.name).name:e for e in paris(raw) if '/pac/' in e.name}
out=bytearray(raw);updated={}
for name,edits in sorted(g.items()):
 e=members[name];old=e.decoded(raw);new=rebuild_pac(old,edits)
 off=(len(out)+2047)//2048*2048;out.extend(bytes(off-len(out)));out.extend(new)
 struct.pack_into('>4I',out,e.record,0,len(new),len(new),off)
 updated[name]={'before':SHA(old),'after':SHA(new),'records':len(edits),'texts':sum(len(v) for v in edits.values())}
 print(name,updated[name]['records'],updated[name]['texts'],flush=True)
out.extend(bytes((-len(out))%2048));out=bytes(out)
new_es=paris(out);old_es=paris(raw);assert len(new_es)==len(old_es)
for a,b in zip(old_es,new_es):
 assert a.name==b.name
 name=Path(a.name).name
 if '/pac/' in a.name and name in updated:
  assert SHA(b.decoded(out))==updated[name]['after']
 else:assert a==b and a.raw(raw)==b.raw(out)
# Inspect each final descriptor by its original stable record id and descriptor id.
by={Path(e.name).name:e for e in new_es if '/pac/' in e.name}
cache={name:by[name].decoded(out) for name in updated}; tables={name:entries(b) for name,b in cache.items()}
seen=0
for name,idx,k,dp,s,v,h in plan:
 b=cache[name];ii,kk,p,q,n,typ=tables[name][idx];d=b[p:p+n]
 assert ii==idx and kk==k
 nn,cc,ff,ptr,cp=struct.unpack_from('>HBBII',d,dp)
 final=d[ptr:ptr+nn];assert d[ptr+nn]==0 and SHA(final)==h and final.decode().translate(dec)==v
 assert U(d,cp+16*(cc-1)+4)==len(norm(final.decode()))
 seen+=1
# Exact user-visible English line must be gone.
assert b"I'm freaking out...!" not in by['pac_STID_ST_KAMURO.bin'].decoded(out)
assert seen==len(rows)
(Path('wdr-pac-final.par')).write_bytes(out)
# Use the same guarded compact append format as earlier, with exact header edits.
p=P/'package';p.mkdir(exist_ok=True)
changes=[[i,a,b] for i,(a,b) in enumerate(zip(raw,out)) if a!=b]
(p/'append.bin').write_bytes(out[len(raw):])
patch={'before':SHA(raw),'after':SHA(out),'before_size':len(raw),'after_size':len(out),'changes':changes,'member_count':len(old_es),'members':updated,'rows':plan,'layout':{'method':'static visible-character width; no runtime claim','max_line':max(w[1] for w in width),'max_lines':max(w[2] for w in width),'over_38':[w for w in width if w[1]>38]}}
(p/'pac-patch.json').write_text(json.dumps(patch,ensure_ascii=False,indent=2),encoding='utf-8')
(P/'PAC-Translation-Audit.json').write_text(json.dumps({'status':'PASS','rows':seen,'members':len(updated),'sha256':SHA(out),'layout':patch['layout']},ensure_ascii=False,indent=2))
for n in ('par.py','quest.py','glyphmap.json','source-reference.json','event-reference-updated.json','verify_punctuation.py','punctuation-audit.json'):
 shutil.copyfile(ROOT/'punctuation/package'/n,p/n)
audit=json.load(open(p/'punctuation-audit.json'));audit['after']=SHA(out);(p/'punctuation-audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
shutil.copyfile(ROOT/'r5/par_reader.py',p/'par_reader.py')
print('PASS',seen,len(updated),SHA(out),patch['layout'],flush=True)
