"""Reproduce the two confirmed RC1 skill UI corrections using exact inputs."""
from pathlib import Path
import json,struct,hashlib,sys
D=Path(__file__).parent
sys.path.insert(0,str(D.parent/'final-qa/full-static/engine'))
from par_reader import paris
from menu import rows
H=lambda b:hashlib.sha256(b).hexdigest()
M=json.loads((D.parent/'final-qa/glyphmap.json').read_text())
enc=lambda s:s.translate(str.maketrans(M)).encode('utf-8')
dec=lambda b:b.decode('utf-8').translate(str.maketrans({v:k for k,v in M.items()}))
RENAME={'Дополнительный удар пыла 1':'Доп. удар пыла 1','Дополнительный удар пыла 2':'Доп. удар пыла 2','Финальный меч: танец кошки':'Фин. меч: танец кошки','Супердобивание: адский град':'Супердоб.: адский град'}
def sections(b):
 n=struct.unpack_from('>I',b,4)[0];p=16+64*n
 result=[]
 for i in range(n):
  off=16+64*i;name=b[off:off+48].split(b'\0')[0]
  typ,count,size,z=struct.unpack_from('>4I',b,off+48)
  assert z==0
  result.append((name,typ,count,b[p:p+size]))
  p+=size
 assert p==len(b)
 return result
def patch_boot(b):
 entries=paris(b);e=next(x for x in entries if x.name=='boot_en/ability.bin')
 assert not e.flags and e.length==47295
 raw=e.decoded(b);parts=sections(raw);assert len(parts)==9 and parts[1][:3]==(b'SKILL',0,151)
 strings=parts[1][3].split(b'\0');assert len(strings)==152 and strings[-1]==b''
 changes=[]
 for i,v in enumerate(strings):
  name=dec(v)
  if name in RENAME:
   new=RENAME[name];strings[i]=enc(new);changes.append((i,name,new))
 assert [i for i,*_ in changes]==[76,80,111,114,147],changes
 newsec=b'\0'.join(strings)
 header=bytearray(raw[:16+64*9]);struct.pack_into('>I',header,16+64+56,len(newsec))
 newraw=bytes(header)+b''.join(newsec if i==1 else x[3] for i,x in enumerate(parts))
 newparts=sections(newraw)
 assert all(x==y for i,(x,y) in enumerate(zip(parts,newparts)) if i!=1)
 assert len(newraw)<len(raw)
 out=bytearray(b);out[e.offset:e.offset+len(raw)]=newraw+bytes(len(raw)-len(newraw));struct.pack_into('>4I',out,e.record,e.flags,len(newraw),len(newraw),e.offset)
 after=paris(out);assert len(after)==len(entries)
 for a,v in zip(entries,after):
  assert a.name==v.name
  if a.name!=e.name:assert a.raw(b)==v.raw(out)
  else:assert v.decoded(out)==newraw
 return bytes(out),changes
def patch_msg(b):
 old=enc('При повышении уровня: ${timing}')
 new=enc('${timing}: рост уровня')
 before=list(rows(b));hit=[r for r in before if r[-1]==old]
 assert len(hit)==1 and hit[0][:2]==('pause',53)
 ptr=hit[0][3];assert b[ptr:ptr+len(old)+1]==old+b'\0'
 assert len(new)<len(old)
 assert not any(ptr<r[3]<=ptr+len(old) for r in before)
 out=bytearray(b);out[ptr:ptr+len(old)]=new+bytes(len(old)-len(new))
 after=list(rows(out));assert len(after)==len(before)==2637
 assert [a[:4] for a in after]==[a[:4] for a in before]
 assert [a[:2] for a,v in zip(after,before) if a[-1]!=v[-1]]==[('pause',53)]
 assert next(a[-1] for a in after if a[:2]==('pause',53))==new
 return bytes(out),[('pause',53,dec(old),dec(new))]
if __name__=='__main__':
 report=[]
 for file,func,rel in [('boot_en.par',patch_boot,'data/bootpar/boot_en.par'),('msg.bin',patch_msg,'data/db.ogre3/en/msg.bin')]:
  b=(D/file).read_bytes();out,ch=func(b)
  (D/(file+'.after')).write_bytes(out)
  report.append(dict(path=rel,before=H(b),after=H(out),size=len(out),changes=ch))
 (D/'fix-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
 print(json.dumps(report,ensure_ascii=False,indent=2))
