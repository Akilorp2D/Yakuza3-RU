"""Read-only preflight of both installer editions against an exact stock fixture."""
import argparse,hashlib,json,pathlib,struct,zipfile
def require(v,e):
    if not v: raise ValueError(e)
def filehash(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def valid_hash(h):return isinstance(h,str) and len(h)==64 and all(c in '0123456789abcdefABCDEF' for c in h)
def check_manifest(m):
    require(m['version']=='1.3' and valid_hash(m['gameExeSha']) and len(m['targets'])==22,'Manifest shape')
    keys=set()
    for t in m['targets']:
        p=pathlib.PurePosixPath(t['path'])
        require(p.as_posix()==t['path'] and p.parts and not p.is_absolute() and '..' not in p.parts and ':' not in t['path'] and '\\' not in t['path'] and t['path'].lower()!='yakuza3.exe','Unsafe path '+t['path'])
        require(t['path'].lower() not in keys and valid_hash(t['translated']) and (t['stock'] is None or valid_hash(t['stock'])) and isinstance(t['size'],int) and t['size']>0,'Target invalid '+t['path']);keys.add(t['path'].lower())
def readexact(f,n):
    b=f.read(n);require(len(b)==n,'Truncated payload');return b
def transfer(f,digest,n):
    while n:
        b=readexact(f,min(n,1048576));digest.update(b);n-=len(b)
def replay(z,entry,t,stock):
    h=hashlib.sha256()
    with z.open(entry) as f:
        if t['stock'] is None:
            require(z.getinfo(entry).file_size==t['size'],'Raw size '+entry);transfer(f,h,t['size'])
        else:
            require(readexact(f,4)==b'Y3D1' and struct.unpack('<Q',readexact(f,8))[0]==t['size'],'Delta header '+entry)
            with (stock/t['path']).open('rb') as src:
                src.seek(0,2);source_len=src.tell();written=0
                while True:
                    op=readexact(f,1)
                    if op==b'\0':break
                    if op==b'\1':
                        pos,n=struct.unpack('<QI',readexact(f,12))
                        require(n>0 and pos+n<=source_len and n<=t['size']-written,'Invalid source range '+entry);src.seek(pos);transfer(src,h,n)
                    elif op==b'\2':
                        n=struct.unpack('<I',readexact(f,4))[0]
                        require(n>0 and n<=t['size']-written,'Invalid literal length '+entry);transfer(f,h,n)
                    else:raise ValueError('Unknown delta opcode '+entry)
                    written+=n
                require(written==t['size'],'Delta size '+entry)
        require(f.read(1)==b'' and h.hexdigest()==t['translated'].lower(),'Result hash/trailing bytes '+entry)
def entry(t):return t['path']+('.delta' if t['stock'] else '')
def names(z,expected):
    require(len(z.infolist())==len(expected) and set(z.namelist())==set(expected),'Missing, extra, or duplicate ZIP members')
def main():
    a=argparse.ArgumentParser()
    for k in ('base','legacy','alternate','payload','overlay','stock'):a.add_argument('--'+k,type=pathlib.Path,required=True)
    arg=a.parse_args()
    base=json.loads(arg.base.read_text('utf-8-sig'));old=json.loads(arg.legacy.read_text('utf-8-sig'));alt=json.loads(arg.alternate.read_text('utf-8-sig'))
    check_manifest(base);check_manifest(alt)
    require(filehash(arg.legacy)=='5a97dd0e7215cd0ffcedd592d848029fc37014081d24b7ec231423d455afd21b','Legacy 1.2 identity')
    require(base['gameExeSha']==alt['gameExeSha']==old['gameExeSha'] and len(base['targets'])==len(old['targets']) and all((b['path'],b['stock'])==(o['path'],o['stock']) for b,o in zip(base['targets'],old['targets'])),'Recommended paths/stock must match validated 1.2')
    require(all((b['path'],b['stock'])==(p['path'],p['stock']) for b,p in zip(base['targets'],alt['targets'])),'Alternate path/stock mismatch')
    changed=[p for b,p in zip(base['targets'],alt['targets']) if (b['translated'],b['size'])!=(p['translated'],p['size'])]
    require(changed,'Alternate must differ')
    require(filehash(arg.stock/'Yakuza3.exe')==base['gameExeSha'].lower(),'Stock executable hash')
    for t in base['targets']:
        if t['stock']: require(filehash(arg.stock/t['path'])==t['stock'].lower(),'Stock resource mismatch '+t['path'])
    with zipfile.ZipFile(arg.payload) as z,zipfile.ZipFile(arg.overlay) as altz:
        names(z,[entry(t) for t in base['targets']]);names(altz,[entry(t) for t in changed])
        for t in base['targets']:replay(z,entry(t),t,arg.stock);print('PASS recommended '+t['path'],flush=True)
        for t in changed:replay(altz,entry(t),t,arg.stock);print('PASS alternate '+t['path'],flush=True)
    print(f'PASS both editions: {len(base["targets"])} recommended, {len(changed)} alternate changed, {len(base["targets"])-len(changed)} shared',flush=True)
if __name__=='__main__':main()
