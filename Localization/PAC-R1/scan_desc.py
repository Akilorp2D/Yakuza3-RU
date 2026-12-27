from extract_simple import records,U,H
from pathlib import Path
from par_reader import paris
import struct,re,json,collections
def desc(d):
 # Descriptors are validated by string and command bounds.
 bound=U(d,12)
 if not 0x30<bound<=len(d):return []
 out=[]
 for p in range(0x28,min(bound,0x1000),4):
  if p+12>bound:break
  n,c,flags,o,cp=struct.unpack_from('>HBBII',d,p)
  if not (0<n<4096 and 0<c<32 and flags==0 and p+12<=cp and cp+16*c<=o and o+n<bound): continue
  if d[o+n]!=0 or b'\x00' in d[o:o+n]:continue
  try:t=d[o:o+n].decode('utf8')
  except UnicodeDecodeError:continue
  if not t or any(ord(x)<32 and x not in '\r\n\t' for x in t):continue
  if not re.search('[a-zA-Z\u3040-\u9fff]',t):continue
  cmds=[struct.unpack_from('>4I',d,cp+i*16) for i in range(c)]
  if not all(x[0]>>24 in (1,2,3) for x in cmds):continue
  out.append([p,o,cp,t,cmds])
 if len({x[1] for x in out})!=len(out):return []
 return sorted(out,key=lambda r:r[1])
def main():
 b=Path('../punctuation/wdr-punctuation.par').read_bytes();j=Path('languages/wdr(1).par').read_bytes()
 e={Path(x.name).name:x for x in paris(b) if '/pac/' in x.name};je={Path(x.name).name:x for x in paris(j) if '/pac/' in x.name};out=[];unmatched=[];ct=collections.Counter()
 for nm in sorted(set(e)&set(je)):
  x=e[nm].decoded(b);y=je[nm].decoded(j);jr={(i,k):q for i,k,p,q in records(y)}
  for i,k,p,d in records(x):
   if (i,k) not in jr:continue
   v=desc(d);w=desc(jr[i,k])
   if not v:continue
   ct['descs']+=len(v)
   if len(v)!=len(w):
    unmatched.append((nm,i,k,[r[3] for r in v],[r[3] for r in w]));continue
   for a,z in zip(v,w):
    if a[3]==z[3] or not re.search('[a-zA-Z]',a[3]) or not re.search('[\u3040-\u9fff]',z[3]):continue
    out.append([nm,i,k,p,*a,z[3]])
 ct['paired']=len(out)
 print(ct,'unique',len({x[7] for x in out}),'unmatched_records',len(unmatched))
 Path('desc_rows.json').write_text(json.dumps(out,ensure_ascii=False,indent=2));Path('desc_unmatched.json').write_text(json.dumps(unmatched,ensure_ascii=False,indent=2))
 for n,row in enumerate(out[:30]):print(n,row[0],repr(row[7]),row[-1],len(row[7].encode()))
if __name__=='__main__':main()
