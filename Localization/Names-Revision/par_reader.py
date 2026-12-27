from struct import unpack_from as u, pack_into
from pathlib import Path
from dataclasses import dataclass

def sllz(data):
    if data[:6] != b'SLLZ\0\1': raise ValueError(data[:6])
    start,size,csize=u('<HII',data,6)
    assert csize==len(data)
    p=start
    out=bytearray()
    flags=data[p];p+=1
    remaining=8
    while len(out)<size:
        backref=flags&128
        flags=(flags<<1)&255
        remaining-=1
        if not remaining:
            flags=(data[p] if p<len(data) else 0);p+=1
            remaining=8
        if backref:
            x,=u('<H',data,p);p+=2
            off=(x>>4)+1
            for _ in range((x&15)+3): out.append(out[-off])
        else: out.append(data[p]);p+=1
    assert len(out)==size and p<=len(data)
    return bytes(out)

@dataclass
class Entry:
    name:str
    record:int
    flags:int
    length:int
    packed:int
    offset:int
    def raw(self,b): return b[self.offset:self.offset+(self.packed if self.flags&0x80000000 else self.length)]
    def decoded(self,b):
        data=self.raw(b)
        return sllz(data) if self.flags&0x80000000 else data

def paris(b):
    assert b[:6]==b'PARC\x02\x01'
    d,do,n,no=u('>4I',b,16)
    assert do==(d+n)*64+32 and no==d*32+do
    names=[b[32+64*i:96+64*i].split(b'\0')[0].decode('ascii') for i in range(d+n)]
    dirs=[u('>4I',b,do+32*i) for i in range(d)]
    def recurse(i,base):
        dc,ds,fc,fs=dirs[i]
        base+=names[i]+'/'
        for j in range(fs,fs+fc):
            loc=no+32*j
            yield Entry(base+names[d+j],loc,*u('>4I',b,loc))
        for j in range(ds,ds+dc):
            yield from recurse(j,base)
    o=list(recurse(0,''))
    assert len(o)==n and len({e.name for e in o})==n
    for e in o:
        assert e.offset>=no+32*n and e.offset+len(e.raw(b))<=len(b)
    return o

if __name__=='__main__':
    for p in sorted(Path('inputs').glob('*.par')):
        b=p.read_bytes()
        o=paris(b)
        fail=[]
        for e in o:
            try: e.decoded(b)
            except Exception as x: fail.append((e.name,type(x).__name__,str(x)))
        print(p,len(o),'decode errors',len(fail),fail[:3])
        if 'wdr' in p.name:
            from collections import Counter
            print(Counter(e.name.split('/')[-2] for e in o))
            print([e.name for e in o if '03_1' in e.name][:15])
