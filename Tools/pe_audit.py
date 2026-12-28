import sys,struct,json,hashlib
from pathlib import Path
def pe(path):
    b=path.read_bytes();u16=lambda p:struct.unpack_from('<H',b,p)[0];u32=lambda p:struct.unpack_from('<I',b,p)[0]
    assert b[:2]==b'MZ';p=u32(0x3c);assert b[p:p+4]==b'PE\0\0'
    n=u16(p+6);o=p+24;magic=u16(o);assert magic in (0x10b,0x20b);is64=magic==0x20b
    d=o+(112 if is64 else 96);st=o+u16(p+20);sections=[]
    for i in range(n):
        pos=st+i*40;vs,va,rs,rp=struct.unpack_from('<4I',b,pos+8);f=u32(pos+36);name=b[pos:pos+8].rstrip(b'\0').decode('ascii','replace')
        assert rp+rs<=len(b)
        sections.append(dict(name=name,rva=va,virtualSize=vs,rawOffset=rp,rawSize=rs,read=bool(f&0x40000000),write=bool(f&0x80000000),execute=bool(f&0x20000000)))
    def off(rva):
        for s in sections:
            if s['rva']<=rva<s['rva']+s['rawSize']:return s['rawOffset']+rva-s['rva']
        if rva<u32(o+60):return rva
        raise ValueError(f'RVA 0x{rva:x}')
    def cs(p):return b[p:b.index(0,p)].decode('ascii','replace')
    ir,il=struct.unpack_from('<II',b,d+8);imports={}
    if ir:
        q=off(ir);step=8 if is64 else 4;fmt='<Q' if is64 else '<I';mask=1<<(63 if is64 else 31)
        for i in range(512):
            oft,ts,forward,nm,ft=struct.unpack_from('<5I',b,q+i*20)
            if not any((oft,ts,forward,nm,ft)):break
            dll=cs(off(nm));names=[];t=off(oft or ft)
            for k in range(4096):
                a,=struct.unpack_from(fmt,b,t+k*step)
                if not a:break
                names.append(f'ordinal:{a&0xffff}' if a&mask else cs(off(a)+2))
            imports[dll]=names
    er,el=struct.unpack_from('<II',b,d);exports=[]
    if er:
        t=off(er);nn=u32(t+24);na=u32(t+32)
        assert nn<10000
        exports=[cs(off(u32(off(na)+i*4))) for i in range(nn)]
    certOff,certSize=struct.unpack_from('<II',b,d+4*8);rawEnd=max([u32(o+60)]+[s['rawOffset']+s['rawSize'] for s in sections])
    return dict(file=path.name,size=len(b),sha256=hashlib.sha256(b).hexdigest(),arch='x64' if is64 else 'x86/managed PE32',sections=sections,overlayBytes=len(b)-rawEnd,certificateTableSize=certSize,imports=imports,exports=exports)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description='Read-only PE metadata inspection; not a malware verdict.')
    parser.add_argument('files',type=Path,nargs='+')
    args=parser.parse_args()
    print(json.dumps([pe(f) for f in args.files],indent=2,ensure_ascii=False))