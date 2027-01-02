"""Synthetic QA only. Replaces both fixture-local hashes and lock name, not production source."""
import argparse,pathlib,zipfile,hashlib,struct,json
a=argparse.ArgumentParser();a.add_argument('--installer',type=pathlib.Path,required=True);a.add_argument('--legacy-installer',type=pathlib.Path,required=True);a.add_argument('--out',type=pathlib.Path,required=True);arg=a.parse_args()
p=arg.installer.resolve();old=arg.legacy_installer.resolve();o=arg.out.resolve();assert not o.exists();o.mkdir(parents=True)
h=lambda b:hashlib.sha256(b).hexdigest()
stock=o/'stock';stock.mkdir();exe=b'NOT-A-GAME; SYNTHETIC TEST FIXTURE';(stock/'Yakuza3.exe').write_bytes(exe)
legacy=json.loads((p/'manifest-1.2-nolog.json').read_text('utf8'));legacy['gameExeSha']=h(exe)
with zipfile.ZipFile(o/'payload.zip','w',zipfile.ZIP_DEFLATED) as z,zipfile.ZipFile(o/'overlay.zip','w',zipfile.ZIP_DEFLATED) as alt:
    rows=[]
    for t in legacy['targets']:
        path=t['path'];orig=('synthetic-original|'+path).encode();value=('synthetic-recommended|'+path).encode()
        if t['stock']:
            t['stock']=h(orig);f=stock/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(orig)
        t['size']=len(value);t['translated']=h(value)
        delta=lambda data:b'Y3D1'+struct.pack('<Q',len(data))+b'\x02'+struct.pack('<I',len(data))+data+b'\x00'
        z.writestr(path+'.delta' if t['stock'] else path,delta(value) if t['stock'] else value)
        v=dict(t)
        if path in ('data/scenario_en/mail.bin','data/bootpar/boot_en.par'):
            val=('synthetic-polivanov|'+path).encode();v.update(size=len(val),translated=h(val));alt.writestr(path+'.delta',delta(val))
        rows.append(v)
raw=json.dumps(legacy,indent=2).encode();(o/'manifest-1.2-nolog.json').write_bytes(raw)
base=dict(legacy,version='1.3');(o/'manifest.json').write_text(json.dumps(base,indent=2),'utf8')
alt=dict(base,targets=rows);(o/'manifest-alt.json').write_text(json.dumps(alt,indent=2),'utf8')
for name in ('Installer.cs','Transactions.cs'):
    for root,outname in ((p,name),(old,'Legacy-'+name)):
        s=(root/name).read_text('utf-8-sig')
        s=s.replace('5a97dd0e7215cd0ffcedd592d848029fc37014081d24b7ec231423d455afd21b',h(raw))
        s=s.replace(r'Global\Yakuza3RU.Installation.Transaction.v1',r'Global\Yakuza3RU.Installation.Transaction.QA'+h(str(o).encode())[:12])
        (o/outname).write_text(s,'utf8')
print('Synthetic fixture: 22 targets, 2 alternate changes, no game executable, distinct test mutex.')
