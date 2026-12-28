import ctypes as c,struct as s,os,json
from pathlib import Path
ROOT=Path(__file__).parent
import argparse
from disable_logging import layout,H
p=argparse.ArgumentParser();p.add_argument('--candidate',type=Path,required=True);p.add_argument('--approved-karaoke',type=Path,required=True);opts=p.parse_args();raw=opts.candidate.read_bytes();assert H(raw)=='044565d915427655455a1d910131e960d284207d5e09777b9e85a4e1d12a7950';opt,off,secs=layout(raw);os.chdir(opts.approved_karaoke/'Prototype')
k=c.WinDLL('kernel32',use_last_error=True)
k.VirtualAlloc.restype=c.c_void_p;k.VirtualAlloc.argtypes=[c.c_void_p,c.c_size_t,c.c_uint32,c.c_uint32]
k.VirtualProtect.restype=c.c_int;k.VirtualProtect.argtypes=[c.c_void_p,c.c_size_t,c.c_uint32,c.POINTER(c.c_uint32)]
k.VirtualFree.restype=c.c_int;k.VirtualFree.argtypes=[c.c_void_p,c.c_size_t,c.c_uint32]
def alloc(n):p=k.VirtualAlloc(None,n,0x3000,4);assert p;return p
def put(addr,b):c.memmove(addr,b,len(b))
def read(addr,n):return c.string_at(addr,n)
def protect(addr,n,flags):o=c.c_uint32();assert k.VirtualProtect(addr,n,flags,c.byref(o));return o.value
def ptr(addr,p):put(addr,s.pack('<Q',p))
def fn(p,arity=1):return c.WINFUNCTYPE(c.c_void_p,*([c.c_void_p]*arity))(p)
G=alloc(0x1200000);D=alloc(0x5d000)
audit=json.loads((opts.approved_karaoke/'dll-audit.json').read_text(encoding='utf8'))
syms={a:int(v,16) for a,v in audit['symbols'].items()}
expected={0xfc111c:bytes.fromhex('01000000'),0x58c7c5:bytes.fromhex('3c017555'),0x58c7f1:bytes.fromhex('4c8d0d60d6770041b80d000000488d15cbd67700'),0x81bd70:bytes.fromhex('0fb605256e9c00488d4da0ba08000000'),0x861a4d:bytes.fromhex('c7435501006401c6435001c7436300000132'),0x883a70:bytes.fromhex('488bc4488958084889681048897018'),0x58aecb:bytes.fromhex('e8a08b2f00'),0x58d861:bytes.fromhex('e80a622f00')}
try:
 for a,b in expected.items():put(G+a,b)
 # Originals referenced by the stub. Stub continuations return selected label/path.
 put(G+0xd09ed0,b'data/minigame/karaoke_en_e.par\0')
 put(G+0xd09e58,b'data/minigame/karaoke\0')
 put(G+0x58c805,bytes.fromhex('4889d0c3')) # mov rax,rdx; ret
 put(G+0x81be0e,bytes.fromhex('4c89e0415d415cc3')) # mov rax,r12; pop r13; pop r12; ret
 put(G+0x861a5f,bytes.fromhex('31c05bc3')) # xor eax,eax; pop rbx; ret
 # Caller wrappers reserve shadow space and preserve ABI. Exact call returns
 # to the two guarded native chart return offsets, not arbitrary synthetic offsets.
 for a in [0x58aed0,0x58d866,0x58a105]:put(G+a,bytes.fromhex('4883c428c3'))
 put(G+0x58a100,b'\xe8'+s.pack('<i',0x883a70-0x58a105))
 # Simulated tail observes XMM2/XMM3, XMM1 and original return address.
 put(G+0x883a7f,bytes.fromhex('f30f1111f30f115904f30f114908c3'))
 for a in [0x58c000,0x81b000,0x861000,0x883000,0x58a000,0x58d000]:protect(G+a,0x1000,0x20)
 put(D+0x5b000,raw[off(0x5b000):off(0x5b000)+len((opts.approved_karaoke/'karaoke.bin').read_bytes())])
 # Mock old init succeeds, log is inert. Other functions are genuine OS APIs.
 put(D+0x58db0,bytes.fromhex('b801000000c3'));put(D+0x1750,raw[off(0x1750):off(0x1750)+0xc5]);put(D+0x1a760,(str(ROOT/'unexpected-log.log')+'\0').encode('utf-16le'));assert not (ROOT/'unexpected-log.log').exists()
 for a,n in [(0x3c390,'VirtualProtect'),(0x3c2d0,'FlushInstructionCache'),(0x3c2e0,'GetCurrentProcess'),(0x3c300,'GetModuleHandleW'),(0x3c310,'GetProcAddress')]:ptr(D+a,c.cast(getattr(k,n),c.c_void_p).value)
 protect(D+0x5b000,0x1000,0x20);protect(D+0x58000,0x1000,0x20);protect(D+0x1000,0x1000,0x20)
 # Deliberately corrupt one guarded byte; prototype must not change anything.
 flag=protect(G+0x58c000,0x1000,4);put(G+0x58c7c5,b'\x90');protect(G+0x58c000,0x1000,flag)
 assert fn(D+syms['karaoke_init'])(G)==1
 assert read(G+0xfc111c,4)==expected[0xfc111c]
 assert read(G+0x81bd70,16)==expected[0x81bd70]
 flag=protect(G+0x58c000,0x1000,4);put(G+0x58c7c5,expected[0x58c7c5]);protect(G+0x58c000,0x1000,flag)
 # Deliberately corrupt each HD-specific guard in turn, before install.
 for site in (0x883a70,0x58aecb,0x58d861):
  page=site&~4095; flag=protect(G+page,0x1000,4);put(G+site,b'\x90');protect(G+page,0x1000,flag)
  assert fn(D+syms['karaoke_init'])(G)==1
  assert read(G+0xfc111c,4)==expected[0xfc111c]
  assert read(G+0x58c7f1,20)==expected[0x58c7f1]
  flag=protect(G+page,0x1000,4);put(G+site,expected[site]);protect(G+page,0x1000,flag)
 print('PASS: all three HD guard corruption cases leave existing settings / path sites untouched')
 assert fn(D+syms['karaoke_init'])(G)==1
 assert read(G+0xfc111c,4)==s.pack('<I',2)
 assert read(G+0x58c7c5,4)==bytes.fromhex('3c027455')
 for a,n in [(0x58c7f1,'dispatch_path'),(0x81bd70,'label_path'),(0x861a4d,'reset_path'),(0x883a70,'hd_scale_path')]:
  assert read(G+a,6)==bytes.fromhex('ff2500000000')
  assert s.unpack('<Q',read(G+a+6,8))[0]==D+syms[n]
 # exercise selected paths, including original EN/JA branch predicate separately.
 for mode,want in [(0,b'data/minigame/karaoke_en_e.par'),(1,b'data/minigame/karaoke_en_o.par'),(3,b'data/minigame/karaoke_en_e.par')]:
  put(G+0x11e2b9c,bytes([mode])); assert c.string_at(fn(G+0x58c7f1,0)())==want
 # build small native ABI wrappers for menu label and reset stubs.
 T=alloc(0x1000)
 # push r12; push r13; mov r13,rcx; mov rax,addr; jmp rax
 put(T,bytes.fromhex('415441554989cd48b8')+s.pack('<Q',G+0x81bd70)+bytes.fromhex('ffe0'))
 # push rbx; mov rbx,rcx; mov rax,addr; jmp rax
 put(T+64,bytes.fromhex('534889cb48b8')+s.pack('<Q',G+0x861a4d)+bytes.fromhex('ffe0'))
 for i,a in enumerate((0x58aecb,0x58d861,0x58a100)):
  put(T+128+32*i,bytes.fromhex('4883ec2848b8')+s.pack('<Q',G+a)+bytes.fromhex('ffe0'))
 protect(T,0x1000,0x20)
 try:
  labels=['c3a1c3acc3bdc3bdc2a7c386c394','c3b8c385c395c3b1c386c394c3bdc2a7c386c394','c38fc393c3bec385c3bdc2a7c386c394','c3a1c3acc3bdc3bdc2a7c386c394']
  for mode,h in enumerate(labels):
   put(G+0x11e2b9c,bytes([mode]));assert c.string_at(fn(T)(G))==bytes.fromhex(h)
  put(G+0x11e2b9c,b'\x02');fn(T+64)(G+0x11e2b40)
  assert read(G+0x11e2b9c,1)==b'\0'
  # Test mode 0/1/2 and unsupported fallback mode 3 on both exact return
  # addresses and a third generic renderer caller. Scales only change in two cases.
  for mode in range(4):
   put(G+0x11e2b9c,bytes([mode]))
   for i in range(3):
    out=(c.c_float*3)(); f=c.WINFUNCTYPE(None,c.c_void_p,c.c_float,c.c_float,c.c_float)(T+128+32*i)
    f(c.addressof(out),0.375,0.75,1.25)
    want=(0.375,0.625,0.375) if mode==0 and i<2 else (0.75,1.25,0.375)
    assert tuple(out)==want,(mode,i,tuple(out),want)
    # normalized UV unchanged, the destination width and height are exact
    # stock dimensions under every known caller when using a 2x asset.
    if i<2 and mode==0:
     assert 1024*out[0]==512*0.75 and 128*out[1]==64*1.25
  print('PASS: 12 native mode/caller permutations; exact HD physical dimensions and unchanged XMM1')
 finally:k.VirtualFree(T,0,0x8000)
 assert not (ROOT/'unexpected-log.log').exists()
 print('PASS: expected-byte failure leaves other sites untouched; successful hooks; three labels and fallback; two archive paths; reset RU')
 print('NOT TESTED: native menu cycle/persistence and actual HUD/TV')
finally:
 k.VirtualFree(G,0,0x8000);k.VirtualFree(D,0,0x8000)





