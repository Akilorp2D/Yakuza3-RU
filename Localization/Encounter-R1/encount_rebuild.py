from quest import entry_values,cmds,footers
from pathlib import Path
import struct,re,collections
U=lambda d,p:struct.unpack_from('>I',d,p)[0]
def p32(d,p,x):struct.pack_into('>I',d,p,x)
def p16(d,p,x):struct.pack_into('>H',d,p,x)
def norm(s):return re.sub(r'<[^<>\n\r]+>','',s).replace('\r\n','\n')
def rebuild_encount(d,translations,names):
 rows=entry_values(d);c=cmds(d)
 vbegin,fbegin,footer=footers(d);assert vbegin==fbegin # all original encounter members have 0 voice table rows
 n=len(footer);ptrs=sorted({x[4] for x in rows});pool=ptrs[0]
 span={p:d[p:d.index(0,p)] for p in ptrs}
 assert all(p+len(span[p])+1==q for p,q in zip(ptrs,ptrs[1:]))
 tail=ptrs[-1]+len(span[ptrs[-1]])+1;assert d[tail:vbegin]==bytes(vbegin-tail) and vbegin-tail<=3
 q=bytearray(d[:pool]);mapping={};data={}
 # All aliases of a source C-string must agree.
 for at,sz,voice,flags,p,cp,t in rows:
  if at in translations:
   assert sz==len(t.encode()) and t
   v=translations[at].encode()
   assert data.setdefault(p,v)==v
  elif sz:
   assert data.setdefault(p,span[p])==span[p]
  else:assert not span[p]
 for p in ptrs:
  mapping[p]=len(q);q.extend(data.get(p,span[p]));q.append(0)
 q.extend(bytes((-len(q))%4));newbegin=len(q)
 p32(q,12,newbegin);p32(q,20,newbegin)
 # Text/length pointers; all commands retain positions and arguments except
 # their understood reveal/terminal character indices.
 starts=sorted({r[5] for r in rows});ends=dict(zip(starts,starts[1:]+[pool]));by={p:(op,x,y,z) for p,op,x,y,z in c}
 for at,sz,voice,flags,p,cp,t in rows:
  p32(q,at+4,mapping[p])
  if at not in translations:continue
  v=translations[at];p16(q,at,len(v.encode()))
  ol=norm(t);nl=norm(v);assert ol and nl
  positions=[(o,*by[o]) for o in range(cp,ends[cp],16) if o in by]
  assert positions[-1][1]==0x01000000 and positions[-1][2]==len(ol)
  for off,op,x,y,z in positions:
   if x>len(ol):
    assert op in (0x020a00ff,0x020a00d2);continue
   if x==0:nx=0
   elif x==len(ol):nx=len(nl)
   else:
    # Interior markers are just reveal timing, not gameplay event references.
    assert op in (0x0201000a,0x02010014)
    nx=round(x*len(nl)/len(ol))
   p32(q,off+4,nx)
 # The footer is an offset table + C-string names/motion identifiers. Preserve
 # motion identifiers and aliasing, translate only known display names.
 new_f={};q.extend(bytes(4*n));last=fbegin+n*4
 for p,t in sorted(set(footer)):
  assert p==last
  raw=t.encode('utf-8','surrogateescape');last=p+len(raw)+1
  new_f[p]=len(q);q.extend(names.get(t,t).encode('utf-8','surrogateescape'));q.append(0)
 assert last==len(d)
 for i,(p,t) in enumerate(footer):p32(q,newbegin+i*4,new_f[p])
 result=bytes(q)
 # Independent structural verification. Offsets can move but record identities,
 # voice/flags, command pointers and all footer identifiers must survive.
 ar=entry_values(result);ac=cmds(result);af=footers(result)[2]
 assert len(ar)==len(rows) and len(ac)==len(c) and len(af)==len(footer)
 for old,new in zip(rows,ar):
  assert new[0]==old[0] and new[2:4]==old[2:4] and new[5]==old[5] and new[-1]==translations.get(old[0],old[-1])
  assert new[1]==len(new[-1].encode())
 for old,new in zip(c,ac):assert old[:2]==new[:2] and old[3:]==new[3:]
 for old,new in zip(footer,af):assert new[1]==names.get(old[1],old[1])
 amap={o:(op,x,y,z) for o,op,x,y,z in ac}
 for r in ar:
  if r[0] in translations:
   o=ends[r[5]]-16;assert amap[o][:2]==(0x01000000,len(norm(r[-1])))
 return result
