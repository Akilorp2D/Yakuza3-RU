from pathlib import Path
import struct,re,json,collections
from par_reader import paris
U=lambda d,p:struct.unpack_from('>I',d,p)[0]
H=lambda d,p:struct.unpack_from('>H',d,p)[0]
def records(d):
 for i in range(H(d,0)):
  k,p,q,size,t=struct.unpack_from('>IIIHH',d,12+i*16)
  if p and p+size<=len(d) and q==((p+size+3)//4)*4 and size>100:yield i,k,p,d[p:p+size]
def simple(d):
 # Match the structure of the screenshot, not arbitrary printable bytes.
 if len(d)<0x64 or d[0x4b] != 0x20:return
 n=H(d,0x4c);count=d[0x4e];start=U(d,0x50);end=U(d,0x5c);align=U(d,0x0c)
 if not (0<count<8 and 0x64+16*count==U(d,0x60) and 0x64+16*count<=start and start+n+1==end and (end+3)//4*4==align<=len(d)):return
 if d[start+n:align]!=bytes(align-start-n):return
 try: s=d[start:start+n].decode('utf8')
 except UnicodeDecodeError:return
 if not s or '\x00' in s or any(ord(x)<32 and x not in '\r\n' for x in s):return
 cmd=[struct.unpack_from('>4I',d,0x64+i*16) for i in range(count)]
 return start,align,s,cmd
def main():
 b=Path('../punctuation/wdr-punctuation.par').read_bytes();j=Path('languages/wdr(1).par').read_bytes()
 e={Path(x.name).name:x for x in paris(b) if '/pac/' in x.name};je={Path(x.name).name:x for x in paris(j) if '/pac/' in x.name}
 out=[]
 for nm in sorted(set(e)&set(je)):
  x=e[nm].decoded(b);y=je[nm].decoded(j);jr={(i,k):q for i,k,p,q in records(y)}
  for i,k,p,d in records(x):
   if (i,k) not in jr:continue
   v=simple(d);w=simple(jr[i,k])
   if not v or not w:continue
   st,al,s,cmd=v;_,_,t,jcmd=w
   if s==t or not re.search('[a-zA-Z]',s) or not re.search('[\u3040-\u9fff]',t):continue
   # Only sequences whose commands either are invariant or use confirmed terminal character count.
   if not cmd or not jcmd:continue
   if cmd[-1][0]!=0x01000000 or cmd[-1][1]!=len(s) or jcmd[-1][0]!=0x01000000 or jcmd[-1][1]!=len(t):continue
   if not all(c[0] in (0x0201000a,0x02010014,0x01000000) and 0<=c[1]<=len(s) for c in cmd):continue
   out.append([nm,i,k,p,st,al,s,t,al-st-1])
 print('rows',len(out),'unique',len({x[6] for x in out}))
 Path('simple_rows.json').write_text(json.dumps(out,ensure_ascii=False,indent=2))
 for n,row in enumerate(out): print(n,row[8],repr(row[6]),row[7])
if __name__=='__main__':main()
