from pathlib import Path
import json,zipfile,hashlib,copy,tempfile,sys,shutil,re
P=Path(__file__).parent;R=P/'unified-r8';Q=P/'hotfix-r2';OLD=P/'Yakuza3_Yui_RU_Unified_R7.zip';OUT=P/'Yakuza3_Yui_RU_Unified_R8.zip'
def h(p):
 d=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):d.update(b)
 return d.hexdigest()
def bsha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf8'))
def save(p,v):Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2),encoding='utf8')
assert h(OLD)=='bc93c7158dbe218828ffd9b9567dcca64b0bea1b1e66b79f35b30e08d04c5400'
assert h(P/'Yakuza3_Yui_Character_Chart_R2.zip')=='89723d474c8521c8f6faeb950807ce9a178ac265314516562db9baecfd9f834c'
pause=P/'pause-chart-r2.par';after='5447f97ea3e6dda5803a5c40234073570c04c08e3d7925b454a6b36b9534f85b';assert h(pause)==after
rel='data/pausepar/pause_en.par';R.mkdir(exist_ok=True)
with zipfile.ZipFile(OLD) as old:
 m=json.loads(old.read('manifest.json'));assert bsha(old.read('manifest.json'))==old.read('manifest.sha256').decode().strip()
 for name in old.namelist():
  if '/' not in name and name not in ('manifest.json','manifest.sha256'):(R/name).write_bytes(old.read(name))
 base=read(R/'baseline.json');row=next(x for x in m['targets'] if x['path']==rel);assert row['after_sha']=='9600af6d4f8ad2cfb68b777e3c771ae824e64fb41a7a1bb730acc109df916e77'
 guards=sorted(set(row['guard']['stock_shas']+read(Q/'chart-plan.json')['accepted']))
 base['targets'][rel]['stock_shas']=guards;save(R/'baseline.json',base)
 # The exact QA from the operator-tested Chart R2 package.
 for n in ('table-reference.json','chart-plan.json','chart-layout-audit.json','qa-reference-sha256.json'):
  shutil.copyfile(Q/n,R/n)
 plan=read(Q/'verification-plan.json');plan['version']='Yui-RU-Unified-R8';plan['exact'][rel]={'package':'Unified-R8','expected':[after]};save(R/'verification-plan.json',plan)
 assert all(plan['exact'][r['path']]['expected']==[r['after_sha']] for r in m['targets'] if r['path']!=rel)
 for n in ('unified_patch.py','verify_final.py'):
  f=R/n;s=f.read_text();s=re.sub("PLAN_SHA='[a-f0-9]+'","PLAN_SHA='"+h(R/'verification-plan.json')+"'",s)
  if n=='unified_patch.py':s=re.sub("BASELINE_SHA='[a-f0-9]+'","BASELINE_SHA='"+h(R/'baseline.json')+"'",s).replace('Unified-R7','Unified-R8').replace('Unified_R7','Unified_R8').replace('verify_r7.py','verify_r8.py')
  f.write_text(s)
 f=R/'verify_r8.py';f.write_text((R/'verify_r7.py').read_text().replace('R7-QA','R8-QA').replace('R7_QA','R8_QA'))
 for n in ('Install-Yui-Yakuza3-RU.ps1','Test-Yui-Yakuza3-RU.ps1'):
  f=R/n;f.write_text(f.read_text(encoding='utf-8-sig').replace('R7','R8').replace('verify_r7.py','verify_r8.py'),encoding='utf-8-sig')
 (R/'README-RU.txt').write_text("""Yui — Yakuza 3 Remastered RU Unified R8.
R7 + Character Chart R2: все 34 исправленные подписи связей встроены. Остальные 18 игровых ресурсов не менялись.
Единый установщик для чистой совместимой Steam-версии или точных ранее выпущенных сборок, включая R7, Chart R1/R2.
Закройте игру. Install-Yui-Yakuza3-RU.ps1 -Mode check, затем -Mode install.
Test-Yui-Yakuza3-RU.ps1 — проверки установленных файлов, активного текста, сценарных событий, управляющих тегов и графики.
-Mode restore возвращает состояние перед R8, резервная копия находится вне игры.
19 файлов. EXE и сохранения не меняются. Редактура 63 267 текстовых записей из R7 сохранена без изменений.
Файловая и глубокая проверки на ПК пользователя для R7+Chart R2: 1792/1792 PASS. Геометрия всех новых текстовых подписей и прохождение всей игры не подтверждены.
""",encoding='utf8')
 for name,sha in read(R/'qa-reference-sha256.json').items():assert h(R/name)==sha,name
 sys.path.insert(0,str(R))
 from unified_patch import write_payload,reconstruct,file_sha,package_manifest,VERSION,sha,execute_transaction
 n=copy.deepcopy(m);n['version']=VERSION;n['targets']=[]
 n['verification_provenance']={'R8':'Exact R7+Chart-R2 installed by user: 1792/1792 PASS; 1704 indexed rows; 18 unchanged R7 payloads; actual rendering NOT TESTED.'}
 report={'changed':{},'unchanged':{},'runtime':'NOT TESTED','operator_R7_Chart_R2':'PASS 1792/1792; 1704 indexed rows; exact pause SHA '+after}
 with zipfile.ZipFile(OUT,'w',zipfile.ZIP_DEFLATED,compresslevel=5,allowZip64=True) as z:
  for i,r in enumerate(m['targets'],1):
   name=r['payload']
   if r['path']==rel:
    t=write_payload(z,name,pause);t.update(path=rel,guard={'stock_shas':guards},mode='full');assert t['after_sha']==after;n['targets'].append(t);report['changed'][rel]=after
   else:
    hh=hashlib.sha256();size=0
    with old.open(name) as a,z.open(name,'w',force_zip64=True) as b:
     for block in iter(lambda:a.read(1024*1024),b''):hh.update(block);size+=len(block);b.write(block)
    assert hh.hexdigest()==r['literal_sha'] and size==r['literal_size'];n['targets'].append(r);report['unchanged'][r['path']]=r['after_sha']
   print('PACK',i,r['path'],flush=True)
  d=json.dumps(n,ensure_ascii=False,indent=2).encode();z.writestr('manifest.json',d);z.writestr('manifest.sha256',sha(d)+'\n')
  for f in sorted(R.iterdir()):
   if f.is_file():z.write(f,f.name)
print('ZIP CRC...',flush=True)
with zipfile.ZipFile(OUT) as z:
 assert z.testzip() is None
 with tempfile.TemporaryDirectory(dir=P) as td:
  t=Path(td);z.extractall(t);mm,_,_=package_manifest(t);assert mm==n
  for r in mm['targets']:
   if r['path']==rel:
    with z.open(r['payload']) as f:reconstruct(r,None,f)
   else:assert r==next(x for x in m['targets'] if x['path']==r['path'])
   print('VERIFY',r['path'],'PASS',flush=True)
report.update(sha256=h(OUT),size=OUT.stat().st_size,status='PASS',files=len(n['targets']))
save(P/'R8-Packaging-Report.json',report);print('R8',report['sha256'],report['size'],flush=True)
