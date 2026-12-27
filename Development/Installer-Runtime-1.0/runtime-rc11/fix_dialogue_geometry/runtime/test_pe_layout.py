"""Regression: reject R4 gap, repack both variants with exact mapped bytes."""
from pathlib import Path
import struct as s,sys
from repair_pe_layout import *
for v in ('r4','r5'):
    root=Path(sys.argv[1])
    old=(root/(v+'.dll')).read_bytes()
    failed=(root/(v+'-r6.dll')).read_bytes()
    fixed=(root/(v+'-r6b.dll')).read_bytes()
    assert repair(failed)==fixed
    assert mapped(failed)==mapped(fixed)
    assert validate(old) and validate(fixed)
    p,o,st,a,f,_,_,sections=inspect(fixed)
    _,oo,_,_,_,_,_,old_sections=inspect(old)
    assert len(sections)==len(old_sections)
    assert sections[:-1]==old_sections[:-1]
    assert all(fixed[o+112+k*8:o+120+k*8]==failed[o+112+k*8:o+120+k*8] for k in range(16))
    assert fixed[o+16:o+32]==old[oo+16:oo+32]
    assert fixed[o+112:o+136]==old[oo+112:oo+136]
    assert fixed[o+144:o+240]==old[oo+144:oo+240]
    assert s.unpack_from('<H',fixed,p+6)[0]==len(old_sections)
    z=bytearray(fixed);check=s.unpack_from('<I',z,o+64)[0];s.pack_into('<I',z,o+64,0)
    total=0
    for k in range(0,len(z),2):
        total+=z[k]|(z[k+1]<<8 if k+1<len(z) else 0);total=(total&65535)+(total>>16)
    total=(total&65535)+(total>>16);assert check==total+len(z)
    if v=='r4':
        try:validate(failed)
        except AssertionError as e: print('R1 regression detected:',e)
        else:raise AssertionError('gap not detected')
    print(v,'section adjacency, old and new exact mapped bytes, directories, checksum: PASS',H(fixed))
print('Real Windows loader: NOT TESTED (mandatory in installer).')
