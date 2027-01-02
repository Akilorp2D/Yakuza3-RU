"""Integrate independently verified, disjoint full resource replacements into two exact manual ZIPs.
No live game changes. Source and candidate hashes checked; unchanged compressed entries copied exactly.
"""
from pathlib import Path
import sys,hashlib,copy,json,zipfile,shutil
import argparse
ap=argparse.ArgumentParser()
ap.add_argument('--repo',type=Path,required=True)
ap.add_argument('--input-dir',type=Path,required=True)
ap.add_argument('--text',type=Path,required=True)
ap.add_argument('--graphics-default',type=Path,required=True)
ap.add_argument('--graphics-polivanov',type=Path,required=True)
ap.add_argument('--out',type=Path,required=True)
args=ap.parse_args()
s=args.input_dir.resolve();out=args.out.resolve();textroot=args.text.resolve()
assert s.is_dir() and not out.exists() and not out.is_relative_to(s)
out.mkdir(parents=True)
text=json.loads((textroot/'RESULTS.json').read_text('utf8'))
additions={}
for kind,root in [('default',args.graphics_default),('polivanov',args.graphics_polivanov)]:
 root=root.resolve();report=json.loads((root/'GRAPHIC_RESOURCES_REPORT.json').read_text('utf8'))
 additions[kind]=[{'path':x['path'],'before':x['before_sha256'],'after':x['after_sha256'],'bytes':x['size_after'],'file':str(root/x['path'])} for x in report]

def H(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def Hz(z,name):
 with z.open(name) as f:return hashlib.file_digest(f,'sha256').hexdigest()
files={'default':('Yakuza3_RU_Manual_1.3.zip','manifest-1.3-r3-recommended.json'),'polivanov':('Yakuza3_RU_Manual_Polivanov_1.3.zip','manifest-1.3-r3-polivanov.json')}
reports={}
for kind,(name,man) in files.items():
 baseline=s/name; m=json.loads((args.repo/'Installer'/man).read_text('utf8'))
 expected={t['path']:t for t in m['targets']};assert len(expected)==22
 changes={t['path']:{**t,'file':str(textroot/kind/'changed'/t['path'])} for t in text[kind]['changed_assets']}
 assert len(changes)==len(text[kind]['changed_assets']) and not text[kind]['blocked']
 for item in additions[kind]:
  assert item['path'] not in changes,('overlap',kind,item['path']);changes[item['path']]=item
 for rel,c in changes.items():
  p=Path(c['file']);assert rel in expected and c['before']==expected[rel]['translated'] and H(p)==c['after'] and p.stat().st_size==c['bytes'],(kind,rel)
 dest=out/name;assert not dest.exists()
 with zipfile.ZipFile(baseline) as z,zipfile.ZipFile(dest,'x',zipfile.ZIP_DEFLATED,compresslevel=5) as w:
  entries=z.infolist();assert set(z.namelist())==set(expected) and len(entries)==22
  offsets=sorted([i.header_offset for i in entries]+[z.start_dir]);ends=dict(zip(offsets,offsets[1:]))
  for i in entries:
   rel=i.filename;t=expected[rel];assert i.file_size==t['size'] and Hz(z,rel)==t['translated'],(kind,rel)
   j=copy.copy(i)
   if rel in changes:
    c=changes[rel];p=Path(c['file']);j.file_size=p.stat().st_size
    with p.open('rb') as f,w.open(j,'w',force_zip64=False) as g: shutil.copyfileobj(f,g,4*1024*1024)
    t['size']=c['bytes'];t['translated']=c['after']
   else:
    z.fp.seek(i.header_offset);n=ends[i.header_offset]-i.header_offset;j.header_offset=w.fp.tell()
    while n:
     block=z.fp.read(min(n,4*1024*1024));assert block;w.fp.write(block);n-=len(block)
    w.start_dir=w.fp.tell();w.filelist.append(j);w.NameToInfo[j.filename]=j;w._didModify=True
  w.comment=z.comment
 with zipfile.ZipFile(dest) as z:
  assert len(z.infolist())==22 and set(z.namelist())==set(expected)
  for rel,t in expected.items():assert z.getinfo(rel).file_size==t['size'] and Hz(z,rel)==t['translated'],(kind,rel)
 mf=out/('manifest-recommended.json' if kind=='default' else 'manifest-polivanov.json')
 mf.write_text(json.dumps(m,indent=2,ensure_ascii=False),encoding='utf8')
 reports[kind]={'manual':str(dest),'sha256':H(dest),'bytes':dest.stat().st_size,'manifest':str(mf),'manifest_sha256':H(mf),'targets':22,'changes':list(changes),'source_manifest_sha256':H(args.repo/'Installer'/man)}
 print(kind,'22/22 verified',len(changes),'changed',dest.stat().st_size,flush=True)
(out/'MANUAL_SEAL.json').write_text(json.dumps(reports,indent=2,ensure_ascii=False),encoding='utf8')
print('BOTH MANUAL ARCHIVES VERIFIED',flush=True)
