import sys,json,collections
from pathlib import Path
sys.path.insert(0,'base')
from dialogue_timing_qa import *
from deep_audit import DEC
from phrase_boundaries import anchors,valid_phrase_wait
ref=json.load(open('base/timing-reference.json'))
oldw=Path('base/payload/02.bin').read_bytes();oldc=Path('base/payload/01.bin').read_bytes();w=Path('rhythm-wdr.par').read_bytes();c=Path('rhythm-common.par').read_bytes()
before,after=all_rows(oldw,oldc,ref),all_rows(w,c,ref)
from itertools import zip_longest
counts=collections.Counter();noop=[];example=[]
for old,new in zip_longest(before,after):
 assert old is not None and new is not None
 n,r,cs=old;nn,rr,cc=new;assert n==nn and r==rr and len(cs)==len(cc)
 if not r[-1]:assert cs==cc;continue
 key=n+':'+str(r[0]);mode=ref['mode_overrides'].get(key,'all_sign');t=normalized(r[-1].translate(DEC),mode);L=getcap(cs);assert L==getcap(cc)==len(t)
 counts['rows']+=1
 bounds=anchors(t);used=set();prev=-1
 for a,b in zip(cs,cc):
  assert a[0]==b[0] and a[2]>>16==b[2]>>16 and a[3:]==b[3:]
  p=b[2]&65535;assert prev<=p<=L;prev=p
  if a[1]>>24 in (1,3):counts['mandatory_exact']+=1;assert a==b
  if not WAIT(a[1]) and a[1]!=NOOP:assert a==b;counts['other_exact']+=1
  if a[1]==NOOP:assert b[1]==NOOP
  if WAIT(a[1]):
   counts['before_active']+=1
   if not valid_phrase_wait(t,a[2]&65535):counts['before_bad_phrase']+=1
   assert b[1] in (a[1],NOOP)
  if WAIT(b[1]):
   counts['after_active']+=1
   k=next((k for k,ps in bounds.items() if p in ps),None)
   assert k is not None and k not in used,(key,p,t)
   used.add(k)
  if b[1]==NOOP:noop.append(key+':'+str(b[0]))
 if key=='wdr_en/msg/uid00b50154.msg:612':
  example=[t,[x[2]&65535 for x in cs if WAIT(x[1])],[x[2]&65535 for x in cc if WAIT(x[1])]]
  assert example[-1]==[14,34,48]
assert counts['rows']==57402 and counts['mandatory_exact']==137054 and counts['before_bad_phrase']>0
ref['wdr_sha']=sha(w);ref['common_sha']=sha(c);ref['noop_slots']=noop
Path('timing-reference-r2.json').write_text(json.dumps(ref,ensure_ascii=False,indent=2),encoding='utf8')
r=audit(w,c,ref);assert r['status']=='PASS',r
Path('rhythm-independent.json').write_text(json.dumps({'comparison':dict(counts),'example':example,'after':r,'runtime':'NOT TESTED'},ensure_ascii=False,indent=2),encoding='utf8')
print(dict(counts),r,example,flush=True)
