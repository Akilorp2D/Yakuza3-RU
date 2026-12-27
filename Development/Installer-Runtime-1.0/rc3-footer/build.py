from pathlib import Path
import struct as s,hashlib,subprocess,re,json
from repair_pe_layout import inspect,validate,mapped,align
H=lambda b:hashlib.sha256(b).hexdigest()
ROOT=Path(__file__).parent
b=bytearray((ROOT/'../dinput8.dll').read_bytes())
assert H(b)=='63cc4cffdfc71eb9f7d2e0499103a6d3be849727a98774e6ee02132f19c92fa1'
assert validate(b)
e=(ROOT/'../Yakuza3.exe').read_bytes()
assert H(e)=='8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'
off=lambda r:r-0xc00 if r<0xc2a000 else r-0x1000
assert e[off(0x2cdb99):off(0x2cdb99)+5]==bytes.fromhex('e852441a00')
assert e[off(0xc4dc5c):off(0xc4dc5c)+3]==b'%s\0'
assert e[off(0x471380):off(0x471380)+4]==bytes.fromhex('4883ec38')
assert e[off(0x471ff0):off(0x471ff0)+3]==bytes.fromhex('4c8bdc')
def cmd(*a):return subprocess.check_output(a,cwd=ROOT,text=True)
for path in ('footer.o','bridge.o'):
 assert set(re.findall(r'R_X86_64_[A-Z0-9_]+',cmd('readelf','-r',path)))<={'R_X86_64_PC32','R_X86_64_PLT32'}
assert 'There are no relocations' in cmd('readelf','-r','footer.elf')
cmd('objcopy','-O','binary','--only-section=.text','footer.elf','footer.bin')
ext=bytearray((ROOT/'footer.bin').read_bytes())
base=0x57000
syms={}
for ln in cmd('nm','-n','-S','footer.elf').splitlines():
 t=ln.split()
 if len(t)==3:syms[t[2]]=(int(t[0],16),0)
 if len(t)==4:syms[t[3]]=(int(t[0],16),int(t[1],16))
assert syms['new_init'][0]==base
assert syms['footer_relay'][0]==0x5701d
syms['new_init']=(base,syms['new_init_end'][0]-base)
unwind=[
 ('new_init',4,[(4,2,4,None)],'4883ec28'),
 ('footer_draw',41,[(1,0,7,None),(5,0,6,None),(9,0,3,None),(16,2,9,None),(28,8,6,3),(41,8,7,4)],'574c89c7564889d6534889cb4883ec50488b058938feff0f29742430f30f10b19c0d00000f297c2440'),
 ('footer_init',4,[(4,2,6,None)],'4883ec38')
]
pd=[]
for n,pro,codes,prefix in unwind:
 r,z=syms[n];assert z and ext[r-base:r-base+pro].hex()==prefix,(n,ext[r-base:r-base+pro].hex())
 ext.extend(bytes(align(len(ext),4)-len(ext)));u=base+len(ext)
 data=bytearray()
 for en,op,info,ex in sorted(codes,reverse=True):
  data.extend((en,(info<<4)|op))
  if ex is not None:data.extend(s.pack('<H',ex))
 ext.extend(bytes((1,pro,len(data)//2,0))+data)
 ext.extend(bytes(align(len(ext),4)-len(ext)))
 pd.append((r,r+z,u))
p,o,st,a,f,sz,hdr,sec=inspect(b)
last=sec[-1];assert last['name']==b'.yui4\0\0\0' and last['rp']+last['rs']==len(b) and sz==base
m0=mapped(b)
oldr,oldn=s.unpack_from('<II',b,o+112+3*8)
def fo(r):return last['rp']+r-last['va']
oldpd=b[fo(oldr):fo(oldr)+oldn];assert oldn%12==0
old_entries=list(s.iter_unpack('<III',oldpd));assert old_entries[-1][1]<=base
newpdata=base+len(ext);ext.extend(oldpd+b''.join(s.pack('<III',*x) for x in pd))
site=0x5402f;loc=fo(site)
assert b[loc:loc+5]==bytes.fromhex('e80c1f0000')
b[loc:loc+5]=b'\xe8'+s.pack('<i',base-site-5)
gap=base-last['va']-last['rs'];assert gap>=0
raw=align(len(ext),f)
b.extend(bytes(gap)+ext+bytes(raw-len(ext)))
s.pack_into('<I',b,last['pos']+8,base-last['va']+len(ext))
s.pack_into('<I',b,last['pos']+16,last['rs']+gap+raw)
s.pack_into('<I',b,o+4,s.unpack_from('<I',b,o+4)[0]+gap+raw)
s.pack_into('<I',b,o+56,align(base+len(ext),a))
s.pack_into('<II',b,o+112+3*8,newpdata,oldn+len(pd)*12)
s.pack_into('<I',b,o+64,0)
cs=0
for k in range(0,len(b),2):
 cs+=b[k]+(b[k+1]<<8);cs=(cs&65535)+(cs>>16)
cs=(cs&65535)+(cs>>16)
s.pack_into('<I',b,o+64,cs+len(b))
assert validate(b);m1=mapped(b)
# Existing mapped image unchanged outside headers and exactly one old call.
assert m0[:site]==m1[:site] and m0[site+5:len(m0)]==m1[site+5:len(m0)]
(ROOT/'dinput8.after.dll').write_bytes(b)
print('PE PASS',H(b),'size',len(b),'old/new unwind',oldn//12,oldn//12+len(pd))
(ROOT/'build-audit.json').write_text(json.dumps({'before':H((ROOT/'../dinput8.dll').read_bytes()),'after':H(b),'source_exe':H(e),'call':hex(site),'game_hook':'0x2cdb99','unwind':pd,'size':len(b)},indent=2))
