from pathlib import Path
import json,re,collections
from par_reader import paris
from quest import entry_values
p=Path(__file__).parent;r=p.parent/'r6';i=p.parent/'r6-input';g=json.load(open(r/'base/glyphmap.json'));dec=str.maketrans({v:k for k,v in g.items()});b=(r/'wdr-r6.par').read_bytes();o=(i/'wdr.par').read_bytes();j=(p/'source/wdr(1).par').read_bytes();oe={e.name.split('/',1)[1]:e for e in paris(o) if '/msg/' in e.name};je={e.name.split('/',1)[1]:e for e in paris(j) if '/msg/' in e.name}
known={(x[0],x[1]) for x in json.load(open(p/'candidates.json'))}
rows=[]
for e in paris(b):
 if not re.search(r'/uid00e600[0-9a-f]{2}\.msg$',e.name):continue
 name=e.name.split('/',1)[1];rr=entry_values(e.decoded(b));en={x[0]:x[-1] for x in entry_values(oe[name].decoded(o))};ja={x[0]:x[-1] for x in entry_values(je[name].decoded(j))}
 for x in rr:
  t=x[-1].translate(dec)
  if not t.strip() or (e.name,x[0]) in known or len(t)<24:continue
  rows.append([e.name,x[0],t,en.get(x[0],''),ja.get(x[0],''),['early_street']])
print(len(rows)); (p/'early-street.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2))
