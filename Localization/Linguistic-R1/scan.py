from pathlib import Path
import json,re,collections
from par_reader import paris
from quest import entry_values
P=Path(__file__).parent;R=P.parent/'r6';I=P.parent/'r6-input'
g=json.load(open(R/'base/glyphmap.json'));dec=str.maketrans({v:k for k,v in g.items()});enc=str.maketrans(g)
b=(R/'wdr-r6.par').read_bytes();o=(I/'wdr.par').read_bytes();j=(P/'source/wdr(1).par').read_bytes()
oe={e.name.split('/',1)[1]:e for e in paris(o) if '/msg/' in e.name};je={e.name.split('/',1)[1]:e for e in paris(j) if '/msg/' in e.name}
patterns={'literal_metaphor':r'организм|это как у|сделать смысл|позвонить звонок|иметь смысл в том|это как это|брать преимущество|хорошее время|сделать время',
'heat':r'\bжар(?:а|ом|у|е)?\b|\bжар(?:кий|кая|кое)\b',
'style':r'\b(?:получить удовольствие от|заставляет меня чувствовать|я имею в виду|в смысле того, что|делаю всё возможное|чувствую себя как|всё, что тебе нужно сделать|у меня есть ощущение|это имеет смысл|что насчёт того, чтобы|я не могу не|стоит ли мне)\b',
'term':r'Камуро[- ]т[ёе]|Камуро[- ]чо|Подсолнух|Кадзума Кириу|Кирью|Кирюю',
'dup':r'(?i)\b([а-яё]{3,})\s+\1\b',
'badpunct':r'\w[⑬]\w|[„“]|[А-Яа-яё]\.\.[А-Яа-яё]|[!?]\.\s',
'latin':r'(?i)\b(?:Eng plz|undefined|NULL|placeholder|TODO)\b'}
def scan():
 rows=[];flags=collections.Counter();total=0;badalign=[]
 for e in paris(b):
  if '/msg/' not in e.name:continue
  name=e.name.split('/',1)[1];rr=entry_values(e.decoded(b));en=entry_values(oe[name].decoded(o));ja=entry_values(je[name].decoded(j))
  em={x[0]:x[-1] for x in en};jm={x[0]:x[-1] for x in ja}
  for x in rr:
   t=x[-1].translate(dec)
   if not t.strip():continue
   total+=1
   s=t
   # exclude tag contents so term matching cannot touch engine controls
   clean=re.sub(r'<[^<>\n\r]+>','',s);ff=[k for k,p in patterns.items() if re.search(p,clean,re.I)]
   if 'heat' in ff and not re.search(r'heat|heat gauge|ヒート',em.get(x[0],'')+' '+jm.get(x[0],''),re.I):ff.remove('heat')
   if not ff:continue
   flags.update(ff);rows.append([e.name,x[0],t,em.get(x[0],''),jm.get(x[0],''),ff])
 print('active',total,'candidate',len(rows),'flags',flags)
 (P/'candidates.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
 for k in patterns:
  a=[r for r in rows if k in r[-1]]
  print(k,len(a),*[x[2][:100] for x in a[:6]],sep='\n')
if __name__=='__main__':scan()
