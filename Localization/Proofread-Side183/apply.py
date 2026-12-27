import sys,json,hashlib,collections,struct,re,difflib
from pathlib import Path
sys.path.insert(0,'b')
from quest import entry_values,footers
from dialogue_timing_qa import groups,DEC,normalized,getcap,WAIT,NOOP,TAG
from flow_qa import displayed_lines,risk,fit_segments
from phrase_boundaries import anchors
from par_reader import paris
from color_anchor_audit import proof,by_scene
E=by_scene(Path("en.par").read_bytes());J=by_scene(Path("ja.par").read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
ENC=str.maketrans(json.loads(Path('b/glyphmap.json').read_text()))
ref=json.loads(Path('b/timing-reference.json').read_text())
fref=json.loads(Path('b/flow-reference.json').read_text())
base=Path('current.par').read_bytes()
out=bytearray(base)
edits=collections.defaultdict(dict)
for line in Path('edits.tsv').read_text().splitlines():
 ids,t=line.split('\t',1)
 for id in ids.split(','):
  s,p=id.split(':'); assert int(p) not in edits[s];edits[s][int(p)]=t
results=[];blocked=[];members={}
for e in paris(base):
 n=e.name.split('/')[-1][3:-4]
 if n not in edits:continue
 assert not e.flags&0x80000000
 d=e.raw(base);o=bytearray(d);rows=groups(d);by={r[0]:(r,c) for r,c in rows}
 ps=sorted(set(r[4] for r,c in rows));vb,nm,fs=footers(d)
 nextp=dict(zip(ps,ps[1:]+[vb]))
 for p,new in edits[n].items():
  r,c=by[p];old=r[-1].translate(DEC)
  key=e.name+':'+str(p)
  mode=ref['mode_overrides'].get(key,'all_sign')
  before=normalized(old,mode);cap=getcap(c)
  try:
   assert cap==len(before)
   assert [m[0] for m in TAG.finditer(old)]==[m[0] for m in TAG.finditer(new)],'tags'
   # Keep original line count where possible; choose meaningful wrapping, no extra orphan.
   oldlines=old.count('\n')+1
   if oldlines<=3:
    layout=fit_segments(new,3)
    if layout is not None:new=layout
    if old.count('\r\n') and new.count('\n')>=old.count('\r\n'):
     new=new.replace('\r\n','\n').replace('\n','\r\n',old.count('\r\n'))
    assert displayed_lines(new)<=3 and (not risk(new) or key in fref.get('orphan_excluded',{})),'layout'
   assert all(ord(x) in ENC or ord(x)<128 or x in '…»«’“”⑬⑮♪' for x in new),'glyph'
   raw=new.translate(ENC);newbytes=raw.encode();end=nextp[r[4]]
   assert sum(x[4]==r[4] for x,_ in rows)==1,'shared text'
   assert len(newbytes)+1<=end-r[4],f'capacity {len(newbytes)+1}>{end-r[4]}'
   assert not any(d[r[4]+r[1]+1:end]),'nonzero pad'
   after=normalized(new,mode);L=len(after)
   # Fixed mandatory anchor positions: preserve exact prefix for middle events; move end events.
   def fixed_positions(color=None):
    fixed={}
    for at,op,x,y,z in c:
     pos=x&65535
     if op>>24 in (1,3) or (not WAIT(op) and op!=NOOP):
      if color and at in color:v=color[at]
      elif pos==0:v=0
      elif pos==cap:v=L
      elif before[:pos]==after[:pos]:v=pos
      else:raise AssertionError(f'nonterminal command {hex(op)} at {pos}')
      fixed[at]=v
    return fixed
   try:fixed=fixed_positions()
   except AssertionError:
    color=proof(n,p,new,c,mode,E,J) if mode in ("all_sign","all","color","color_sign") else None
    if not color:raise
    fixed=fixed_positions(color)
   # Only optional wait/noop slots can be changed. Reserve no duplicate pause anchor.
   marks=anchors(after);used=set();prev=0;cmdpatch=[]
   for i,(at,op,x,y,z) in enumerate(c):
    pos=x&65535
    high=next((fixed[t[0]] for t in c[i+1:] if t[0] in fixed),L)
    if at in fixed:np=fixed[at];no=op
    elif WAIT(op):
     choices=[(abs(a-pos*L/max(cap,1)),a,q) for a,qs in marks.items() if a not in used for q in qs if prev<=q<=high and q>0 and (q==L or (q<len(after) and ((after[q].isspace() and not after[q-1].isspace()) or (after[q-1].isspace() and not after[q].isspace()))))]
     if choices:
      _,a,np=min(choices);used.add(a)
      k=a-1
      while k>=0 and after[k] in '»”"\')]}':k-=1
      dur=10 if k>=0 and after[k] in ',;:' and np<L else 20
      no=(op&0xffff0000)|dur
     else:np=prev;no=NOOP
    else:np=min(high,max(prev,round(pos*L/max(cap,1))));no=op
    assert prev<=np<=high and np<=L
    prev=np
    cmdpatch.append((at,no,(x&0xffff0000)|np,y,z))
   # Verify exclusive command location
   cs=set(t[0] for t in c)
   assert all(not cs.intersection(t[0] for t in cc) for rr,cc in rows if rr[0]!=p),'shared commands'
   o[r[4]:end]=newbytes+bytes(end-r[4]-len(newbytes))
   struct.pack_into('>H',o,p,len(newbytes))
   for at,no,x,y,z in cmdpatch:struct.pack_into('>4I',o,at,no,x,y,z)
   # ensure changed record parses, same footer/metadata and other rows unchanged later
   results.append({'scene':n,'offset':p,'before':old,'after':new})
  except AssertionError as ex:blocked.append((n,p,str(ex),old,new))
 if o!=d:
  assert footers(o)==footers(d)
  oldg={r[0]:(r,c) for r,c in rows};newg={r[0]:(r,c) for r,c in groups(o)}
  changed={r['offset'] for r in results if r['scene']==n}
  for p,(r,c) in oldg.items():
   rr,cc=newg[p]
   if p not in changed:assert (r,c)==(rr,cc)
   else:
    assert r[0]==rr[0] and r[2:6]==rr[2:6] and len(c)==len(cc)
    for x,y in zip(c,cc):
     assert x[0]==y[0] and x[2]>>16==y[2]>>16 and x[3:]==y[3:]
     if not WAIT(x[1]) and x[1]!=NOOP:assert x[1]==y[1]
  assert len(o)==len(d);out[e.offset:e.offset+e.length]=o
  members[e.name]=(e.offset,d,bytes(o))
print('APPLIED',len(results),'BLOCKED',len(blocked),'MEMBERS',len(members))
for x in blocked:print(x[0],x[1],x[2],x[4].replace('\n',' / '))
Path('candidate.par').write_bytes(out)
Path('apply-results.json').write_text(json.dumps({'applied':results,'blocked':blocked,'sha':sha(out)},ensure_ascii=False,indent=2))
