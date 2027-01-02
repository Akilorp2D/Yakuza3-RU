"""Synthetic fixture for package_editions.py; no real assets or registry writes."""
import argparse,copy,hashlib,json,pathlib,struct,types,zipfile,sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]))
import package_editions as p
H=lambda b:hashlib.sha256(b).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n','utf8')
def encode_data(path,kind):return (kind+'|'+path+'|').encode()*3
def delta(data):return b'Y3D1'+struct.pack('<Q',len(data))+b'\x02'+struct.pack('<I',len(data))+data+b'\x00'
def manifest(m,values,version='1.3'):
    m=copy.deepcopy(m);m['version']=version
    for t in m['targets']:t.update(translated=H(values[t['path']]),size=len(values[t['path']]))
    return m
def manual(path,values):
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for name,value in values.items():z.writestr(name,value)
def payload(path,m,values,targets):
    with zipfile.ZipFile(path,'x',zipfile.ZIP_DEFLATED) as z:
        for t in targets:
            value=values[t['path']];z.writestr(p.v.entry(t),delta(value) if t['stock'] else value)
def main():
    arg=argparse.ArgumentParser();arg.add_argument('--out',type=pathlib.Path,required=True);a=arg.parse_args();d=a.out.resolve();assert not d.exists();d.mkdir(parents=True)
    src=pathlib.Path(__file__).resolve().parents[1];m=json.loads((src/'manifest-1.2-nolog.json').read_text('utf8'))
    stock=d/'stock';stock.mkdir();exe=b'NOT A GAME; FIXTURE ONLY';(stock/'Yakuza3.exe').write_bytes(exe);m['gameExeSha']=H(exe)
    for t in m['targets']:
        if t['stock']:
            raw=encode_data(t['path'],'stock');t['stock']=H(raw);f=stock/t['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw)
    old_rec={t['path']:encode_data(t['path'],'R3 default') for t in m['targets']}
    v0,v1,v2=[x['path'] for x in m['targets'][:3]]
    old_pol=dict(old_rec);old_pol[v0]=encode_data(v0,'R3 Polivanov')
    new_rec=dict(old_rec);new_rec[v1]=encode_data(v1,'R4 default')
    new_pol=dict(new_rec);new_pol[v0]=old_pol[v0];new_pol[v2]=encode_data(v2,'R4 Polivanov')
    leg=manifest(m,old_rec,'1.2');orec=manifest(m,old_rec);opol=manifest(m,old_pol);rec=manifest(m,new_rec);pol=manifest(m,new_pol)
    for name,val in [('legacy',leg),('prior-rec',orec),('prior-pol',opol),('rec',rec),('pol',pol)]:write(d/(name+'.json'),val)
    p.LEGACY_HASH=p.H(d/'legacy.json');p.PRIOR_REC_HASH=p.H(d/'prior-rec.json');p.PRIOR_POL_HASH=p.H(d/'prior-pol.json')
    payload(d/'prior-payload.zip',orec,old_rec,orec['targets']);payload(d/'prior-overlay.zip',opol,old_pol,p.changed(orec,opol))
    write(d/'prior-payload-lock.json',{'size':(d/'prior-payload.zip').stat().st_size,'sha256':p.H(d/'prior-payload.zip'),'entries':22})
    write(d/'prior-overlay-lock.json',{'overlay_bytes':(d/'prior-overlay.zip').stat().st_size,'overlay_sha256':p.H(d/'prior-overlay.zip'),'manifest_sha256':p.H(d/'prior-pol.json'),'entries':1})
    manual(d/'rec-manual.zip',new_rec);manual(d/'pol-manual.zip',new_pol)
    args=types.SimpleNamespace(legacy=d/'legacy.json',recommended_manifest=d/'rec.json',polivanov_manifest=d/'pol.json',recommended_manual=d/'rec-manual.zip',polivanov_manual=d/'pol-manual.zip',prior_recommended_manifest=d/'prior-rec.json',prior_polivanov_manifest=d/'prior-pol.json',prior_payload=d/'prior-payload.zip',prior_payload_lock=d/'prior-payload-lock.json',prior_overlay=d/'prior-overlay.zip',prior_overlay_lock=d/'prior-overlay-lock.json',stock=stock,out=d/'r4')
    r=p.prepare(args);assert r['base_changed_since_prior']==1 and r['alternate_changed_against_base']==2 and r['shared']==20
    assert sum(x['mode']=='reused_exact_prior' for x in r['base_files'])==21
    assert sum(x['mode']=='new_stock_delta' for x in r['base_files'])==1
    assert sum(x['mode']=='reused_exact_prior' for x in r['alternate_files'])==1
    assert sum(x['mode']=='new_stock_delta' for x in r['alternate_files'])==1
    assert r['base_replay']==22 and r['alternate_replay']==2
    manual(d/'old-rec-manual.zip',old_rec);manual(d/'old-pol-manual.zip',old_pol)
    args.recommended_manifest=d/'prior-rec.json';args.polivanov_manifest=d/'prior-pol.json';args.recommended_manual=d/'old-rec-manual.zip';args.polivanov_manual=d/'old-pol-manual.zip';args.out=d/'unchanged'
    r2=p.prepare(args);assert r2['payload_path']==str(d/'prior-payload.zip') and not (d/'unchanged/payload.zip').exists()
    assert r2['base_changed_since_prior']==0 and r2['alternate_changed_against_base']==1
    bad=dict(old_pol);bad[v0]=encode_data(v0,'different content');manual(d/'bad-manual.zip',bad);args.polivanov_manual=d/'bad-manual.zip';args.out=d/'must-not-exist'
    try:p.prepare(args)
    except ValueError as ex:assert 'Manual resource' in str(ex)
    else:raise AssertionError('Bad manual accepted')
    assert not args.out.exists()
    print('PACKAGING FIXTURE PASS: changed default, changed alternate, prior-entry reuse, exact replay, no whole-base duplication if unchanged, incorrect manual refused before output')
if __name__=='__main__':main()
