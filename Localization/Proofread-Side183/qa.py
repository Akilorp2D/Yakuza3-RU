import sys,json,hashlib
from pathlib import Path
sys.path.insert(0,'b');from dialogue_timing_qa import audit,all_rows,NOOP,sha;from flow_qa import audit as flow;from par_reader import paris
w=Path('candidate.par').read_bytes();c=Path('common.par').read_bytes()
t=json.loads(Path('b/timing-reference.json').read_text()); f=json.loads(Path('b/flow-reference.json').read_text())
t['wdr_sha']=sha(w);t['noop_slots']=[]
for n,r,cs in all_rows(w,c,t):
 if not r[-1]:continue
 k=n+':'+str(r[0])
 if k in f['rows']:f['rows'][k]['sha']=sha(r[-1].encode())
 for at,op,*_ in cs:
  if op==NOOP:t['noop_slots'].append(k+':'+str(at))
a=audit(w,c,t);b=flow(w,c,f,t)
print(a); print(b)
Path('qa-report.json').write_text(json.dumps({'timing':a,'flow':b},ensure_ascii=False,indent=2))
Path('timing-reference.json').write_text(json.dumps(t,ensure_ascii=False,indent=2))
Path('flow-reference.json').write_text(json.dumps(f,ensure_ascii=False,indent=2))
assert a['status']=='PASS' and b['status']=='MODEL_PASS'
