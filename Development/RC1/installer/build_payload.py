"""Assemble exact translated resource package; no game exe/save or stock assets."""
from pathlib import Path
import hashlib,json,zipfile,sys
R=Path(__file__).resolve().parents[1];Z=R/'release-inputs';U=R/'inputs-unpacked/R14';B=R/'baseline-R1';I=R/'installer'
H=lambda b:hashlib.sha256(b).hexdigest();r14=json.loads((U/'manifest.json').read_text());audit=json.loads((R/'baseline-build-audit.json').read_text());exp=json.loads((R/'broad-r1/runtime-assets.json').read_text())['files'];
with zipfile.ZipFile(Z/'Yakuza3_Yui_RU_Unified_R1.zip') as z:r1={t['path']:t for t in json.loads(z.read('manifest.json'))['targets']}
# Exact new splash built from already staged runtime R1.
sys.path.insert(0,str(U));from par_reader import paris
import struct
with zipfile.ZipFile(Z/'Yakuza3_Yui_Startup_Background_R2_Candidate.zip') as z:
 t=json.loads(z.read('manifest.json'))['targets'][0];v=t['variants'][0];b=(B/t['path']).read_bytes();assert H(b)==v['before'];row=v['members'][0];e=next(x for x in paris(b) if x.name==row['name']);assert H(e.raw(b))==row['before'];raw=z.read(row['payload']);assert H(raw)==row['after'];out=bytearray(b);size=len(raw);s=len(e.raw(b));
 if size<=s:off=e.offset;out[off:off+s]=raw+bytes(s-size)
 else:off=(len(out)+2047)//2048*2048;out.extend(bytes(off-len(out)));out.extend(raw);out.extend(bytes((-len(out))%2048))
 struct.pack_into('>4I',out,e.record,row['flags'],row['length'],size,off);assert H(out)==v['after'];(I/'splash.after.par').write_bytes(out)

D={'version':'Yui Yakuza 3 RU Release Candidate 1','exe':r14['exe'],'targets':[],'note':'Windows run and 5 stock-copy fixture targets not yet verified; not public release authorization.'}
with zipfile.ZipFile(I/'release-payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=6,allowZip64=True) as z:
 for i,t in enumerate(r14['targets']):
  rel=t['path'];known=set(t['known']+t['preserve']+[t['sha'],exp[rel]]+[x[2] for x in audit['stages'] if x[1]==rel]);stock=t.get('stock_sha') or r1.get(rel,{}).get('guard',{}).get('stock_sha');
  if stock:known.add(stock)
  row={'path':rel,'target':exp[rel],'accepted':sorted(known),'allow_absent':bool(t.get('allow_absent')),'steps':[]};source=B/rel
  if source.exists():
   # Guards include exact tested operator assets and known prior patch hashes.
   if rel=='data/2d/first_load_picture_en.par':source=I/'splash.after.par';row['target']=H(source.read_bytes())
   if rel=='data/2d/tex_common_en.par':source=R/'pause-fix/tex_common_en.after.par';row['target']=H(source.read_bytes())
   # Keep user's exact currently installed ini as the candidate; public defaults decided after QA.
   if rel=='YuiRuntime.ini':row['candidate_config']=True
   p=f'payload/{i:02}.full';z.write(source,p);row['steps'].append({'kind':'full','after':row['target'],'payload':p,'payload_sha':row['target'],'size':source.stat().st_size})
  else:
   # Stock copies require exact recognized stock / R14 prior; non-stock copy offset is current output cursor.
   p=f'payload/{i:02}.delta';z.write(U/t['payload'],p);row['steps'].append({'kind':'delta','after':t['sha'],'payload':p,'payload_sha':t['lit_sha'],'size':t['size'],'stock':t['stock_sha'],'ops':t['ops'],'sources':sorted(set(t['known']+[t['stock_sha']])-{None,t['sha']})})
   if rel=='data/2d/picture_en.par':
    nms=['Combined_1_10_R2','Corrections_11_R1','Coliseum_Rules_R1','Caption_Coliseum_R1'];vs=[]
    for name in nms:
     with zipfile.ZipFile(Z/f'Yakuza3_Yui_{name}.zip') as src:
      t2=next(t2 for t2 in json.loads(src.read('manifest.json'))['targets'] if t2['path']==rel);v=t2['variants'][0];entries=[]
      if v['kind']=='member':
       m=v['member'];entries=[{'name':m['name'],'before':m['before'],'after':m['after'],'flags':m['after_flags'],'length':m['after_length'],'old_flags':m['before_flags'],'old_length':m['before_length'],'offset':m['offset'],'payload':v['payload']}]
      else:entries=v['members']
      entries=sorted(entries,key=lambda m:m['name']);members=[]
      for j,m in enumerate(entries):
       raw=src.read(m['payload']);assert H(raw)==m['after'];assert m['flags']==0 and len(raw)==m['length'];pn=f'payload/{i:02}-{len(vs)}-{j:02}.member';z.writestr(pn,raw);members.append({**m,'payload':pn})
      vs.append({'kind':'members','before':v['before'],'source_size':v['source_size'],'members':members,'no_alias_append':v['kind']=='member'})
    for j,v in enumerate(vs):v['after']=vs[j+1]['before'] if j+1<len(vs) else row['target'];row['accepted'].append(v['before']);row['steps'].append(v)
   assert row['steps'][-1]['after']==row['target']
  row['accepted']=sorted(set(row['accepted']));D['targets'].append(row)
 z.writestr('manifest.json',json.dumps(D,ensure_ascii=False,indent=2))
(I/'manifest.json').write_text(json.dumps(D,ensure_ascii=False,indent=2));print('payload',I/'release-payload.zip',(I/'release-payload.zip').stat().st_size);print('manifest',H((I/'manifest.json').read_bytes()))
