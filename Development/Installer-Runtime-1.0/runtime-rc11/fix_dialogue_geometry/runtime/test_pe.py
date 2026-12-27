"""Static PE integration QA over exact R4/R5 baselines; no Windows execution."""
from pathlib import Path
import struct as s,hashlib,json
ROOT=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
def pe(b):
 p=s.unpack_from('<I',b,60)[0];assert b[p:p+4]==b'PE\0\0'
 n=s.unpack_from('<H',b,p+6)[0];o=p+24;st=o+s.unpack_from('<H',b,p+20)[0]
 assert s.unpack_from('<H',b,o)[0]==0x20b
 sec={}
 for i in range(n):
  at=st+40*i;name=b[at:at+8].split(b'\0')[0].decode()
  vs,va,rs,rp=s.unpack_from('<4I',b,at+8)
  sec[name]=(vs,va,rs,rp)
 def off(addr):
  for vs,va,rs,rp in sec.values():
   if va<=addr<va+rs:return rp+addr-va
  raise ValueError(hex(addr))
 dirs=[s.unpack_from('<II',b,o+112+8*i) for i in range(16)]
 return o,sec,off,dirs
def test():
 report=json.loads((ROOT/'build-report.json').read_text())
 for v in report['variants']:
  variant='r4' if '-r4.' in v['file'] else 'r5'
  old=(ROOT/variant/'dinput8.after.dll').read_bytes();new=(ROOT/v['file']).read_bytes()
  assert H(old)==v['before'] and H(new)==v['after']
  oo,os,of,od=pe(old);no,ns,nf,nd=pe(new)
  assert len(ns)==len(os) and set(ns)==set(os)
  last='.yui4' if variant=='r4' else '.yui5'
  assert all(os[k]==ns[k] for k in os if k!=last)
  assert ns[last][1]==os[last][1] and ns[last][3]==os[last][3]
  from repair_pe_layout import validate
  assert validate(new)
  # Preserve mapped existing bytes except exact intentional locations.
  allowed=[(of(0x21e7),7),(of(0x63c0),32),(of(0x22ee),4),
           (old.index(f'YuiRuntime R{variant[-1]}: initializing'.encode()),len(b'YuiRuntime R6: initializing'))]
  for k,(vs,va,rs,rp) in os.items():
   if rs:
    a=bytearray(old[rp:rp+rs]);b=bytearray(new[rp:rp+rs])
    for p,n in allowed:
     if rp<=p<rp+rs:a[p-rp:p-rp+n]=b[p-rp:p-rp+n]
    assert a==b,k
  # Exception directory only changes; export/import/reloc/TLS directories preserved.
  assert all(od[i]==nd[i] for i in range(16) if i!=3)
  oa,ol=od[3];na,nl=nd[3];assert nl==ol+12*len(report['unwind'])
  assert old[of(oa):of(oa)+ol]==new[nf(na):nf(na)+ol]
  entries=list(s.iter_unpack('<III',new[nf(na):nf(na)+nl]))
  for a,z,u in zip(entries,entries[1:],entries[2:]):
   assert 0<a[0]<a[1]<=z[0] and z[1]<=u[0],(a,z,u)
  for a,z,u in report['unwind']:
   assert (a,z,u) in entries
   hdr=new[nf(u):nf(u)+4]
   assert hdr[0]==1 and a<z and (u&3)==0 and hdr[1]<=z-a
  p=nf(0x21e7);assert new[p]==0xe8 and 0x21ec+s.unpack_from('<i',new,p+1)[0]==0x54000
  assert new[nf(0x63c0):nf(0x63c0)+32]==bytes.fromhex(v['sprite_sha'])
  assert s.unpack_from('<I',new,nf(0x22ee))[0]==v['sprite_size']
  assert new.count(bytes.fromhex('8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'))==1
  if variant=='r5':
   # R5 installed-feature call path remains exact.
   assert new[nf(0x2e55):nf(0x2e55)+7]==old[of(0x2e55):of(0x2e55)+7]
  # Checksum recomputation from zero field.
  z=bytearray(new);check=s.unpack_from('<I',z,no+64)[0];s.pack_into('<I',z,no+64,0)
  t=0
  for k in range(0,len(z),2):
   t+=z[k]|(z[k+1]<<8 if k+1<len(z) else 0);t=(t&65535)+(t>>16)
  t=(t&65535)+(t>>16);assert check==t+len(z)
  print(variant,'PE directories, exact section preservation, R5 Name hook, unwind order, checksums: PASS')
if __name__=='__main__':test()
