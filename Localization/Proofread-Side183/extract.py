import sys,json,collections
from pathlib import Path
sys.path.insert(0,'b')
from quest import msgs,entry_values,footers
from dialogue_timing_qa import DEC,normalized
E,J,R=[msgs(Path(x).read_bytes()) for x in ('wdr.par','wdr(1).par','current.par')]
print('scene count', len(E),len(J),len(R))
f=Path('scene-index.tsv').open('w',encoding='utf8',errors='backslashreplace')
g=Path('rows.jsonl').open('w',encoding='utf8',errors='backslashreplace')
for k in sorted(E):
 e,j,r=[entry_values(x[k]) for x in (E,J,R)]
 jd={x[0]:x[-1] for x in j};ed={x[0]:x[-1] for x in e}
 for x in r:
  if x[-1]:
   g.write(json.dumps({'scene':k,'offset':x[0],'en':ed.get(x[0],''),'ja':jd.get(x[0],''),'ru':x[-1].translate(DEC)},ensure_ascii=False)+'\n')
 vals=[(x[0],normalized(x[-1],'all_sign')) for x in e if x[-1]]
 first=' | '.join(t.replace('\n',' ') for _,t in vals[:4])
 names=';'.join(t for _,t in footers(E[k])[2])
 f.write(f'{k}\t{len(vals)}\t{names}\t{first}\n')
