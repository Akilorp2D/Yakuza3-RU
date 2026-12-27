"""Static reproduction of CMsgPlay reveal reachability, progression and pause boundaries.
The executable version is pinned by the installer. This is not a game launch.
"""
import json,re,struct,hashlib,collections
from pathlib import Path
from quest import entry_values,cmds
from par_reader import paris
from phrase_boundaries import anchors
ROOT=Path(__file__).parent
DEC=str.maketrans({v:k for k,v in json.loads((ROOT/'glyphmap.json').read_text(encoding='utf8')).items()})
TAG=re.compile(r'<[^<>\r\n]+>')
WAIT=lambda op:op>>16==0x0201
NOOP=0x02030000
sha=lambda b:hashlib.sha256(b).hexdigest()
def normalized(t,mode):
 t=t.replace('\r\n','\n').replace('\r','\n')
 def repl(m):
  v=m[0]
  if mode=='raw':return v
  if mode=='color':return '' if v.startswith('<Color:') else v
  if mode=='color_sign':return '' if v.startswith('<Color:') else ('■' if v.startswith('<Sign') else v)
  if mode=='all_sign':return '■' if v.startswith('<Sign') else ''
  if mode=='all':return ''
  raise ValueError(mode)
 return TAG.sub(repl,t)
def groups(d):
 v=entry_values(d);c={at:(op,x,y,z) for at,op,x,y,z in cmds(d)}
 if not v:return []
 p=sorted(set(r[5] for r in v));end=dict(zip(p,p[1:]+[min(r[4] for r in v)]))
 return [(r,[(at,*c[at]) for at in range(r[5],end[r[5]],16) if at in c]) for r in v]
def getcap(c):
 q=[x for x in c if x[1]>>16==0x0100]
 return q[-1][2]&65535 if q else None
def valid_wait(t,p):
 if not 0<p<=len(t):return False
 if any(m.start()<p<m.end() for m in TAG.finditer(t)):return False
 if p==len(t):return True
 if t[p] in '.,!?…:;»)]':return False
 return (t[p].isspace() and not t[p-1].isspace()) or (t[p-1].isspace() and not t[p].isspace())
def pursuit_ptrs(d):
 a,c,h,end=struct.unpack_from('>HHII',d);assert (a,c,h,end)==(4,29,12,1268)
 out={}
 for i in range(a):
  n,p=struct.unpack_from('>II',d,h+8*i)
  for j in range(n):
   count,o,flag=struct.unpack_from('>III',d,p+12*j)
   for k in range(count):out[o+4*k]=struct.unpack_from('>I',d,o+4*k)[0]
 assert len(out)==175
 return out
def descriptor(d,start,dp):
 size,n,f,o,cp=struct.unpack_from('>HBBII',d,start+dp)
 t=d[start+o:start+o+size];assert d[start+o+size]==0 and b'\0' not in t
 return (dp,size,n,f,o,cp,t.decode()),[(cp+i*16,*struct.unpack_from('>4I',d,start+cp+i*16)) for i in range(n)]
def all_rows(wdr,common,ref):
 pac=collections.defaultdict(list)
 for n,j,dp,k in ref['pac_rows']:pac[n].append((j,dp,k))
 for e in paris(wdr):
  if '/msg/' in e.name or '/encount/' in e.name:
   for row,c in groups(e.decoded(wdr)):yield e.name,row,c
  elif '/pac/' in e.name and Path(e.name).name in pac:
   d=e.decoded(wdr)
   for j,dp,k in pac[Path(e.name).name]:
    kk,p,q,size,ty=struct.unpack_from('>IIIHH',d,12+j*16);assert kk==k
    row,c=descriptor(d,p,dp);yield e.name+':'+str(j),row,c
 e=next(x for x in paris(common) if x.name=='common/pac_encount.bin');d=e.decoded(common);p=pursuit_ptrs(d)
 for slot,dp in ref['common_rows']:
  row,c=descriptor(d,p[slot],dp);yield e.name+':'+str(slot),row,c
def audit(wdr,common,ref,exact=True):
 counts=collections.Counter();problems=collections.Counter();examples=collections.defaultdict(list);seen=set()
 def fail(k,loc,detail):
  problems[k]+=1
  if len(examples[k])<12:examples[k].append([loc,detail])
 noop_seen=set()
 for n,r,c in all_rows(wdr,common,ref):
  if not r[-1]:continue
  key=n+':'+str(r[0]);assert key not in seen;seen.add(key)
  mode=ref['mode_overrides'].get(key,'all_sign');t=normalized(r[-1],mode);L=getcap(c)
  counts['text_rows']+=1
  if '/msg/' in n:counts['scenario_rows']+=1
  elif '/encount/' in n:counts['encounter_rows']+=1
  elif '/pac/' in n:counts['pac_rows']+=1
  else:counts['common_rows']+=1
  if L!=len(t):fail('cap',key,[L,len(t)])
  if L is None:continue
  prev=-1;pw=-1;phrase=anchors(t.translate(DEC));phrase_seen=set()
  for at,op,x,y,z in c:
   pos=x&65535;counts['commands']+=1
   if op>>24 in (1,3):counts['mandatory_commands']+=1
   if pos>L:fail('mandatory_unreachable' if op>>24 in (1,3) else 'other_unreachable',key,[at,hex(op),pos,L])
   if pos<prev:fail('nonmonotone_commands',key,[at,prev,pos])
   prev=pos
   if WAIT(op):
    counts['active_waits']+=1
    if not valid_wait(t,pos):fail('wait_not_boundary',key,[at,pos,len(t)])
    if pos<=pw:fail('repeat_wait',key,[at,pw,pos])
    pw=pos
    a=next((k for k,ps in phrase.items() if pos in ps),None)
    if a is None:fail('pause_inside_phrase',key,[at,pos,len(t)])
    elif a in phrase_seen:fail('repeat_phrase_pause',key,[at,pos,a])
    else:phrase_seen.add(a);counts['phrase_boundary_waits']+=1
   if op==NOOP:counts['neutralized_waits']+=1;noop_seen.add(key+':'+str(at))
 if exact:
  if sha(wdr)!=ref['wdr_sha'] or sha(common)!=ref['common_sha']:fail('archive_hash','archives','not exact expected')
  if counts['text_rows']!=ref['text_rows']:fail('coverage','rows',counts['text_rows'])
  if noop_seen!=set(ref['noop_slots']):fail('noop_scope','slots',len(noop_seen))
 return {'status':'PASS' if not problems else 'FAIL','counts':dict(counts),'problems':dict(problems),'examples':dict(examples),'runtime':'NOT TESTED'}
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--game',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 ref=json.loads((ROOT/'timing-reference.json').read_text(encoding='utf8'))
 r=audit((a.game/'data/wdr_par_en/wdr.par').read_bytes(),(a.game/'data/wdr_par_en/common.par').read_bytes(),ref)
 a.out.mkdir(parents=True,exist_ok=True);(a.out/'dialogue-timing-report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2),encoding='utf8')
 print('Диалоги:',r['status'],r['counts'],'Проблем:',r['problems'],'; игра не запускалась',flush=True)
 raise SystemExit(0 if r['status']=='PASS' else 2)
