"""Repair only color anchors independently verified in original JA and EN scripts."""
import sys,json,collections,struct,hashlib
from pathlib import Path
from par_reader import paris
from dialogue_timing_qa import groups,normalized,getcap,DEC,WAIT,NOOP
from quest import footers
from color_anchor_audit import proof,by_scene
def sha(x):return hashlib.sha256(x).hexdigest()
def repair(b,E,J,ref):
 out=bytearray(b);counts=collections.Counter();fixed_rows=[];blocked=[]
 for e in paris(b):
  if '/msg/' not in e.name:continue
  scene=e.name.split('/')[-1][3:-4];d=e.decoded(b);rows=groups(d);o=bytearray(d)
  changed={}
  cmd_count=collections.Counter(at for r,c in rows for at,*_ in c)
  for r,c in rows:
   if not r[-1]:continue
   text=r[-1].translate(DEC);mode=ref['mode_overrides'].get(e.name+':'+str(r[0]),'all_sign')
   color=proof(scene,r[0],text,c,mode,E,J) if mode in ('all_sign','all','color','color_sign') else None
   if not color:continue
   counts['source_proven']+=1
   if all(color.get(at,x&65535)==x&65535 for at,op,x,y,z in c):counts['already_aligned']+=1;continue
   counts['misaligned']+=1
   try:
    assert not e.flags&0x80000000 and all(cmd_count[at]==1 for at,*_ in c),'shared/compressed'
    cap=getcap(c);assert cap==len(normalized(text,mode)),'cap'
    fixed={at:color.get(at,x&65535) for at,op,x,y,z in c if not WAIT(op) and op!=NOOP}
    assert list(fixed.values())==sorted(fixed.values()) and all(0<=v<=cap for v in fixed.values()),'fixed noncolor event ordering'
    prev=0;n=[]
    for i,(at,op,x,y,z) in enumerate(c):
     pos=x&65535;high=next((fixed[t[0]] for t in c[i+1:] if t[0] in fixed),cap)
     if at in fixed:np=fixed[at];no=op
     elif WAIT(op) and prev<=pos<=high:np=pos;no=op
     elif WAIT(op):np=prev;no=NOOP
     else:np=min(high,max(prev,pos));no=op
     assert prev<=np<=high and np<=cap,'command ordering'
     prev=np;n.append((at,no,(x&0xffff0000)|np,y,z))
    for a,z in zip(c,n):
     at,op,x,y,w=a
     assert a[0]==z[0] and a[2]>>16==z[2]>>16 and a[3:]==z[3:]
     if at in color:assert op==z[1] and z[2]&65535==color[at]
     elif WAIT(op) or op==NOOP:
      assert z[1] in (op,NOOP)
      if z[1]!=op:counts['neutralized_conflicting_wait']+=1
     else:assert a==z
    for at,op,x,y,z in n:struct.pack_into('>4I',o,at,op,x,y,z)
    changed[r[0]]=(r,n);fixed_rows.append({'scene':scene,'offset':r[0],'mode':mode,'text_sha':sha(r[-1].encode()),'positions':[[at,p] for at,p in color.items()]})
    counts['fixed']+=1
   except AssertionError as x:blocked.append([scene,r[0],str(x)])
  if changed:
   assert footers(o)==footers(d)
   for r,c in groups(o):
    if r[0] in changed:assert (r,c)==changed[r[0]]
   assert len(o)==len(d);out[e.offset:e.offset+e.length]=o
   counts['members_changed']+=1
 counts['blocked']=len(blocked)
 return bytes(out),{'counts':dict(counts),'fixed_rows':fixed_rows,'blocked':blocked,'runtime':'NOT TESTED','before_sha':sha(b),'after_sha':sha(out)}
def verify(b,report):
 assert sha(b)==report['after_sha']
 expected={(x['scene'],x['offset']):x for x in report['fixed_rows']};seen=set()
 for e in paris(b):
  if '/msg/' not in e.name:continue
  scene=e.name.split('/')[-1][3:-4]
  for r,c in groups(e.decoded(b)):
   key=(scene,r[0])
   if key not in expected:continue
   x=expected[key];assert sha(r[-1].encode())==x['text_sha']
   cs={at:(op,p&65535) for at,op,p,y,z in c}
   for at,p in x['positions']:assert cs[at][0]>>16 in (0x0207,0x0208) and cs[at][1]==p
   seen.add(key)
 assert seen==set(expected)
 return len(seen)
if __name__=='__main__':
 E=by_scene(Path('en.par').read_bytes());J=by_scene(Path('ja.par').read_bytes());ref=json.load(open('b/timing-reference.json'))
 b=Path('candidate.par').read_bytes();out,r=repair(b,E,J,ref);assert verify(out,r)==r['counts'].get('fixed',0);Path('candidate.par').write_bytes(out);Path('color-repair-report.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(r['counts'])
