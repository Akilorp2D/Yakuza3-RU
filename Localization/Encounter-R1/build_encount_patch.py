from pathlib import Path
import json,re,hashlib,struct,collections,shutil
from par_reader import paris
from encount_rebuild import rebuild_encount,norm
from quest import entry_values,footers,cmds
from pac_names import rebuild_pac_names
from pac_rebuild import entries,H,U
P=Path(__file__).parent
ROOT=P.parent
SHA=lambda b:hashlib.sha256(b).hexdigest()
raw=(P/'wdr-pac-final.par').read_bytes()
assert SHA(raw)=='9ffcd45916007affa3646f6841d71f47ddfa6fe8fd8902dd19d468566aa53ecc'
m=json.load(open(ROOT/'r5/glyphmap.json'));enc=str.maketrans(m);dec=str.maketrans({v:k for k,v in m.items()})
rows=json.load(open(P/'encount_rows.json'));rus={}
for f in P.glob('encount_ru*.json'):
 for k,v in json.load(open(f)).items():
  assert k not in rus;rus[k]=v
assert set(rus)=={str(i) for i in range(len(rows))},len(rus)
tags=re.compile(r'<[^<>\n\r]+>|%(?:\d+\$)?[sdf]')
g=collections.defaultdict(dict);plan=[]
def wrap(s,limit=43):
 # Wrap readable lines without splitting tags or placeholders.
 lines=[]
 for line in s.replace('\r\n','\n').split('\n'):
  if len(norm(line))<=limit:lines.append(line);continue
  words=re.findall(r'<[^<>]+>|[^\s<>]+|\s+|[<>]',line);buf=''
  for word in words:
   if word.isspace():
    if buf and not buf.endswith(' '):buf+=' '
   elif len(norm(buf+word))>limit and buf.strip() and buf.endswith(' '):
    lines.append(buf.rstrip());buf=word
   else:buf+=word
  lines.append(buf.rstrip())
 return '\r\n'.join(lines)
# Exact JP pickup format; no extraneous descriptors.
for i,(n,at,ptr,s,ja) in enumerate(rows):
 v=rus[str(i)]
 if ja=='「%s」を入手した':v='Получено: «%s».'
 v=wrap(v)
 assert tags.findall(s)==tags.findall(v),(i,s,v)
 assert re.search('[А-Яа-яЁё]',v) and not re.search('[\u3040-\u9fff]',v),(i,v)
 t=v.translate(enc);assert t.translate(dec)==v
 g[n][at]=t;plan.append([n,at,v,SHA(t.encode())])
speaker_names={'Angry Punk':'Задира','Disgruntled Yakuza':'Недовольный якудза','Irate Thug':'Разъярённый бандит','Man':'Мужчина','Kiryu':'Кирю'}
spk={k:v.translate(enc) for k,v in speaker_names.items()}
labels={'Mack':'Мак','Darts':'Дартс','Darts Explanation':'Правила дартса','Buy Chips':'Купить фишки','Roulette':'Рулетка','Poker':'Покер','Prize Exchange':'Обмен призов','Exchange Prizes':'Обмен призов','Buy Tags':'Купить жетоны','Cee-lo':'Тинтирорин','Koi-koi':'Кой-кой','Billiards':'Бильярд','Blackjack':'Блэкджек','Low Rate Blackjack':'Блэкджек: низкие ставки','High Rate Blackjack':'Блэкджек: высокие ставки','Plain Man':'Мужчина','Weapons Dealer':'Торговец оружием','Mahjong Ranked Battle':'Рейтинговый маджонг','Intermediate':'Средний','Beginner':'Начальный','Advanced':'Высокий','Prizes/Sticks':'Призы и палочки','Cho-han':'Тё-хан','Oicho-kabu':'Ойтё-кабу','Coliseum':'Арена'}
pg=collections.defaultdict(lambda:collections.defaultdict(dict));lp=[]
for n,i,k,c,en,ja in json.load(open(P/'pac_footer_rows.json')):
 v=labels[en];pg[n][i][c]=v.translate(enc);lp.append([n,i,k,c,en,v,SHA(v.translate(enc).encode())])
out=bytearray(raw);changed={};es=paris(raw)
for e in es:
 rel=e.name.split('/',1)[1];nm=Path(e.name).name
 if '/encount/' in e.name:
  a=e.decoded(raw);b=rebuild_encount(a,g[rel],spk)
 elif '/pac/' in e.name and nm in pg:
  a=e.decoded(raw);b=rebuild_pac_names(a,pg[nm])
 else:continue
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
vr={n:{r[0]:r[-1] for r in entry_values(b)} for n,b in cache.items() if n.startswith('encount/')}
for n,at,v,h in plan:assert SHA(vr[n][at].encode())==h and vr[n][at].translate(dec)==v
for n,i,k,c,src,v,h in lp:
 b=cache['pac/'+n];ii,kk,p,q,n,typ=entries(b)[i];d=b[p:p+n];pos=U(d,20);off=U(d,pos+4*c);got=d[off:d.index(0,off)]
 assert kk==k and SHA(got)==h and got.decode().translate(dec)==v
# Persist prior PAC audit with updated footer-only hashes and candidate archive.
pkg=P/'encount_package';pkg.mkdir(exist_ok=True)
for f in (P/'package').iterdir():
 if f.is_file() and f.name not in ('append.bin','StreetFix.py','README-RU.txt','Install-Yui-Yakuza3-PAC.ps1','PAC-Translation-Audit.json'):shutil.copyfile(f,pkg/f.name)
q=json.load(open(pkg/'pac-patch.json'));q['after']=SHA(out)
for nm in pg:
 if nm in q['members']:q['members'][nm]['after']=changed['pac/'+nm]['after']
(pkg/'pac-patch.json').write_text(json.dumps(q,ensure_ascii=False,indent=2))
q=json.load(open(pkg/'punctuation-audit.json'));q['after']=SHA(out);(pkg/'punctuation-audit.json').write_text(json.dumps(q,ensure_ascii=False,indent=2))
patch={'before':SHA(raw),'after':SHA(out),'before_size':len(raw),'after_size':len(out),'changes':[[i,x,y] for i,(x,y) in enumerate(zip(raw,out)) if x!=y],'members':changed,'rows':plan,'speaker_names':speaker_names,'pac_labels':lp}
(pkg/'encount-patch.json').write_text(json.dumps(patch,ensure_ascii=False,indent=2));(pkg/'append.bin').write_bytes(out[len(raw):])
(P/'wdr-encount-final.par').write_bytes(out)
print('PASS',len(plan),len(lp),len(changed),SHA(out))
