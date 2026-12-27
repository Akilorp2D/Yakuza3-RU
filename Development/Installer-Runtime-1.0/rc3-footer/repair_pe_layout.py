"""Repack R6 extension into the preceding executable section at identical RVAs.
Keep existing mapped code, exports, imports, relocations, unwind records and entrypoint.
PE virtual ranges must be contiguous per Microsoft PE format.
"""
import struct as s,hashlib
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
def align(n,a):return (n+a-1)//a*a
def inspect(b):
    p=s.unpack_from('<I',b,60)[0];assert b[p:p+4]==b'PE\0\0'
    o=p+24;n=s.unpack_from('<H',b,p+6)[0];st=o+s.unpack_from('<H',b,p+20)[0]
    assert s.unpack_from('<H',b,o)[0]==0x20b and s.unpack_from('<H',b,p+4)[0]==0x8664
    a,f=s.unpack_from('<II',b,o+32);size,hdr=s.unpack_from('<II',b,o+56)
    sections=[]
    for i in range(n):
        pos=st+i*40;name,vs,va,rs,rp,*_,flags=s.unpack_from('<8s6I2HI',b,pos)
        sections.append(dict(pos=pos,name=name,vs=vs,va=va,rs=rs,rp=rp,flags=flags))
    return p,o,st,a,f,size,hdr,sections
def validate(b):
    p,o,st,a,f,size,hdr,secs=inspect(b)
    assert st+len(secs)*40<=hdr<=len(b)
    assert hdr%f==0
    prev=align(hdr,a)
    raw=[]
    for x in secs:
        assert x['va']==prev,(x['name'],hex(x['va']),hex(prev))
        prev=x['va']+align(max(x['vs'],x['rs']),a)
        if x['rs']:
            assert x['rp']>=hdr and x['rp']%f==0 and x['rs']%f==0 and x['rp']+x['rs']<=len(b)
            raw.append((x['rp'],x['rp']+x['rs']))
    assert prev==size
    raw.sort();assert all(x[1]<=y[0] for x,y in zip(raw,raw[1:]))
    for i,(rva,ln) in enumerate(s.iter_unpack('<II',b[o+112:o+240])):
        if not (rva or ln):continue
        assert rva and ln
        if i==4:assert rva+ln<=len(b);continue
        assert any(x['va']<=rva and rva+ln<=x['va']+x['vs'] for x in secs),(i,hex(rva),ln)
    return True
def repair(b):
    b=bytearray(b);p,o,st,a,f,size,hdr,secs=inspect(b)
    last,ext=secs[-2:]
    assert last['name'] in (b'.yui4\0\0\0',b'.yui5\0\0\0') and ext['name']==b'.yui6\0\0\0'
    assert last['flags']==ext['flags']==0x60000020
    assert last['rp']+last['rs']==ext['rp'] and ext['rp']+ext['rs']==len(b)
    gap=ext['va']-last['va']-last['rs'];assert gap>=0 and gap%f==0
    b[ext['rp']:ext['rp']]=bytes(gap)
    s.pack_into('<I',b,last['pos']+8,ext['va']-last['va']+ext['vs'])
    s.pack_into('<I',b,last['pos']+16,last['rs']+gap+ext['rs'])
    b[ext['pos']:ext['pos']+40]=bytes(40)
    s.pack_into('<H',b,p+6,len(secs)-1)
    code=s.unpack_from('<I',b,o+4)[0];s.pack_into('<I',b,o+4,code+gap)
    s.pack_into('<I',b,o+64,0)
    c=0
    for i in range(0,len(b),2):
        c+=b[i]+((b[i+1] if i+1<len(b) else 0)<<8);c=(c&65535)+(c>>16)
    c=(c&65535)+(c>>16);s.pack_into('<I',b,o+64,c+len(b))
    validate(b)
    return bytes(b)
def mapped(b):
    _,_,_,_,_,size,_,ss=inspect(b)
    z=bytearray(size)
    for x in ss:z[x['va']:x['va']+x['rs']]=b[x['rp']:x['rp']+x['rs']]
    return bytes(z)
if __name__=='__main__':
    import sys
    orig=Path(sys.argv[1]).read_bytes()
    result=repair(orig);assert mapped(orig)==mapped(result)
    Path(sys.argv[2]).write_bytes(result);print(H(result),len(result))
