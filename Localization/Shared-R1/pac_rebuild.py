import struct,re,collections,json,hashlib
from pathlib import Path
from scan_desc import desc
U=lambda d,p:struct.unpack_from('>I',d,p)[0]
H=lambda d,p:struct.unpack_from('>H',d,p)[0]
def p32(d,p,x):struct.pack_into('>I',d,p,x)
def p16(d,p,x):struct.pack_into('>H',d,p,x)
def align(x):return (x+3)&~3
def norm(s):return re.sub(r'<[^<>\n\r]+>','',s).replace('\r\n','\n')
def entries(b):
 a,c,off,end=struct.unpack_from('>HHII',b);assert off==12 and 12+a*16<=end<=len(b)
 return [(i,*struct.unpack_from('>IIIHH',b,12+i*16)) for i in range(a)]
def all_desc(d,drows):
 # Locate additional descriptors, including empty text and non-display identifiers.
 bound=U(d,12);pool=min(r[1] for r in drows);out={}
 for p in range(0x28,pool-11,4):
  n,c,flags,o,cp=struct.unpack_from('>HBBII',d,p)
  if not (0<=n<4096 and 0<c<32 and flags==0 and p+12<=cp and cp+16*c<=o and o<bound and o+n<bound):continue
  if d[o+n]!=0 or b'\x00' in d[o:o+n]:continue
  cmds=[struct.unpack_from('>4I',d,cp+i*16) for i in range(c)]
  if not all(x[0]>>24 in (1,2,3) for x in cmds):continue
  try:t=d[o:o+n].decode('utf8')
  except UnicodeDecodeError:continue
  if any(ord(x)<32 and x not in '\r\n\t' for x in t):continue
  out[p]=(o,cp,t,cmds)
 for p,o,cp,t,cmds in drows:
  assert out.get(p)==(o,cp,t,cmds)
 return out
def rebuild_record(d,edits,diag=False):
 ds=desc(d);all_d=all_desc(d,ds)
 selected={p:(o,cp,t,c) for p,o,cp,t,c in ds if p in edits}
 assert set(selected)==set(edits)
 old_bound=U(d,12);old_names=U(d,20);nc=H(d,18);coords=H(d,16)
 assert old_names==old_bound+16*coords and old_names+4*nc<=len(d)
 # Data region begins at first selected or non-selected string pointer.
 pool=min(r[0] for r in all_d.values())
 # Use the true used end; the rest of the text pool is alignment padding.
 last=max(o+len(t.encode())+1 for o,cp,t,c in all_d.values())
 if last>old_bound or d[last:old_bound]!=bytes(old_bound-last) or old_bound-last>7:raise ValueError(('pool tail',last,old_bound))
 padding_extra=old_bound-align(last)
 # Verify pointer locations at every changed/shifted c-string boundary.
 edit_spans=[]
 for p,(o,cp,t,c) in selected.items():
  v=edits[p];a=t.encode();b=v.encode()
  assert d[o:o+len(a)+1]==a+b'\0'
  assert b'\0' not in b
  edit_spans.append((o,o+len(a)+1,b+b'\0'))
 edit_spans.sort()
 if any(a[1]>b[0] for a,b in zip(edit_spans,edit_spans[1:])):raise ValueError('alias/overlap')
 def move(v):
  amount=0
  for a,b,t in edit_spans:
   if v<b:
    if v>a:raise ValueError(('pointer inside changed string',v,a,b))
    break
   amount+=len(t)-(b-a)
  return v+amount
 # Cross-language-proven pointer slots: text descriptor offsets and footer pointers.
 ptrs={p+4 for p in all_d}
 # Any other word that points into the pool requires analysis, unless it is a
 # literal command arg or descriptor metadata that has already been decoded.
 protected=set()
 for p,(o,cp,t,c) in all_d.items():
  protected.update((p,p+8));protected.update(range(cp,cp+len(c)*16,4))
 unexpl=[]
 for p in range(0x20,pool-3,4):
  if p in ptrs or p in protected:continue
  v=U(d,p)
  if pool<=v<old_bound:
   # Some are motion/coordinate descriptor offsets into preceding binary; only
   # fail when actual relocation would change it.
   try:nv=move(v)
   except ValueError:unexpl.append((p,v));continue
   if nv!=v:unexpl.append((p,v))
 if unexpl:raise ValueError(('unknown pointer',unexpl[:10]))
 q=bytearray(d[:pool]);pos=pool
 for a,b,t in edit_spans:q.extend(d[pos:a]);q.extend(t);pos=b
 q.extend(d[pos:last]);q.extend(bytes((-len(q))%4+padding_extra));new_bound=len(q);delta=new_bound-old_bound
 q.extend(d[old_bound:])
 p32(q,12,new_bound);p32(q,20,old_names+delta)
 for i in range(nc):
  p=old_names+4*i;v=U(d,p)
  if v:
   assert old_names+4*nc<=v<len(d)
   p32(q,p+delta,v+delta)
 for p,(o,cp,t,cmds) in all_d.items():
  p32(q,p+4,move(o))
  if p not in edits:continue
  v=edits[p];p16(q,p,len(v.encode()))
  ol=norm(t);nl=norm(v);assert ol and nl
  assert cmds[-1][1]==len(ol)
  for i,(op,x,y,z) in enumerate(cmds):
   if op>>24==3 and op not in (0x03050000,0x03360000):continue
   if op==0x020a00ff:continue
   if op==0x010e0000:
    assert (x & 65535)==len(ol)
    p32(q,cp+16*i+4,(x & 0xffff0000)|len(nl));continue
   assert 0<=x<=len(ol)
   # Preserve all opcodes/args and exact source terminal/reveal boundaries.
   yx=0 if x==0 else len(nl) if x==len(ol) else round(x*len(nl)/len(ol))
   p32(q,cp+16*i+4,yx)
 out=bytes(q)
 # Independent structural review of new text and event commands.
 for p,(o,cp,t,cmds) in all_d.items():
  no=U(out,p+4);n=H(out,p);s=out[no:no+n].decode('utf8')
  assert out[no+n]==0 and s==edits.get(p,t)
  for i,c in enumerate(cmds):
   x=struct.unpack_from('>4I',out,cp+16*i)
   assert x[0]==c[0] and x[2:]==c[2:]
   if p not in edits or c[0]==0x020a00ff or (c[0]>>24==3 and c[0] not in (0x03050000,0x03360000)):assert x==c
   if p in edits and c[0]==0x010e0000:assert x[1]>>16==c[1]>>16 and x[1]&65535==len(norm(edits[p]))
  if p in edits:assert U(out,cp+16*(len(cmds)-1)+4)==len(norm(edits[p]))
 assert out[new_bound:old_names+delta]==d[old_bound:old_names]
 return out
def rebuild_pac(b,changes):
 rows=entries(b);a=len(rows);c=H(b,2);end=U(b,8)
 spans=[]
 for i,k,p,q,n,typ in rows:
  if i not in changes:continue
  assert p and p+n<=q and q==align(p+n)
  d=b[p:p+n];v=rebuild_record(d,changes[i])
  assert len(v)<65536
  spans.append((p,q,v+bytes((-len(v))%4),i,len(v)))
 spans.sort();assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
 def move(v):
  shift=0
  for p,q,t,i,n in spans:
   if v<q:
    assert v<=p,(v,p,q)
    break
   shift+=len(t)-(q-p)
  return v+shift
 out=bytearray();at=0
 for p,q,v,i,n in spans:out.extend(b[at:p]);out.extend(v);at=q
 out.extend(b[at:]);newend=move(end);p32(out,8,newend)
 lens={i:n for p,q,v,i,n in spans}
 for i,k,p,q,n,typ in rows:
  h=12+i*16
  if p:p32(out,h+4,move(p))
  if q:p32(out,h+8,move(q))
  if i in lens:p16(out,h+12,lens[i])
 # Trailing string index is a table of absolute offsets (confirmed in JP/EN).
 assert end+c*4<=len(b)
 for i in range(c):
  v=U(b,end+i*4)
  assert end+c*4<=v<len(b)
  p32(out,newend+i*4,move(v))
 assert bytes(out[newend+c*4:])==b[end+c*4:]
 # Verify table identity and every untouched main record byte-for-byte.
 for aa,bb in zip(rows,entries(out)):
  i,k,p,q,n,typ=aa;ii,kk,pp,qq,nn,tt=bb
  assert (i,k,typ)==(ii,kk,tt) and pp==(move(p) if p else 0) and qq==(move(q) if q else 0)
  if i not in changes and p:
   assert n==nn and b[p:p+n]==out[pp:pp+nn]
 return bytes(out)
