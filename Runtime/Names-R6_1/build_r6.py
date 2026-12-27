import struct as s,hashlib,subprocess
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
b=bytearray(Path('dinput8.before.dll').read_bytes())
assert H(b)=='aeb5e1b9cb7c5532b697fbec0194674985c638ce1f3f8d2f91ad94b2ea48ea5a'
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
subprocess.run(['as','--64','inputfix.s','-o','inputfix.o'],check=True)
subprocess.run(['ld','-T','inputfix.ld','inputfix.o','-o','inputfix.elf'],check=True)
subprocess.run(['objcopy','-O','binary','--only-section=.text','inputfix.elf','inputfix.bin'],check=True)
syms={line.split()[-1]:int(line.split()[0],16) for line in subprocess.check_output(['nm','-n','inputfix.elf'],text=True).splitlines() if len(line.split())==3}
def call(site,name):return b'\xe8'+s.pack('<i',syms[name]-site-5)
def patch(site,old,new):
 old=bytes.fromhex(old);assert len(new)<=len(old)
 p=off(site);assert b[p:p+len(old)]==old,hex(site)
 b[p:p+len(old)]=new+b'\x90'*(len(old)-len(new))
patch(0x2e55,'48891d24790300',call(0x2e55,'patch_peek'))
patch(0x3391,'488d8add3e50004839ce7413488d8af33f50004839ce7407',call(0x3391,'match_scope')+bytes.fromhex('7418'))
# WM_CHAR branch, preserve scoped HWND and pointer identity guards.
patch(0x2c31,'488b41104883f87f76dc8d90f0fbffff83fa3f76153d51040000741b3d010400007414',call(0x2c31,'queue_char')+bytes.fromhex('eb1c'))
patch(0x346d,'450fb7ac2438010000',call(0x346d,'pull_char')+bytes.fromhex('4189c5'))
base=0x58000;data_base=0x59000
ext=bytearray(Path('inputfix.bin').read_bytes())
def align(a,n):return (a+n-1)//n*n
def pad(n):ext.extend(b'\0'*(align(len(ext),n)-len(ext)))
pad(4);unwind=base+len(ext)
# UWOP_ALLOC_LARGE (0x188/8=49), original prologue ends at 14.
assert ext[:14]==bytes.fromhex('48891d7977feff4881ec88010000') or ext[:3]==bytes.fromhex('48891d')
ext.extend(bytes([1,14,2,0,14,1])+s.pack('<H',49));pad(4)
dd=o+112;oldrva,oldlen=s.unpack_from('<II',b,dd+3*8);assert oldlen%12==0
oldtable=bytes(b[off(oldrva):off(oldrva)+oldlen]);assert not any(s.unpack_from('<I',oldtable,i)[0]>=base for i in range(0,len(oldtable),12))
newpd=base+len(ext);ext+=oldtable+s.pack('<III',base,syms['patch_peek_end'],unwind)
s.pack_into('<II',b,dd+3*8,newpd,oldlen+12)
assert st+(n+2)*40<=U(o+60) and U(o+56)==base
# Windows SEC_IMAGE loading requires adjacent section-aligned virtual ranges.
assert data_base==align(base+max(len(ext),align(len(ext),512)),4096)
assert syms["qhead"]==data_base and syms["qtail"]==data_base+4 and syms["qbuf"]==data_base+8
def append(name,va,payload,flags,index):
 raw=align(len(b),512);rs=align(len(payload),512);b.extend(b'\0'*(raw-len(b)));b.extend(payload);b.extend(b'\0'*(rs-len(payload)))
 s.pack_into('<8s6I2HI',b,st+index*40,name,len(payload),va,rs,raw,0,0,0,0,flags)
 return rs
rs=append(b'.name6',base,ext,0x60000020,n)
ds=append(b'.nameq',data_base,bytes(136),0xc0000040,n+1)
s.pack_into('<H',b,p+6,n+2);W(o+4,U(o+4)+rs);W(o+8,U(o+8)+ds);W(o+56,align(data_base+136,4096));W(o+64,0)
total=0
for k in range(0,len(b),2):
 total+=b[k]|(b[k+1]<<8 if k+1<len(b) else 0);total=(total&65535)+(total>>16)
total=(total&65535)+(total>>16);W(o+64,total+len(b))
# Validate mapped section adjacency, image extent and RX/RW split.
last_end=align(U(o+60),4096)
for i in range(n+2):
 at=st+i*40;vs,va,rs,rp=s.unpack_from('<4I',b,at+8)
 assert va==last_end, (i,hex(va),hex(last_end))
 last_end=align(va+max(vs,rs),4096)
 assert not rs or (rp%512==0 and rp+rs<=len(b))
 flags=U(at+36)
 assert not (flags&0x20000000 and flags&0x80000000)
assert last_end==U(o+56)
Path('dinput8-RC5-Names-R6.dll').write_bytes(b);print(H(b),len(b))
