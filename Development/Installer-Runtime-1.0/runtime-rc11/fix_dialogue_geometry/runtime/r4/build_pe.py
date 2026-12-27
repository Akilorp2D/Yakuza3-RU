from pathlib import Path
import struct,hashlib,json
H=lambda b:hashlib.sha256(b).hexdigest()
original=Path('../inventory-fix/combined2/payload/dinput8.dll').read_bytes()
assert H(original)=='1dd82904dfe50818630820a4443905a7c1aadbd37accd26df31dde9fda5917b3'
b=bytearray(original)
log=b'YuiRuntime R3: initializing';assert b.count(log)==1
poslog=b.index(log);b[poslog:poslog+len(log)]=b'YuiRuntime R4: initializing'
U=lambda p:struct.unpack_from('<I',b,p)[0]
W=lambda p,v:struct.pack_into('<I',b,p,v)
pe=U(60);n=struct.unpack_from('<H',b,pe+6)[0];op=struct.unpack_from('<H',b,pe+20)[0]
o=pe+24;st=o+op
secs={}
for j in range(n):
 at=st+40*j;name=b[at:at+8].split(b'\0')[0].decode();vs,va,rs,rp=struct.unpack_from('<4I',b,at+8);secs[name]=(at,vs,va,rs,rp)
assert U(o+56)==0x52000 and U(o+60)==0x600 and st+n*40+40<=U(o+60)
def offset(rva):
 for _,vs,va,rs,rp in secs.values():
  if va<=rva<va+rs:return rp+rva-va
 raise ValueError(hex(rva))
# Known, verified native hash check and non-null base precede this location.
site=0x21e7;pos=offset(site);assert b[pos:pos+7]==bytes.fromhex('4c8d25ba3f0000')
b[pos:pos+7]=b'\xe8'+struct.pack('<i',0x52000-site-5)+b'\x90\x90'
# Extend existing zero-filled writable BSS for the game base pointer.
at,vs,va,rs,rp=secs['.bss'];assert (vs,va,rs)==(0x308d0,0xa000,0)
W(at+8,vs+8)
# Preserve all original exports, imports, relocation records, TLS and code except
# one guarded initialization bridge. Add accurate x64 unwind descriptions.
ext=bytearray(Path('extension.bin').read_bytes());base=0x52000
sym={}
for line in Path('symbols.txt').read_text().splitlines():
 t=line.split()
 if len(t)==4 and t[2]=='T':sym[t[3]]=(int(t[0],16),int(t[1],16))
sym['bridge']=(0x52000,24)
# tuple: (offset of completed instruction, unwind op, info, optional extra slot)
def push(end,reg):return(end,0,reg,None)
def alloc(end,n):assert n%8==0 and 8<=n<=128;return(end,2,n//8-1,None)
def xmm(end,reg,off):return(end,8,reg,off//16)
spec={
 'bridge':([alloc(4,40)],4),
 'stat_draw':([push(1,7),push(2,6),push(3,3),alloc(7,64)],7),
 'warning_draw':([push(1,3),alloc(8,48),xmm(13,6,32)],13),
 'page_label':([push(1,3),alloc(8,48),xmm(13,6,32)],13),
 'page_number':([push(1,3),alloc(8,48),xmm(13,6,32)],13),
 'material_draw':([push(1,5),push(5,7),push(9,6),push(13,3),alloc(20,88),xmm(31,7,64),xmm(50,6,48)],50),
 'mark_draw':([push(1,3),alloc(11,48),xmm(16,6,32)],16),
 'geometry_init':([push(2,14),push(4,13),push(6,12),push(7,5),push(8,7),push(16,6),push(27,3),alloc(41,48)],41)
}
# Bytecode prefix verification pins unwind records to actual compiled prologues.
prefixes={'bridge':'4883ec28','stat_draw':'5756534883ec40','warning_draw':'534889cb4883ec300f29742420','page_label':'534889cb4883ec300f29742420','page_number':'534889cb4883ec300f29742420','material_draw':'554c89cd574c89c7564889d6534889cb4883ec588b91780d00000f297c2440f30f10b99c0d00008d8244fdffff0f29742430','mark_draw':'534989d24889cb4883ec300f29742420','geometry_init':'4156415541545557488d3df102000056488d35a90200004989fa534c8d5e324889cb4989f14883ec30'}
def align(a,n):return (a+n-1)//n*n
def pad(n):ext.extend(b'\0'*(align(len(ext),n)-len(ext)))
pdata=[]
for name,(codes,prolog) in spec.items():
 start,size=sym[name];expect=bytes.fromhex(prefixes[name]);assert ext[start-base:start-base+len(expect)]==expect,(name,ext[start-base:start-base+len(expect)].hex())
 pad(4);unwind=base+len(ext);slots=bytearray()
 for end,opx,info,extra in sorted(codes,reverse=True):
  slots.extend(bytes([end,(info<<4)|opx]))
  if extra is not None:slots.extend(struct.pack('<H',extra))
 ext.extend(bytes([1,prolog,len(slots)//2,0])+slots);pad(4)
 pdata.append((start,start+size,unwind))
# Original .pdata entries remain byte-for-byte; point directory to merged table.
dd=o+112;oldrva,oldlen=struct.unpack_from('<II',b,dd+3*8)
assert oldrva==0x8000 and oldlen%12==0
old=b[offset(oldrva):offset(oldrva)+oldlen]
pad(4);newpd=base+len(ext);ext.extend(old);ext.extend(b''.join(struct.pack('<III',*x) for x in sorted(pdata)))
struct.pack_into('<II',b,dd+3*8,newpd,oldlen+12*len(pdata))
raw=align(len(b),512);rs=align(len(ext),512);b.extend(b'\0'*(raw-len(b)));b.extend(ext);b.extend(b'\0'*(rs-len(ext)))
struct.pack_into('<8s6I2HI',b,st+n*40,b'.yui4\0\0\0',len(ext),base,rs,raw,0,0,0,0,0x60000020)
struct.pack_into('<H',b,pe+6,n+1);W(o+4,U(o+4)+rs);W(o+56,align(base+len(ext),4096));W(o+64,0)
# standard PE checksum
total=0
for k in range(0,len(b),2):total=(total+(b[k]|(b[k+1]<<8 if k+1<len(b) else 0)));total=(total&65535)+(total>>16)
total=(total&65535)+(total>>16);W(o+64,total+len(b))
Path('dinput8-R4.dll').write_bytes(b)
print('DLL target',H(b),'size',len(b),'added code',len(ext),'pdata',len(pdata))
