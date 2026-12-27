import re,struct as s,hashlib,subprocess
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
original=Path('dinput8.before.dll').read_bytes();b=bytearray(original);assert H(b)=='aeb5e1b9cb7c5532b697fbec0194674985c638ce1f3f8d2f91ad94b2ea48ea5a'
U=lambda p:s.unpack_from('<I',b,p)[0]
W=lambda p,v:s.pack_into('<I',b,p,v)
p=U(60);n=s.unpack_from('<H',b,p+6)[0];o=p+24;st=o+s.unpack_from('<H',b,p+20)[0]
secs=[]
for j in range(n):
 at=st+40*j;vs,va,rs,rp=s.unpack_from('<4I',b,at+8);secs.append((vs,va,rs,rp))
def off(rva):
 for vs,va,rs,rp in secs:
  if va<=rva<va+rs:return rp+rva-va
 raise ValueError(hex(rva))
flags='-O2 -mabi=ms -mgeneral-regs-only -mno-red-zone -fPIC -ffreestanding -fno-builtin -fno-stack-protector -fno-shrink-wrap -fno-shrink-wrap-separate -fno-optimize-sibling-calls -fno-schedule-insns -fno-schedule-insns2 -fvisibility=hidden'.split()
subprocess.run(['gcc',*flags,'-c','safe_names.c','-o','safe_names.o'],check=True)
subprocess.run(['ld','-T','link.ld','safe_names.o','-o','safe_names.elf'],check=True)
subprocess.run(['objcopy','-O','binary','--only-section=.rx','safe_names.elf','safe_names.bin'],check=True)
assert 'There are no relocations' in subprocess.check_output(['readelf','-r','safe_names.elf'],text=True)
syms={};funcs=[]
function_names={t[3] for line in subprocess.check_output(["nm","-nS","safe_names.o"],text=True).splitlines() if len(t:=line.split())==4 and t[2].lower()=="t"}
for line in subprocess.check_output(['nm','-nS','safe_names.elf'],text=True).splitlines():
 t=line.split()
 if len(t)==3:syms[t[2]]=int(t[0],16)
 if len(t)==4:
  addr,size,typ,name=t;syms[name]=int(addr,16)
  if name in function_names:funcs.append((int(addr,16),int(size,16),name))
# Only one static edit in our DLL image, not in game EXE: route prior Name entry to safe init.
site=0x2352;pos=off(site)
assert b[pos:pos+5]==bytes.fromhex('e839130000')
b[pos:pos+5]=b'\xe8'+s.pack('<i',syms['safe_init']-site-5)
base=0x58000;data_base=0x5a000;ext=bytearray(Path('safe_names.bin').read_bytes())
def align(a,n):return (a+n-1)//n*n
def pad(n):ext.extend(b'\0'*(align(len(ext),n)-len(ext)))
# Decode exact generated prologues and canonical epilogues. No frame register,
# no XMM/nonstandard stack writes, no indirect tail jumps, no dynamic allocation.
dis=subprocess.check_output(['objdump','-d','-Mintel','--insn-width=16','safe_names.elf'],text=True)
ins=[]
for ln in dis.splitlines():
 m=re.match(r'^\s*([0-9a-f]+):\s+((?:[0-9a-f]{2} )+)\s*(\S.*)?$',ln)
 if m:
  at=int(m[1],16);raw=bytes.fromhex(m[2]);op=(m[3] or '').split('#')[0].strip();ins.append((at,len(raw),op))
regs={'rbx':3,'rbp':5,'rsi':6,'rdi':7,'r12':12,'r13':13,'r14':14,'r15':15}
new_records=[]
for start,size,name in funcs:
 xs=[(a,z,op) for a,z,op in ins if start<=a<start+size]
 assert xs and xs[0][0]==start, name
 pushes=[];alloc=0;codes=[];prologue=0
 for a,z,op in xs:
  m=re.fullmatch(r'push\s+(\w+)',op)
  if m:
   assert m[1] in regs and a-start<32 and not alloc,(name,a,op)
   pushes.append(m[1]);codes.append(bytes([a+z-start,(regs[m[1]]<<4)|0]));prologue=a+z-start;continue
  m=re.fullmatch(r'sub\s+rsp,0x([0-9a-f]+)',op)
  if m:
   assert not alloc and a-start<32
   alloc=int(m[1],16);assert 8<=alloc<=0x7fff8 and alloc%8==0
   codes.append(bytes([a+z-start,((alloc//8-1)<<4)|2]) if alloc<=128 else bytes([a+z-start,1])+s.pack('<H',alloc//8))
   prologue=a+z-start
 # Every exit forms a canonical epilogue for Windows unwind.
 expected=(['add rsp,0x%x'%alloc] if alloc else [])+['pop '+r for r in pushes[::-1]]+['ret']
 norm=[re.sub(r'\s+',' ',op).strip() for _,_,op in xs]
 for i,op in enumerate(norm):
  if op=='ret':assert norm[i-len(expected)+1:i+1]==expected,(name,expected,norm[i-len(expected)+1:i+1])
  if re.match(r'(?:mov|and|lea|add|sub|xor) rsp[, ]',op):
   assert op in ('sub rsp,0x%x'%alloc,'add rsp,0x%x'%alloc), (name,op)
  if op.startswith('pop '):assert op in expected
  assert 'xmm' not in op and 'ymm' not in op
  if op.startswith('call '):assert (8+8*len(pushes)+alloc)%16==0,(name,op)
 assert norm.count('ret')>=1
 if codes:
  pad(4);unwind=base+len(ext);data=b''.join(codes[::-1]);ext+=bytes([1,prologue,len(data)//2,0])+data;pad(4)
  new_records.append(s.pack('<III',start,start+size,unwind))
 print(name,hex(start),size,'stack',pushes,alloc,'prologue',prologue,'unwind',bool(codes))
dd=o+112;oldrva,oldlen=s.unpack_from('<II',b,dd+3*8);assert oldlen%12==0
oldtable=bytes(b[off(oldrva):off(oldrva)+oldlen]);assert not any(s.unpack_from('<I',oldtable,i)[0]>=base for i in range(0,len(oldtable),12))
pad(4);newpd=base+len(ext);ext+=oldtable+b''.join(new_records)
s.pack_into('<II',b,dd+3*8,newpd,oldlen+12*len(new_records))
assert st+(n+2)*40<=U(o+60) and U(o+56)==base
assert data_base==align(base+max(len(ext),align(len(ext),512)),4096)
assert syms['__data_start']==data_base
data_size=syms['__data_end']-data_base;assert 0<data_size<4096
def append(name,va,payload,flags,index):
 raw=align(len(b),512);rs=align(len(payload),512);b.extend(b'\0'*(raw-len(b)));b.extend(payload);b.extend(b'\0'*(rs-len(payload)))
 s.pack_into('<8s6I2HI',b,st+index*40,name,len(payload),va,rs,raw,0,0,0,0,flags)
 return rs
rs=append(b'.name7',base,ext,0x60000020,n);ds=append(b'.nameq',data_base,bytes(data_size),0xc0000040,n+1)
s.pack_into('<H',b,p+6,n+2);W(o+4,U(o+4)+rs);W(o+8,U(o+8)+ds);W(o+56,align(data_base+data_size,4096));W(o+64,0)
last_end=align(U(o+60),4096)
for i in range(n+2):
 at=st+i*40;vs,va,rs,rp=s.unpack_from('<4I',b,at+8);assert va==last_end
 last_end=align(va+max(vs,rs),4096);assert not rs or (rp%512==0 and rp+rs<=len(b))
 flags=U(at+36);assert not (flags&0x20000000 and flags&0x80000000)
assert last_end==U(o+56)
total=0
for k in range(0,len(b),2):
 total+=b[k]|(b[k+1]<<8 if k+1<len(b) else 0);total=(total&65535)+(total>>16)
total=(total&65535)+(total>>16);W(o+64,total+len(b))
# All pre-existing section bodies and original tail/symbol content exact except the
# one known five-byte redirect; no game EXE is modified or included.
original_headers=U(o+60)
assert all(x==y or pos<=i<pos+5 for i,(x,y) in enumerate(zip(original,b)) if i>=original_headers)
Path('dinput8-RC5-Names-Atomic.dll').write_bytes(b);print(H(b),len(b))
