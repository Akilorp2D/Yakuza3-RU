import argparse, hashlib, io, json, mmap, os, shutil, struct, time, zipfile
from pathlib import Path
MAGIC=b'Y3D1'
HEADER=struct.Struct('<4sQ')
COPY=struct.Struct('<BQI')
DATA=struct.Struct('<BI')
def sha(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def exact(f,n):
    b=f.read(n)
    if len(b)!=n: raise ValueError('truncated delta')
    return b
def build_delta(stock,target,out,block):
    size=target.stat().st_size
    with stock.open('rb') as sf,target.open('rb') as tf,out.open('wb') as of:
        with mmap.mmap(sf.fileno(),0,access=mmap.ACCESS_READ) as src,mmap.mmap(tf.fileno(),0,access=mmap.ACCESS_READ) as dst:
            idx={}
            for pos in range(0,len(src)-block+1,block):
                b=src[pos:pos+block]
                k=hashlib.blake2b(b,digest_size=12).digest()
                if k not in idx: idx[k]=pos
            of.write(HEADER.pack(MAGIC,size))
            start=None; count=0; raw=bytearray(); reused=0
            def flush_copy():
                nonlocal start,count
                if count: of.write(COPY.pack(1,start,count))
                start=None; count=0
            def flush_data():
                if raw:
                    of.write(DATA.pack(2,len(raw))); of.write(raw); raw.clear()
            for pos in range(0,size,block):
                v=dst[pos:min(pos+block,size)]
                n=len(v); match=None
                if pos+n<=len(src) and src[pos:pos+n]==v: match=pos
                elif n==block:
                    candidate=idx.get(hashlib.blake2b(v,digest_size=12).digest())
                    if candidate is not None and src[candidate:candidate+n]==v: match=candidate
                if match is not None:
                    flush_data()
                    if count and start+count!=match: flush_copy()
                    if start is None: start=match
                    count+=n; reused+=n
                else:
                    flush_copy(); raw.extend(v)
                    if len(raw)>=1<<20: flush_data()
            flush_copy(); flush_data(); of.write(b'\x00')
    return reused
def rebuild(stock,patch,out,expected_size):
    with stock.open('rb') as source, out.open('xb') as f:
        magic,size=HEADER.unpack(exact(patch,HEADER.size))
        if magic!=MAGIC or size!=expected_size: raise ValueError('invalid target size')
        sl=stock.stat().st_size; written=0
        while True:
            op=exact(patch,1)[0]
            if op==0: break
            if op==1:
                pos,n=struct.unpack('<QI',exact(patch,12))
                if not n or pos+n>sl or written+n>size: raise ValueError('invalid copy')
                source.seek(pos)
                while n:
                    k=min(n,1<<20); f.write(exact(source,k)); written+=k; n-=k
            elif op==2:
                n=struct.unpack('<I',exact(patch,4))[0]
                if not n or written+n>size: raise ValueError('invalid literal')
                while n:
                    k=min(n,1<<20); f.write(exact(patch,k)); written+=k; n-=k
            else: raise ValueError('invalid opcode')
        if written!=size or patch.read(1): raise ValueError('invalid delta end')
def main():
    p=argparse.ArgumentParser()
    p.add_argument('--stock',type=Path,required=True)
    p.add_argument('--candidate',type=Path,required=True)
    p.add_argument('--manifest',type=Path,required=True)
    p.add_argument('--baseline-zip',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    a=p.parse_args()
    m=json.loads(a.manifest.read_text(encoding='utf-8-sig'))
    a.out.mkdir(exist_ok=False)
    restored=a.out/'Restored'; restored.mkdir()
    report=[]; metadata=[]; temp=a.out/'working.delta'
    result=a.out/'Yakuza3_RU_Compact_Prototype.zip'
    with zipfile.ZipFile(a.baseline_zip) as full,zipfile.ZipFile(result,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for i,t in enumerate(m['targets']):
            name=t['path']; new=a.candidate/name
            if new.stat().st_size!=t['size'] or sha(new)!=t['translated']: raise ValueError('candidate hash '+name)
            entry=f'{i:02d}.bin'; start=time.monotonic()
            if t['stock']:
                old=a.stock/name
                if sha(old)!=t['stock']: raise ValueError('stock hash '+name)
                block=2048 if t['size']>=20*1024*1024 else 512 if t['size']>=1024*1024 else 128
                reused=build_delta(old,new,temp,block)
                z.write(temp,entry); temp.unlink(); kind='delta'
            else:
                z.write(new,entry); reused=0; kind='full'
            comp=z.getinfo(entry).compress_size
            row={'path':name,'mode':kind,'stockBytesReused':reused,'patchZipBytes':comp,'fullZipBytes':full.getinfo(name).compress_size,'seconds':round(time.monotonic()-start,2)}
            report.append(row); metadata.append(dict(t,entry=entry,mode=kind))
            print(json.dumps(row,ensure_ascii=False),flush=True)
        z.writestr('manifest.json',json.dumps({'format':'Y3D1','version':m['version'],'gameExeSha':m['gameExeSha'],'targets':metadata},ensure_ascii=False,indent=2))
    with zipfile.ZipFile(result) as z:
        if z.testzip() is not None: raise ValueError('zip CRC')
        for t in metadata:
            name=t['path']; new=restored/name
            new.parent.mkdir(parents=True,exist_ok=True)
            with z.open(t['entry']) as f:
                if t['mode']=='delta':
                    old=a.stock/name
                    if sha(old)!=t['stock']: raise ValueError('stock changed')
                    rebuild(old,f,new,t['size'])
                else:
                    with new.open('xb') as o: shutil.copyfileobj(f,o)
            if new.stat().st_size!=t['size'] or sha(new)!=t['translated']: raise ValueError('reconstructed hash '+name)
            print('RESTORED SHA256 PASS',name,flush=True)
    summary={'targetsVerified':len(metadata),'stockVerified':sum(bool(t['stock']) for t in metadata),'baselineBytes':a.baseline_zip.stat().st_size,'compactBytes':result.stat().st_size,'compactSHA256':sha(result),'files':report}
    (a.out/'report.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary.items() if k!='files'}),flush=True)
if __name__=='__main__': main()
