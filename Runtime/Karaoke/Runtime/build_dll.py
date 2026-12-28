import struct as s,hashlib,subprocess,re,json
from pathlib import Path
ROOT=Path(__file__).parent
import argparse
p=argparse.ArgumentParser();p.add_argument('--baseline-dll',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--llvm',type=Path,required=True);a=p.parse_args()
SRC=a.baseline_dll
original=SRC.read_bytes(); b=bytearray(original)
H=lambda x:hashlib.sha256(x).hexdigest()
assert H(b)=='fc6a6854eb90406ed31f232a5d96557b1c651b359514f7f95a1186f7adf0b011'
U=lambda p:s.unpack_from('<I',b,p)[0]
W=lambda p,v:s.pack_into('<I',b,p,v)
p=U(60);n=s.unpack_from('<H',b,p+6)[0];o=p+24;st=o+s.unpack_from('<H',b,p+20)[0]
secs=[s.unpack_from('<4I',b,st+40*i+8) for i in range(n)]
def off(rva):
 for vs,va,rs,rp in secs:
  if va<=rva<va+rs:return rp+rva-va
 raise ValueError(hex(rva))
llvm=a.llvm
sym={}
for line in subprocess.check_output([str(llvm/'llvm-nm.exe'),'-n',str(ROOT/'karaoke.elf')],text=True).splitlines():
 tok=line.split()
 if len(tok)==3:sym[tok[2]]=int(tok[0],16)
site=0x2352;pos=off(site)
assert b[pos:pos+5].hex()=='e8596a0500'
assert sym['karaoke_init']==0x5b000 and sym['game_base']==0x5c000 and U(o+56)==0x5b000
b[pos:pos+5]=b'\xe8'+s.pack('<i',sym['karaoke_init']-site-5)
ext=bytearray((ROOT/'karaoke.bin').read_bytes());base=0x5b000
assert ext[:15].hex()=='53565741544155415641574883ec60',ext[:15].hex()
def align(x,n):return (x+n-1)//n*n
def pad(n):ext.extend(b'\0'*(align(len(ext),n)-len(ext)))
pad(4); unwind=base+len(ext)
codes=bytes.fromhex('0fb20bf009e007d005c0037002600130')
ext+=bytes([1,15,8,0])+codes
pad(4)
dd=o+112;oldrva,oldlen=s.unpack_from('<II',b,dd+3*8)
assert oldlen%12==0
oldtable=bytes(b[off(oldrva):off(oldrva)+oldlen])
assert all(s.unpack_from('<I',oldtable,i)[0]<base for i in range(0,len(oldtable),12))
newpd=base+len(ext);ext+=oldtable+s.pack('<III',sym['karaoke_init'],sym['karaoke_init_end'],unwind)
s.pack_into('<II',b,dd+3*8,newpd,oldlen+12)
assert st+(n+2)*40<=U(o+60)
assert 0x5c000==align(base+max(len(ext),align(len(ext),512)),4096)
def append(name,va,payload,flags,index):
 raw=align(len(b),512);rs=align(len(payload),512);b.extend(b'\0'*(raw-len(b)));b.extend(payload);b.extend(b'\0'*(rs-len(payload)))
 s.pack_into('<8s6I2HI',b,st+index*40,name,len(payload),va,rs,raw,0,0,0,0,flags)
 return rs
rs=append(b'.kararx',base,ext,0x60000020,n);ds=append(b'.karad',0x5c000,b'\0'*8,0xc0000040,n+1)
s.pack_into('<H',b,p+6,n+2);W(o+4,U(o+4)+rs);W(o+8,U(o+8)+ds);W(o+56,0x5d000);W(o+64,0)
last_end=align(U(o+60),4096)
for i in range(n+2):
 at=st+i*40;vs,va,rs,rp=s.unpack_from('<4I',b,at+8)
 assert va==last_end
 last_end=align(va+max(vs,rs),4096);assert not rs or (rp%512==0 and rp+rs<=len(b))
 flags=U(at+36);assert not (flags&0x20000000 and flags&0x80000000)
assert last_end==U(o+56)
total=0
for k in range(0,len(b),2):
 total+=b[k]|(b[k+1]<<8 if k+1<len(b) else 0);total=(total&65535)+(total>>16)
total=(total&65535)+(total>>16);W(o+64,total+len(b))
assert all(a==c or pos<=i<pos+5 for i,(a,c) in enumerate(zip(original,b)) if i>=U(o+60))
dst=a.out/'dinput8.dll';dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
assert H(dst.read_bytes())==H(b)
print('STATIC PASS',H(b),len(b),'sections',n+2,'unwind',hex(unwind),'pdata',hex(newpd))
(ROOT/'dll-audit.json').write_text(json.dumps({'status':'STATIC PASS / runtime not tested','baseline':H(original),'candidate':H(b),'size':len(b),'symbols':{k:hex(v) for k,v in sym.items()},'native_guard_sites':['fc111c','58c7c5','58c7f1','81bd70','861a4d','883a70','58aecb','58d861'],'migration':'native 0 RU, 1 EN, 2 JA; prior 1 keeps native English setting'},indent=2),encoding='utf8')


