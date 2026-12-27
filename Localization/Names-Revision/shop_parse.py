from pathlib import Path
from par_reader import paris
import struct,json,re,collections
U=lambda d,p:struct.unpack_from('>I',d,p)[0]
def parse(d):
 n=U(d,4);start=U(d,8);assert start==0x30
 pool=start+n*20;assert pool<=len(d)
 offs=list(range(12,48,4))+[start+i*20+16 for i in range(n)]
 out=[]
 for p in offs:
  v=U(d,p)
  if not v:out.append((p,v,''));continue
  assert pool<=v<len(d)
  t=d[v:d.index(0,v)].decode('utf8');out.append((p,v,t))
 return pool,out
def main():
 b=Path('wdr-pac-final.par').read_bytes();j=Path('languages/wdr(1).par').read_bytes()
 e={x.name.split('/',1)[1]:x for x in paris(b) if '/shop/' in x.name}
 je={x.name.split('/',1)[1]:x for x in paris(j) if '/shop/' in x.name}
 out=[];uniq={};errors=[]
 for n in sorted(e):
  a=e[n].decoded(b);q=je[n].decoded(j)
  try:
   p,x=parse(a);pp,y=parse(q)
   assert p==pp and len(x)==len(y)
   for (off,ptr,s),(oo,v,t) in zip(x,y):
    assert off==oo
    if not s.strip():continue
    k=(re.sub(r'\s+',' ',s).strip(),re.sub(r'\s+',' ',t).strip())
    if k not in uniq:uniq[k]=len(uniq)
    out.append([n,off,ptr,s,t,uniq[k]])
  except Exception as ex:errors.append((n,repr(ex)))
 print('rows',len(out),'unique',len(uniq),'errors',errors)
 Path('shop_rows.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
 Path('shop_unique.json').write_text(json.dumps([list(x) for x in uniq],ensure_ascii=False,indent=2))
if __name__=='__main__':main()
