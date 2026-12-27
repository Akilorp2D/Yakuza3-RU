import struct as s,hashlib
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest();b=bytearray(Path('dinput8.before.dll').read_bytes());assert H(b)=='483459b03e0cc8f808a3696d974f07ed0dd16c8f848034f98ab05782760b6c65'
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
base=0x53000;site=0x2e55;pos=off(site)
assert b[pos:pos+7]==bytes.fromhex('48891d24790300')
b[pos:pos+7]=b'\xe8'+s.pack('<i',base-site-5)+b'\x90\x90'
old=b'YuiRuntime R4: initializing';new=b'YuiRuntime R5: initializing';assert b.count(old)==1;b[b.index(old):b.index(old)+len(old)]=new
ext=bytearray(Path('inputfix.bin').read_bytes());assert ext[:14]==bytes.fromhex('48891d7977feff4881ec88010000')
def align(a,n):return (a+n-1)//n*n
def pad(n):ext.extend(b'\0'*(align(len(ext),n)-len(ext)))
pad(4);unwind=base+len(ext)
# UWOP_ALLOC_LARGE (0x188/8=49), prologue finishes at 14.
ext.extend(bytes([1,14,2,0,14,1])+s.pack('<H',49));pad(4)
dd=o+112;oldrva,oldlen=s.unpack_from('<II',b,dd+3*8);assert oldrva==0x528ac and oldlen%12==0
oldtable=b[off(oldrva):off(oldrva)+oldlen];newpd=base+len(ext);ext+=oldtable+s.pack('<III',base,0x5315b,unwind)
s.pack_into('<II',b,dd+3*8,newpd,oldlen+12)
raw=align(len(b),512);rs=align(len(ext),512);assert st+(n+1)*40<=U(o+60) and U(o+56)==base;b.extend(b'\0'*(raw-len(b)));b.extend(ext);b.extend(b'\0'*(rs-len(ext)))
s.pack_into('<8s6I2HI',b,st+n*40,b'.yui5\0\0\0',len(ext),base,rs,raw,0,0,0,0,0x60000020);s.pack_into('<H',b,p+6,n+1);W(o+4,U(o+4)+rs);W(o+56,align(base+len(ext),4096));W(o+64,0)
total=0
for k in range(0,len(b),2):total=(total+(b[k]|(b[k+1]<<8 if k+1<len(b) else 0)));total=(total&65535)+(total>>16)
total=(total&65535)+(total>>16);W(o+64,total+len(b))
Path('dinput8-R5.dll').write_bytes(b);print(H(b),len(b))
