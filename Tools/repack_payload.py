import json,shutil,sys,zipfile
from pathlib import Path
manifest,trial,out=map(Path,sys.argv[1:])
m=json.loads(manifest.read_text(encoding="utf-8-sig"))
with zipfile.ZipFile(trial) as zr,zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for i,t in enumerate(m['targets']):
        name=t['path']+('.delta' if t['stock'] else '')
        with zr.open(f'{i:02d}.bin') as a,z.open(name,'w') as b:shutil.copyfileobj(a,b)
with zipfile.ZipFile(out) as z:
    assert len(z.infolist())==len(m["targets"]) and z.testzip() is None
print(out.stat().st_size)
