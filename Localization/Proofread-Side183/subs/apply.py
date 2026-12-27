import sys,pathlib,struct,hashlib,json,re
sys.path.insert(0,'../b')
from par_reader import paris
from dialogue_timing_qa import DEC
P=pathlib.Path;sha=lambda b:hashlib.sha256(b).hexdigest()
ENC=str.maketrans(json.loads(P('../b/glyphmap.json').read_text()))
b=P('current.par').read_bytes();o=bytearray(b);a={e.name:e for e in paris(b)}
ed={}
for l in P('edits.tsv').read_text().splitlines():
 k,t=l.split('\t',1);s,i=k.split(':');ed.setdefault('./'+s+'.csv',{})[int(i)]=t
results=[]
def rows(d):
 s=d.decode('utf-16');return [l.split('\t',2) for l in s.splitlines()]
for k,es in ed.items():
 e=a[k];d=e.decoded(b);r=rows(d)
 assert all(len(l)==3 for l in r)
 for i,t in es.items():
  old=r[i][2].translate(DEC)
  if old==t:continue
  assert len(t.split('\\n'))<=2 and all(len(s)<=50 for s in t.split('\\n')),(k,i,t)
  assert all(ord(c) in ENC or ord(c)<128 or c in '«»…' for c in t),(k,i,t)
  r[i][2]=t.translate(ENC);results.append({'scene':k,'row':i,'before':old,'after':t})
 if not any(x['scene']==k for x in results):continue
 raw=('\r\n'.join('\t'.join(l) for l in r)+('\r\n' if d.decode('utf-16').endswith('\r\n') else '')).encode('utf-16')
 assert len(rows(raw))==len(r)
 o.extend(bytes((-len(o))%2048));off=len(o);o.extend(raw);o.extend(bytes((-len(o))%2048));struct.pack_into('>4I',o,e.record,0,len(raw),len(raw),off)
candidate=bytes(o);after={e.name:e for e in paris(candidate)}
assert after.keys()==a.keys();orig=P('subtitle.par').read_bytes();en={e.name:e for e in paris(orig)}
counts=0;changed=0
for k,e in a.items():
 old=e.decoded(b);new=after[k].decoded(candidate)
 if old!=new:
  changed+=1;assert k in ed
 x,y,z=rows(old),rows(new),rows(en[k].decoded(orig))
 assert len(x)==len(y)==len(z)
 for p,q,r in zip(x,y,z):
  assert p[:2]==q[:2]==r[:2]
 counts+=len(y)
assert counts==3190,counts
P('candidate.par').write_bytes(candidate); P('review-report.json').write_text(json.dumps({'chapter':'All 149 scenes','reviewed_scenes':[k for k in a if k.startswith(('./C01_','./C02_','./C03_','./C04_','./C05_','./C06_','./C07_','./C08_','./C09_','./C10_','./C11_','./C12_','./C20_','./C21_','./C22_','./C23_','./C24_','./C25_','./C26_','./C27_','./C30_','./C31_','./C32_','./C33_','./C34_','./C35_','./C36_','./C37_','./Prologue_Ogre','./adv_s001','./adv_s002','./adv_s003','./adv_s004','./adv_s005','./adv_s006','./adv_s007','./adv_s008'))],'reviewed_cues':sum(len(rows(e.decoded(b))) for k,e in a.items() if k.startswith(('./C01_','./C02_','./C03_','./C04_','./C05_','./C06_','./C07_','./C08_','./C09_','./C10_','./C11_','./C12_','./C20_','./C21_','./C22_','./C23_','./C24_','./C25_','./C26_','./C27_','./C30_','./C31_','./C32_','./C33_','./C34_','./C35_','./C36_','./C37_','./Prologue_Ogre','./adv_s001','./adv_s002','./adv_s003','./adv_s004','./adv_s005','./adv_s006','./adv_s007','./adv_s008'))),'changed':len(results),'changed_scenes':changed,'total_cues':counts,'source':'English original + story context; Japanese subtitle file unavailable','runtime':'NOT TESTED','edits':results},indent=2,ensure_ascii=False))
print(sha(candidate),counts,len(results),changed)
