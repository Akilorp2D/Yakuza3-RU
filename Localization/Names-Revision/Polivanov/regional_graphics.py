from pathlib import Path
import hashlib,json
from par_reader import paris
from build_text_candidate import append_par
H=lambda b:hashlib.sha256(b).hexdigest()
def apply_regional_graphics(old, plan, patches):
 entries={e.name:e for e in paris(old)}; updates={}
 for name,repl in plan.items():
  e=entries[name]; source=e.decoded(old)
  if isinstance(repl,dict): target=apply_regional_graphics(source,repl,patches)
  else:
   p=patches[repl];assert len(source)==p['size'] and H(source)==p['before'];q=bytearray(source)
   for off,h in p['spans']:
    b=bytes.fromhex(h);assert 128<=off and off+len(b)<=len(q);q[off:off+len(b)]=b
   target=bytes(q);assert H(target)==p['after'] and target[:128]==source[:128]
  updates[name]=target
 return append_par(old,updates)

def add_regional(cur,changed,reports):
 data=json.loads((Path(__file__).parent/'regional-patches.json').read_text('utf8'))
 for rel,plan in data['plans'].items():
  old=cur.read(rel);result=apply_regional_graphics(old,plan,data['patches']);changed[rel]=result;reports.append({'path':rel,'mode':'Exact DDS regional byte patches; PAR layout and bytes outside nine targeted members preserved','sha256':H(result),'size':len(result),'members':list(plan)})
