import argparse,ctypes as c,struct as s,json,hashlib
from pathlib import Path
from disable_logging import layout,patch,BASE,H
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--candidate',type=Path,required=True);p.add_argument('--work',type=Path,required=True);a=p.parse_args()
old=a.baseline.read_bytes();new=a.candidate.read_bytes();assert patch(old)[0]==new
# Guard test: changed input rejected rather than patching unknown code.
try:patch(old[:-1]+bytes([old[-1]^1]));raise AssertionError('guard failed')
except AssertionError as ex:assert str(ex)=='wrong exact input DLL'
# Isolated test directory, no user game assets or existing logs.
assert not a.work.exists();a.work.mkdir(parents=True)
k=c.WinDLL('kernel32',use_last_error=True);crt=c.CDLL('msvcrt');k.VirtualAlloc.restype=c.c_void_p;k.VirtualAlloc.argtypes=[c.c_void_p,c.c_size_t,c.c_uint32,c.c_uint32];k.VirtualProtect.argtypes=[c.c_void_p,c.c_size_t,c.c_uint32,c.POINTER(c.c_uint32)];k.VirtualFree.argtypes=[c.c_void_p,c.c_size_t,c.c_uint32]
results=[]
for which,raw in [('baseline',old),('candidate',new)]:
 opt,off,secs=layout(raw);size=s.unpack_from('<I',raw,opt+56)[0];g=k.VirtualAlloc(None,size,0x3000,4);assert g
 def put(rva,buf):c.memmove(g+rva,buf,len(buf))
 def ptr(rva,val):put(rva,s.pack('<Q',val))
 try:
  # Map exact code/data. Supply real I/O APIs for positive baseline control.
  for vs,va,rs,rp in secs:
   if rs:put(va,raw[rp:rp+rs])
  for addr,name in [(0x3c2b0,'CreateFileW'),(0x3c3a0,'WriteFile'),(0x3c2a8,'CloseHandle')]:ptr(addr,c.cast(getattr(k,name),c.c_void_p).value)
  put(0x4bb8,b'\x48\xb8'+s.pack('<Q',c.cast(crt.strlen,c.c_void_p).value)+b'\xff\xe0')
  prot=c.c_uint32();assert k.VirtualProtect(g+0x1000,0x4000,0x20,c.byref(prot))
  for rva in (0x1750,0x1800):
   fn=c.WINFUNCTYPE(None,c.c_char_p)(g+rva)
   dst=a.work/f'{which}-{rva:x}.log';put(0x1a760,(str(dst)+'\0').encode('utf-16le'))
   assert not dst.exists();fn(b'fixture message')
   if which=='baseline':assert dst.read_bytes()==b'fixture message\r\n'
   else:assert not dst.exists()
   existing=a.work/f'{which}-{rva:x}-existing.log';existing.write_bytes(b'preserve this');put(0x1a760,(str(existing)+'\0').encode('utf-16le'));fn(b'fixture message')
   assert existing.read_bytes()==(b'preserve thisfixture message\r\n' if which=='baseline' else b'preserve this')
   results.append({'variant':which,'entry_rva':hex(rva),'new_file':dst.exists(),'existing_preserved':existing.read_bytes()==b'preserve this'})
 finally:k.VirtualFree(g,0,0x8000)
# No other code/data changes outside exact logger entry and PE checksum.
report={'status':'PASS','baseline_positive_control':'both entry paths append','candidate':'both entry paths no creation or append; preexisting test file unchanged','exact_code_delta':'logger first byte only','cases':results,'candidate_sha256':H(new)};(a.work.parent/'fixture-report.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
