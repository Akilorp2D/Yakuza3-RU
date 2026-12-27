from shop_parse import parse
import struct
def rebuild_shop(d,translations):
 pool,rows=parse(d)
 q=bytearray(d[:pool]);vals={}
 for off,p,t in rows:
  if p==0:assert off not in translations;continue
  new=translations.get(off,t)
  if p in vals:assert vals[p][1]==new
  else:vals[p]=(t,new)
 mapping={};pos=pool
 for p,(t,new) in sorted(vals.items()):
  assert pos==p;pos=p+len(t.encode())+1
  mapping[p]=len(q);q.extend(new.encode());q.append(0)
 assert pos==len(d)
 for off,p,t in rows:
  if p:struct.pack_into('>I',q,off,mapping[p])
 out=bytes(q);newpool,newrows=parse(out)
 assert newpool==pool and len(newrows)==len(rows)
 pp={off for off,p,t in rows};assert all(out[i:i+4]==d[i:i+4] for i in range(0,pool,4) if i not in pp)
 for a,b in zip(rows,newrows):
  assert a[0]==b[0] and b[2]==translations.get(a[0],a[2])
 return out
