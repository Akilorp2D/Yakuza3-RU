from pathlib import Path
import zipfile,json,hashlib
D=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
fix=json.loads((D/'fix-audit.json').read_text())
with zipfile.ZipFile(D/'payload.zip') as src,zipfile.ZipFile(D/'release-payload.zip','w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 m=json.loads(src.read('manifest.json'));m['version']='Yui Yakuza 3 RU Release Candidate 2'
 m['note']='RC1.2 visual QA: five skill names and one timing label corrected. RC2 actual render NOT TESTED.'
 changed={}
 for t in m['targets']:
  x=next((x for x in fix if x['path']==t['path']),None)
  if not x:continue
  assert t['target']==x['before'] and len(t['steps'])==1 and t['steps'][0]['kind']=='full'
  f=D/(Path(x['path']).name+'.after');b=f.read_bytes();assert H(b)==x['after'];t['accepted']=sorted(set(t['accepted']+[t['target']]));t['target']=x['after']
  st=t['steps'][0];st.update(after=t['target'],payload_sha=t['target'],size=len(b));changed[st['payload']]=b
 assert len(changed)==2
 for i in src.infolist():
  if i.filename=='manifest.json':continue
  b=changed.get(i.filename)
  z.writestr(i.filename,b if b is not None else src.read(i.filename))
 z.writestr('manifest.json',json.dumps(m,ensure_ascii=False,indent=2))
(D/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2))
with zipfile.ZipFile(D/'release-payload.zip') as z:
 assert z.testzip() is None
 for t in m['targets']:
  for step in t['steps']:
   if step['kind'] in ('full','delta'):assert H(z.read(step['payload']))==step['payload_sha']
print('RC2 payload',H((D/'release-payload.zip').read_bytes()))
