"""Build two pinned, stock-based Y3D1 payloads from sealed manual edition ZIPs.

No full game extraction; prior exact entries are reused. Only changed stock targets
are temporarily extracted one at a time; all reconstructed outputs are SHA-256 checked.
"""
import argparse,hashlib,json,pathlib,shutil,zipfile
from block_delta import build_delta
from importlib.machinery import SourceFileLoader
v=SourceFileLoader('edition_replay',str(pathlib.Path(__file__).with_name('verify-editions.py'))).load_module()
LEGACY_HASH='5a97dd0e7215cd0ffcedd592d848029fc37014081d24b7ec231423d455afd21b'
PRIOR_REC_HASH='fa2ded6156fea1dfb9f7efbc634c9831f2305c222ee4a98358c47cd868aaba03'
PRIOR_POL_HASH='b8bc5c4100a8facd8011e622dcb9efe082db967231ac86bd2814034d13afc54b'
require=v.require
H=v.filehash
J=lambda p:json.loads(p.read_text('utf-8-sig'))
def ident(t):return t['translated'].lower(),t['size']
def same_paths(a,b):
    return a['gameExeSha'].lower()==b['gameExeSha'].lower() and len(a['targets'])==len(b['targets']) and all((x['path'],x['stock'])==(y['path'],y['stock']) for x,y in zip(a['targets'],b['targets']))
def changed(a,b):
    require(same_paths(a,b),'Target paths/stock differ')
    return [y for x,y in zip(a['targets'],b['targets']) if ident(x)!=ident(y)]
def verify_manual(z,m):
    v.names(z,[t['path'] for t in m['targets']])
    for t in m['targets']:
        require(z.getinfo(t['path']).file_size==t['size'],'Manual resource size '+t['path'])
        with z.open(t['path']) as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        require(actual==t['translated'].lower(),'Manual resource SHA mismatch '+t['path'])
def verify_stock(stock,m):
    require(H(stock/'Yakuza3.exe')==m['gameExeSha'].lower(),'Stock executable hash')
    for t in m['targets']:
        if t['stock']: require(H(stock/t['path'])==t['stock'].lower(),'Stock resource mismatch '+t['path'])
def copy_entry(source,source_name,dest,new_name):
    info=zipfile.ZipInfo(new_name);info.compress_type=zipfile.ZIP_DEFLATED;info.file_size=source.getinfo(source_name).file_size
    with source.open(source_name) as f,dest.open(info,'w') as w:shutil.copyfileobj(f,w,1<<20)
def build_pack(out,targets,manual,prior,stock,temp,report):
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for t in targets:
            path=t['path'];entry=v.entry(t)
            old=prior.get((path,*ident(t)))
            if old:
                src,old_name=old;copy_entry(src,old_name,z,entry);mode='reused_exact_prior'
            elif not t['stock']:
                copy_entry(manual,path,z,entry);mode='new_raw'
            else:
                target=temp/'work-target.bin';delta=temp/'work-patch.delta'
                require(not target.exists() and not delta.exists(),'Temporary collision')
                try:
                    with manual.open(path) as src,target.open('xb') as dst:shutil.copyfileobj(src,dst,1<<20)
                    require(target.stat().st_size==t['size'] and H(target)==t['translated'].lower(),'Temporary target mismatch: '+path)
                    block=2048 if t['size']>=20*1024*1024 else 512 if t['size']>=1024*1024 else 128
                    reused=build_delta(stock/path,target,delta,block)
                    z.write(delta,entry);mode='new_stock_delta'
                finally:
                    if target.is_file():target.unlink()
                    if delta.is_file():delta.unlink()
            report.append({'path':path,'mode':mode,'archive_entry_bytes':z.getinfo(entry).compress_size})
            print(out.name,mode,path,flush=True)
def write_json(p,value):
    with p.open('x',encoding='utf8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
def prepare(args):
    legacy=J(args.legacy);rec=J(args.recommended_manifest);pol=J(args.polivanov_manifest);oldrec=J(args.prior_recommended_manifest);oldpol=J(args.prior_polivanov_manifest)
    require(H(args.legacy)==LEGACY_HASH and H(args.prior_recommended_manifest)==PRIOR_REC_HASH and H(args.prior_polivanov_manifest)==PRIOR_POL_HASH,'Historical manifest seal mismatch')
    for m in (rec,pol,oldrec,oldpol):v.check_manifest(m);require(same_paths(m,legacy),'Manifest must use exact known stock paths')
    want_alt=changed(rec,pol);prior_alt=changed(oldrec,oldpol)
    require(want_alt,'Both editions are identical')
    base_lock=J(args.prior_payload_lock);pol_lock=J(args.prior_overlay_lock)
    require(args.prior_payload.stat().st_size==base_lock['size'] and H(args.prior_payload)==base_lock['sha256'].lower(),'Historical base payload seal mismatch')
    require(args.prior_overlay.stat().st_size==pol_lock['overlay_bytes'] and H(args.prior_overlay)==pol_lock['overlay_sha256'].lower() and H(args.prior_polivanov_manifest)==pol_lock['manifest_sha256'].lower(),'Historical alternate payload seal mismatch')
    require(not args.out.exists(),'Output folder must be new')
    out=args.out.resolve();stock=args.stock.resolve()
    require(not out.is_relative_to(stock) and not stock.is_relative_to(out),'Output must be isolated from stock')
    verify_stock(stock,rec)
    with zipfile.ZipFile(args.recommended_manual) as mr,zipfile.ZipFile(args.polivanov_manual) as mp,zipfile.ZipFile(args.prior_payload) as pr,zipfile.ZipFile(args.prior_overlay) as pp:
        verify_manual(mr,rec);verify_manual(mp,pol)
        v.names(pr,[v.entry(t) for t in oldrec['targets']]);v.names(pp,[v.entry(t) for t in prior_alt])
        prior={(t['path'],*ident(t)):(pr,v.entry(t)) for t in oldrec['targets']}
        prior.update({(t['path'],*ident(t)):(pp,v.entry(t)) for t in prior_alt})
        out.mkdir(parents=True);temp=out/'work';temp.mkdir()
        rrows=[];prows=[]
        unchanged=not changed(oldrec,rec)
        if unchanged:
            payload=args.prior_payload.resolve();rrows=[{'path':t['path'],'mode':'entire_prior_payload_reused'} for t in rec['targets']]
        else:
            payload=out/'payload.zip';build_pack(payload,rec['targets'],mr,prior,stock,temp,rrows)
        overlay=out/'polivanov-overlay.zip';build_pack(overlay,want_alt,mp,prior,stock,temp,prows)
        # Reconstruct each output in memory/stream against stock, never extract the complete game.
        with zipfile.ZipFile(payload) as z,zipfile.ZipFile(overlay) as za:
            v.names(z,[v.entry(t) for t in rec['targets']]);v.names(za,[v.entry(t) for t in want_alt])
            for t in rec['targets']:v.replay(z,v.entry(t),t,stock)
            for t in want_alt:v.replay(za,v.entry(t),t,stock)
        require(not any(temp.iterdir()),'Temporary staging not empty');temp.rmdir()
    # Copy only verified small manifests. Locks bind both external resources to exact manifest bytes.
    rec_manifest=out/'manifest.json';pol_manifest=out/'manifest-polivanov.json'
    shutil.copyfile(args.recommended_manifest,rec_manifest);shutil.copyfile(args.polivanov_manifest,pol_manifest)
    base={'size':payload.stat().st_size,'sha256':H(payload),'entries':len(rec['targets']),'manifest_sha256':H(rec_manifest),'manifest_bytes':rec_manifest.stat().st_size}
    alt={'manifest_sha256':H(pol_manifest),'manifest_bytes':pol_manifest.stat().st_size,'overlay_sha256':H(overlay),'overlay_bytes':overlay.stat().st_size,'entries':len(want_alt)}
    write_json(out/'payload-lock.json',base);write_json(out/'polivanov-payload-lock.json',alt)
    result={'status':'PAYLOADS_VERIFIED_FROM_EXACT_MANUALS_AND_STOCK','payload_path':str(payload),'overlay_path':str(overlay),'base_changed_since_prior':len(changed(oldrec,rec)),'alternate_changed_against_base':len(want_alt),'shared':len(rec['targets'])-len(want_alt),'base_replay':len(rec['targets']),'alternate_replay':len(want_alt),'base_lock':base,'alternate_lock':alt,'base_files':rrows,'alternate_files':prows}
    write_json(out/'PACKAGING_REPORT.json',result)
    print(json.dumps({k:v for k,v in result.items() if not k.endswith('_files')},ensure_ascii=False),flush=True)
    return result
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('legacy','recommended-manifest','polivanov-manifest','recommended-manual','polivanov-manual','prior-recommended-manifest','prior-polivanov-manifest','prior-payload','prior-payload-lock','prior-overlay','prior-overlay-lock','stock','out'):
        parser.add_argument('--'+key,type=pathlib.Path,required=True)
    prepare(parser.parse_args())
if __name__=='__main__':main()
