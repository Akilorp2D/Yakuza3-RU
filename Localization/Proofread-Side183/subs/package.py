import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'../b')
from par_reader import paris
sha=lambda b:hashlib.sha256(b).hexdigest()
r=Path('release');a=Path('current.par').read_bytes();b=Path('candidate.par').read_bytes()
ae={e.name:e for e in paris(a)};be={e.name:e for e in paris(b)}
fixed=[]
for k,e in ae.items():
 q=be[k]
 if q!=e:
  fixed.append({'name':k,'offset':e.record,'before':a[e.record:e.record+16].hex(),'after':b[e.record:e.record+16].hex()})
# Every byte changed in the old region is exactly a member-table edit.
x=bytearray(a)
for p in fixed:x[p['offset']:p['offset']+16]=bytes.fromhex(p['after'])
assert x==b[:len(a)]
tail=b[len(a):];(r/'append.bin').write_bytes(tail)
plan={'base':sha(a),'fixed':sha(b),'exe':'8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b','tail_sha':sha(tail),'table':fixed,'members':{k:sha(e.decoded(b)) for k,e in be.items()},'timing':{k:sha(repr([l.split('\t',2)[:2] for l in e.decoded(a).decode('utf-16').splitlines()]).encode()) for k,e in ae.items()},'review_sha':sha((r/'review-report.json').read_bytes())}
raw=json.dumps(plan,indent=2).encode();(r/'plan.json').write_bytes(raw)
print('plan',sha(raw),'targets',len(fixed))
