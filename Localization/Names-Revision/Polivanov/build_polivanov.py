from pathlib import Path
import sys,hashlib,zipfile,json,io,struct,shutil,collections
from PIL import Image,ImageChops,ImageStat
import argparse,subprocess
P=argparse.ArgumentParser(description='Build Polivanov edition from exact audited old and current resource archives; never writes game.')
P.add_argument('--repo',type=Path,required=True);P.add_argument('--previous',type=Path,required=True);P.add_argument('--current',type=Path,required=True);P.add_argument('--stock',type=Path,required=True);P.add_argument('--out',type=Path,required=True)
P.add_argument('--overlay-only',action='store_true',help='Skip creation of the large manual ZIP; verify all inputs and overlay.')
X=P.parse_args();O=X.out.resolve();REPO=X.repo.resolve();N=REPO/'Localization/Names-Revision';STOCK=X.stock.resolve();old=X.previous.resolve();current=X.current.resolve()
assert not O.exists() and not O.is_relative_to(STOCK) and not O.is_relative_to(REPO) and not old.is_relative_to(O) and not current.is_relative_to(O)
O.mkdir(parents=True)
title_src=Path(__file__).parent/'Approved-HD-DDS';shutil.copytree(title_src,O/'titles-dds')
title_hashes=json.loads((Path(__file__).parent/'title-sha256.json').read_text('utf8'))
for name,expected in title_hashes.items():assert hashlib.sha256((O/'titles-dds'/name).read_bytes()).hexdigest()==expected
sys.path.insert(0,str(N));from par_reader import paris
from build_text_candidate import append_par,G
sys.path.insert(0,str(REPO/'Tools'));from block_delta import build_delta,rebuild
H=lambda b:hashlib.sha256(b).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verify_bytes(b,t,k='translated'):assert H(b)==t[k] and (k=='stock' or len(b)==t['size']),t['path']
old_manifest=json.loads((N/'manifest-before.json').read_text('utf8'));m=json.loads((Path(__file__).parent/'manifest-default-1.2.json').read_text('utf8'));oldm={t['path']:t for t in old_manifest['targets']}
sa={i['path']:i for i in json.loads((N/'static-audit.json').read_text('utf8'))['assets']}
targets_forward=[t for t in old_manifest['targets'] if sa[t['path']]['before']!=sa[t['path']]['after']]
with zipfile.ZipFile(old) as z:
 for t in targets_forward:
  b=z.read(t['path']);verify_bytes(b,t);dest=O/'old-text'/t['path'];dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
in_manifest=O/'forward-input-manifest.json';in_manifest.write_text(json.dumps(dict(old_manifest,targets=targets_forward),indent=2),'utf8')
subprocess.run([sys.executable,'-B','-X','utf8',str(N/'build_text_candidate.py'),'--game',str(O/'old-text'),'--manifest',str(in_manifest),'--out',str(O/'forward')],check=True)
fa=json.loads((O/'forward/text-candidate-audit.json').read_text('utf8'))
assert len(fa['changed_contexts'])==5641 and not fa['blocked']
assert len(fa['assets'])==8
for a in fa['assets']:
 assert a['before']==sa[a['path']]['before'] and a['after']==sa[a['path']]['after']
 assert sha(O/'forward/staged'/a['path'])==a['after']
alt=json.loads(json.dumps(m));alt['version']='1.3'
targets={t['path']:t for t in m['targets']};ats={t['path']:t for t in alt['targets']}
kt=json.loads((REPO/'Runtime/Karaoke/Assets/text-deltas.json').read_text('utf8'));st=json.loads((N/'Final-Titles/subtitle-correction.json').read_text('utf8'));hd=json.loads((N/'Brush-Alphabet/audit.json').read_text('utf8'))
def patch_equal(oldbytes,t):
 q=bytearray(oldbytes)
 for rr in t['ranges']:
  off=rr['offset'];oldb=bytes.fromhex(rr['old']);newb=bytes.fromhex(rr['new'])
  assert len(oldb)==len(newb) and q[off:off+len(oldb)]==oldb,(rr,off)
  q[off:off+len(newb)]=newb
 return bytes(q)
def sub_fix(b):
 a={e.name:e for e in paris(b)};e=a[st['entry']];s=e.decoded(b).decode('utf-16')
 assert s.count(st['old'])==1
 return append_par(b,{e.name:s.replace(st['old'],st['new'],1).encode('utf-16')})
def par_diff(before,after):
 a={e.name:e for e in paris(before)};b={e.name:e for e in paris(after)};assert a.keys()==b.keys()
 # Avoid decompression unless definite changed raw member. For equal raw bytes, exact logical bytes are already equal.
 return {k for k in a if a[k].flags!=b[k].flags or a[k].raw(before)!=b[k].raw(after)}
changed={};reports=[]
with zipfile.ZipFile(old) as z,zipfile.ZipFile(current) as cur:
 assert cur.namelist()==list(targets) and set(z.namelist())==set(oldm)
 # Exactly 8 affected text resources, with exact forward replay proving name-only changes.
 for a in fa['assets']:
  rel=a['path'];orig=z.read(rel);now=cur.read(rel);ref=(O/'forward/staged'/rel).read_bytes()
  verify_bytes(orig,oldm[rel]);verify_bytes(now,targets[rel]);assert H(ref)==sa[rel]['after']
  if rel in kt:
   t=kt[rel];assert H(ref)==t['before'] and H(now)==t['after'];assert patch_equal(ref,t)==now
   b=patch_equal(orig,t)
   if rel.endswith('.par'):
    assert par_diff(orig,b)=={'wdr_en/msg/uid01630085.msg'} and par_diff(ref,now)=={'wdr_en/msg/uid01630085.msg'}
    ao={x.name:x for x in paris(b)};an={x.name:x for x in paris(now)};nm='wdr_en/msg/uid01630085.msg'
    assert ao[nm].decoded(b)==an[nm].decoded(now)
   note='Exact forward name replay and karaoke patch re-applied, byte-verified'
  elif rel=='data/auth/subtitle.par':
   assert sub_fix(ref)==now
   b=sub_fix(orig)
   assert par_diff(orig,b)=={st['entry']}
   oldlines={x.name:x for x in paris(b)}[st['entry']].decoded(b).decode('utf-16')
   assert st['new'] in oldlines and st['old'] not in oldlines
   note='Exact forward name replay and subsequent subtitle correction preserved'
  else:
   assert ref==now
   b=orig
   note='Exact forward name replay equals current resource; historic Polivanov bytes preserved'
  changed[rel]=b;reports.append({'path':rel,'mode':note,'sha256':H(b),'size':len(b)})
  print('TEXT PASS',rel,flush=True)
 # All five title textures are same 2048x512 BC3. Keep every other byte in current effect archive.
 rel='data/effect.par';before=cur.read(rel);verify_bytes(before,targets[rel]);assert H(before)==hd['effect_after']
 entries={e.name:e for e in paris(before)};eff=bytearray(before);titles=[]
 for k,h in hd['changed_members'].items():
  e=entries[k];raw=e.decoded(before);assert not e.flags and e.length==1048704 and H(raw)==h
  fp=O/'titles-dds'/Path(k).name;dds=fp.read_bytes();assert len(dds)==len(raw) and dds[:128]==raw[:128],(k,'DDS header mismatch')
  oldpng=Image.open(io.BytesIO(raw)).convert('RGBA');newpng=Image.open(io.BytesIO(dds)).convert('RGBA');target=Image.open(Path(__file__).parent/'Approved-HD-PNG'/(fp.stem+'.png')).convert('RGBA')
  assert oldpng.size==newpng.size==target.size==(2048,512)
  alpha=newpng.getchannel('A');bb=alpha.point(lambda x:255 if x>32 else 0).getbbox()
  assert bb and bb[0]>=4 and bb[2]<=2044 and bb[1]>=1 and bb[3]<=511,(k,bb)
  err=ImageStat.Stat(ImageChops.difference(newpng,target)).mean
  assert max(err)<5,(k,err)
  eff[e.offset:e.offset+e.length]=dds
  titles.append({'member':k,'size':len(dds),'sha256':H(dds),'alpha_bbox':bb,'mean_channel_error':err})
 b=bytes(eff);assert par_diff(before,b)==set(hd['changed_members']);assert paris(before)==paris(b)
 # Prove exact byte preservation outside five active ranges, including all inactive data.
 offsets=sorted((entries[k].offset,entries[k].offset+entries[k].length) for k in hd['changed_members'])
 prev=0
 for a,e in offsets:assert before[prev:a]==b[prev:a];prev=e
 assert before[prev:]==b[prev:]
 changed[rel]=b;reports.append({'path':rel,'mode':'Five HD active DDS replacements only; other bytes identical','sha256':H(b),'size':len(b),'titles':titles,'unchanged_members':len(entries)-5})
 print('GRAPHICS PASS: 5 changed members /',len(entries)-5,'preserved',flush=True)
 from clean_names import clean
 cleanup=clean(changed,reports)
 (O/'PROPER_NAME_CLEANUP.json').write_text(json.dumps(cleanup,ensure_ascii=False,indent=2),'utf8')
 # For every unchanged resource, verify exact current manifest and keep bytes via original archive.
 assert len(changed)==9
 from regional_graphics import add_regional
 add_regional(cur,changed,reports)
 assert len(changed)==11
 for rel,t in targets.items():
  if rel in changed:
   b=changed[rel];p=O/'stage'/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);assert sha(p)==H(b)
   ats[rel]['translated']=H(b);ats[rel]['size']=len(b)
  else:
   with cur.open(rel) as f:assert hashlib.file_digest(f,'sha256').hexdigest()==t['translated']
   assert cur.getinfo(rel).file_size==t['size'];assert ats[rel]==t
 assert [t['path'] for t in m['targets']]==[t['path'] for t in alt['targets']]
 assert all(t['stock']==ats[t['path']]['stock'] for t in m['targets']) and alt['gameExeSha']==m['gameExeSha']
 # Compact installer overlay: verified stock hashes and reconstructed candidate hashes.
 (O/'manifest-alt.json').write_text(json.dumps(alt,ensure_ascii=False,indent=2)+'\n','utf8')
 (O/'changed-resources.json').write_text(json.dumps(list(changed),indent=2)+'\n','utf8')
 overlay=O/'polivanov-overlay.zip'; assert not overlay.exists()
 delta_reports=[];tmp=O/'overlay-work';tmp.mkdir()
 with zipfile.ZipFile(overlay,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as f:
  for rel,b in changed.items():
   t=ats[rel];stock=STOCK/rel;new=O/'stage'/rel
   assert sha(stock)==t['stock'],rel
   patch=tmp/(Path(rel).name+'.delta');block=2048 if len(b)>=20*1024*1024 else 512 if len(b)>=1024*1024 else 128
   reused=build_delta(stock,new,patch,block)
   rec=tmp/(Path(rel).name+'.recovered')
   with patch.open('rb') as g:rebuild(stock,g,rec,t['size'])
   assert sha(rec)==t['translated'] and rec.stat().st_size==t['size']
   zi=zipfile.ZipInfo(rel+'.delta',date_time=(2027,1,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED
   f.writestr(zi,patch.read_bytes(),compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
   delta_reports.append({'path':rel,'reused':reused,'delta_bytes':patch.stat().st_size,'reconstructed_sha256':sha(rec)})
   print('OVERLAY REBUILD PASS',rel,flush=True)
 with zipfile.ZipFile(overlay) as f:assert set(f.namelist())=={rel+'.delta' for rel in changed} and f.testzip() is None
 dec=str.maketrans({v:k for k,v in G.items()})
 def human(s):return s.translate(dec)
 from collections import Counter
 name_counts=Counter()
 # Existing report before/after fields are already decoded human text; select exact name cases without exporting dialogue spoilers.
 for e in fa['occurrences']:name_counts[(e['before'],e['after'])]+=e['count']
 countlist=[{'polivanov':k[0],'default':k[1],'count':v} for k,v in name_counts.items()]
 report={'status':'ALT_STATIC_PASS_OVERLAY_VERIFIED_NATIVE_PENDING','manifest_sha256':sha(O/'manifest-alt.json'),'current_manual_sha256':sha(current),'old_payload_sha256':sha(old),'changed':reports,'untouched':list(t for t in targets if t not in changed),'exact_forward_resources':8,'name_contexts':5641,'additional_proper_name_cleanup':cleanup,'blocked':0,'name_counts':countlist,'overlay':{'bytes':overlay.stat().st_size,'sha256':sha(overlay),'resources':delta_reports}}
 (O/'STATIC_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 print('OVERLAY READY',overlay.stat().st_size,sha(overlay),flush=True)
 if X.overlay_only: sys.exit(0)
 # Full manual archive: preserve default 13 untouched entries exactly.
 out=O/'Yakuza3_RU_Manual_Polivanov_1.3.zip';assert not out.exists()
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED,compresslevel=7) as f:
  for e in cur.infolist():
   if e.filename in changed: b=changed[e.filename]
   else:b=cur.read(e)
   f.writestr(e,b,compress_type=e.compress_type,compresslevel=7 if e.compress_type==zipfile.ZIP_DEFLATED else None)
   assert H(b)==ats[e.filename]['translated']
   print('MANUAL',e.filename,flush=True)
 with zipfile.ZipFile(out) as f:
  assert f.namelist()==cur.namelist() and f.testzip() is None
  for rel,t in ats.items():
   assert f.getinfo(rel).file_size==t['size']
   with f.open(rel) as stream:assert hashlib.file_digest(stream,'sha256').hexdigest()==t['translated']
 report['manual']={'bytes':out.stat().st_size,'sha256':sha(out),'entries':len(ats),'exact_hashes':len(ats)}
 report['status']='ALT_STATIC_PASS_OVERLAY_MANUAL_VERIFIED_NATIVE_PENDING'
 (O/'STATIC_REPORT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
 print('MANUAL READY',out.stat().st_size,sha(out),flush=True)
