from pac_rebuild import *
def rebuild_names(d,repl):
 count=H(d,18);pos=U(d,20);pool=pos+4*count
 assert pool<=len(d)
 offs=[U(d,pos+4*i) for i in range(count)];vals={}
 for p in set(offs):
  if p:
   assert pool<=p<len(d);vals[p]=d[p:d.index(0,p)].decode('utf8')
 aliases={}
 for i,v in repl.items():
  p=offs[i];assert p not in aliases or aliases[p]==v;aliases[p]=v
 for i,p in enumerate(offs):
  if p in aliases and i not in repl:assert aliases[p]==vals[p]
 q=bytearray(d[:pool]);mapping={};at=pool
 for p,t in sorted(vals.items()):
  assert at==p;at=p+len(t.encode())+1
  mapping[p]=len(q);q.extend(aliases.get(p,t).encode());q.append(0)
 # Original record size may contain trailing zeros; keep exact original padding
 # policy based on observed length. Footer starts on 4-byte boundary.
 assert d[at:]==bytes(len(d)-at)
 if len(d)%4==0:q.extend(bytes((-len(q))%4))
 else:q.extend(bytes(len(d)-at))
 for i,p in enumerate(offs):
  if p:p32(q,pos+4*i,mapping[p])
 out=bytes(q)
 for i,p in enumerate(offs):
  x=U(out,pos+4*i)
  if p:assert out[x:out.index(0,x)].decode()==repl.get(i,vals[p])
  else:assert x==0
 assert out[:pos]==d[:pos]
 return out
def rebuild_pac_names(b,changes):
 rows=entries(b);a=len(rows);c=H(b,2);end=U(b,8)
 spans=[]
 for i,k,p,q,n,typ in rows:
  if i not in changes:continue
  assert p and q==align(p+n)
  d=b[p:p+n];v=rebuild_names(d,changes[i]);assert len(v)<65536
  spans.append((p,q,v+bytes((-len(v))%4),i,len(v)))
 spans.sort();assert all(x[1]<=y[0] for x,y in zip(spans,spans[1:]))
 def move(v):
  shift=0
  for p,q,t,i,n in spans:
   if v<q:
    assert v<=p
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
 for i in range(c):
  v=U(b,end+i*4);assert end+c*4<=v<len(b);p32(out,newend+i*4,move(v))
 assert bytes(out[newend+c*4:])==b[end+c*4:]
 for aa,bb in zip(rows,entries(out)):
  i,k,p,q,n,typ=aa;ii,kk,pp,qq,nn,tt=bb
  assert (i,k,typ)==(ii,kk,tt) and pp==(move(p) if p else 0) and qq==(move(q) if q else 0)
  if i not in changes and p:assert n==nn and b[p:p+n]==out[pp:pp+nn]
 return bytes(out)
