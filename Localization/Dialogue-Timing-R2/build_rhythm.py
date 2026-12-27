from pathlib import Path
import sys,json,collections,struct,hashlib,functools
sys.path.insert(0,'base')
from dialogue_timing_qa import *
from deep_audit import DEC
from phrase_boundaries import anchors,valid_phrase_wait
R=Path('base')
ref=json.loads((R/'timing-reference.json').read_text(encoding='utf8'))
w=(R/'payload/02.bin').read_bytes();c=(R/'payload/01.bin').read_bytes()
assert sha(w)==ref['wdr_sha'] and sha(c)==ref['common_sha']
stats=collections.Counter();changes=[];member_hashes={};examples=[]
def optimize(n,r,cs):
 if not r[-1]:return {}
 key=n+':'+str(r[0]);mode=ref['mode_overrides'].get(key,'all_sign');t=normalized(r[-1].translate(DEC),mode);L=getcap(cs);assert L==len(t)
 stats['text_rows']+=1
 a=anchors(t);used=set();res=[list(x) for x in cs]
 def segment(l,h,lo,hi):
  active=[i for i in range(l,h) if WAIT(cs[i][1])]
  if not active:return
  stats['active_before']+=len(active)
  # Do not add a terminal pause if the original had none in this interval.
  has_end=any(cs[i][2]&65535==L for i in active)
  opts=[(k,[p for p in vs if lo<=p<=hi and p>0]) for k,vs in a.items() if k not in used and (k!=L or has_end)]
  opts=[(k,vs)for k,vs in opts if vs]
  # Ordered maximum-cardinality matching. Minimize displacement among ties.
  @functools.lru_cache(None)
  def dp(i,j):
   if i==len(active) or j==len(opts):return (0,0,())
   cand=[dp(i+1,j),dp(i,j+1)]
   idx=active[i];old=cs[idx][2]&65535;anchor,ps=opts[j];pos=min(ps,key=lambda p:(abs(p-old),p))
   cnt,cost,tail=dp(i+1,j+1)
   cand.append((cnt+1,cost-abs(pos-old),((idx,anchor,pos),)+tail))
   return max(cand,key=lambda x:(x[0],x[1]))
  assigned={i:(anchor,p) for i,anchor,p in dp(0,0)[2]}
  for i,(anchor,p) in assigned.items():
   used.add(anchor);res[i][2]=(res[i][2]&0xffff0000)|p
   if p!=(cs[i][2]&65535):stats['moved']+=1
  for i in active:
   if i not in assigned:res[i][1]=NOOP;stats['neutralized']+=1
  # No-op positions carry no timing effects, but keep the ordered command table invariant.
  prev=lo
  for i in range(l,h):
   if WAIT(res[i][1]):prev=res[i][2]&65535
   else:
    # Place no-op at a reachable position without crossing next meaningful command.
    upper=next((res[j][2]&65535 for j in range(i+1,h) if WAIT(res[j][1])),hi)
    pos=max(prev,min(upper,res[i][2]&65535))
    res[i][2]=(res[i][2]&0xffff0000)|pos;prev=pos
 lo=0;start=0
 for i,x in enumerate(cs):
  if WAIT(x[1]) or x[1]==NOOP:continue
  segment(start,i,lo,x[2]&65535);lo=x[2]&65535;start=i+1
 segment(start,len(cs),lo,L)
 prev=-1;visible=[]
 for x in res:
  p=x[2]&65535;assert prev<=p<=L,(key,prev,p);prev=p
  if WAIT(x[1]):
   assert valid_phrase_wait(t,p),(key,p,t)
   aa=next(k for k,vs in a.items() if p in vs);assert aa not in visible
   visible.append(aa);stats['active_after']+=1
 if key=='wdr_en/msg/uid00b50154.msg:612':
  print('REPRO',repr(t),'old',[x[2]&65535 for x in cs if WAIT(x[1])],'new',[x[2]&65535 for x in res if WAIT(x[1])],flush=True)
  assert visible==[14,34,48]
  examples.append({'key':key,'ru':t,'old':[x[2]&65535 for x in cs if WAIT(x[1])],'new':[x[2]&65535 for x in res if WAIT(x[1])]})
 vals={}
 for old,new in zip(cs,res):
  if tuple(new)==old:continue
  assert (WAIT(old[1]) or old[1]==NOOP) and (new[1]==old[1] or new[1]==NOOP)
  assert (old[2]>>16,old[3],old[4])==(new[2]>>16,new[3],new[4])
  vals[old[0]]=tuple(new[1:]);changes.append([key,old[0],old[1],old[2],new[1],new[2]])
 if vals:stats['changed_rows']+=1
 return vals
def apply_member(out,e,old,new):
 if new==old:return
 member_hashes[e.name]=[sha(old),sha(new)];stats['changed_members']+=1
 if not e.flags&0x80000000:
  assert len(old)==len(new);out[e.offset:e.offset+len(new)]=new
 else:
  pos=(len(out)+2047)//2048*2048;out.extend(b'\0'*(pos-len(out)));out.extend(new);struct.pack_into('>4I',out,e.record,e.flags&0x7fffffff,len(new),len(new),pos)
pac=collections.defaultdict(list)
for n,j,dp,k in ref['pac_rows']:pac[n].append((j,dp,k))
out=bytearray(w)
for i,e in enumerate(paris(w),1):
 old=e.decoded(w);d=bytearray(old);n=e.name;vals={}
 if '/msg/' in n or '/encount/' in n:
  for r,cs in groups(old):
   for off,v in optimize(n,r,cs).items():
    if off in vals:assert vals[off]==v
    vals[off]=v;struct.pack_into('>4I',d,off,*v)
 elif '/pac/' in n and Path(n).name in pac:
  for j,dp,k in pac[Path(n).name]:
   kk,p,q,size,ty=struct.unpack_from('>IIIHH',old,12+j*16);assert kk==k
   r,cs=descriptor(old,p,dp)
   for off,v in optimize(n+':'+str(j),r,cs).items():struct.pack_into('>4I',d,p+off,*v)
 apply_member(out,e,old,bytes(d))
 if i%500==0:print('SCAN',i,'/3250',stats['changed_rows'],flush=True)
neww=bytes(out)
out=bytearray(c);e=next(x for x in paris(c) if x.name=='common/pac_encount.bin');old=e.decoded(c);d=bytearray(old);ptr=pursuit_ptrs(old)
for slot,dp in ref['common_rows']:
 r,cs=descriptor(old,ptr[slot],dp)
 for off,v in optimize(e.name+':'+str(slot),r,cs).items():struct.pack_into('>4I',d,ptr[slot]+off,*v)
apply_member(out,e,old,bytes(d));newc=bytes(out)
for old,new in [(w,neww),(c,newc)]:
 a,b=paris(old),paris(new);assert [x.name for x in a]==[x.name for x in b]
 for x,y in zip(a,b):
  p,q=x.decoded(old),y.decoded(new)
  if x.name in member_hashes:assert [sha(p),sha(q)]==member_hashes[x.name]
  else:assert p==q
assert stats['text_rows']==57402 and len(examples)==1
Path('rhythm-wdr.par').write_bytes(neww);Path('rhythm-common.par').write_bytes(newc)
report={'before':[sha(w),sha(c)],'after':[sha(neww),sha(newc)],'stats':dict(stats),'examples':examples,'changes':changes,'member_hashes':member_hashes,'runtime':'NOT TESTED'}
Path('rhythm-report.json').write_text(json.dumps(report,ensure_ascii=False,separators=(',',':')),encoding='utf8')
print(report['after'],stats,flush=True)
