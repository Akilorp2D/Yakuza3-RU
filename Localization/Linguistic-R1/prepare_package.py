from pathlib import Path
import json,re,hashlib,shutil,zipfile,sys
P=Path(__file__).parent;R=P.parent/'r6';BASE=R/'base';PK=P/'package'
SHA=lambda b:hashlib.sha256(b).hexdigest()
def load(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
targets={
 'data/wdr_par_en/wdr.par':(R/'wdr-r6.par',P/'wdr-polish.par'),
 'data/bootpar/boot_en.par':(P/'boot_en.par',P/'boot_en.par.polish'),
 'data/pausepar/pause_en.par':(P/'pause_en.par',P/'pause_en.par.polish'),
 'data/db.ogre3/en/msg.bin':(P/'msg.bin',P/'msg.bin.polish'),
 'data/db.ogre3/en/msg_replacer.bin':(P/'msg_replacer.bin',P/'msg_replacer.bin.polish'),
 'data/scenario_en/mail.bin':(P/'mail.bin',P/'mail.bin.polish')}
# Copy R6 verifier dependencies, retaining new audit files generated in PK.
for f in BASE.iterdir():
 if f.is_file() and not (PK/f.name).exists() and f.name not in ('README-RU.txt','Install-Yui-Yakuza3-RU.ps1','Test-Yui-Yakuza3-RU.ps1','verify_r6.py','verification-plan.json','baseline.json','qa-reference-sha256.json','verify_final.py','unified_patch.py'):
  shutil.copyfile(f,PK/f.name)
plan=load(P/'plan-other.json');oldplan=load(BASE/'verification-plan.json');plan['version']='Yui-Linguistic-R1'
for rel,(a,b) in targets.items():
 assert SHA(a.read_bytes())==oldplan['exact'][rel]['expected'][0],rel
 plan['exact'][rel]={'package':'Linguistic-R1','expected':[SHA(b.read_bytes())]}
write(PK/'verification-plan.json',plan)
b=load(BASE/'baseline.json');b['targets']={k:{'stock_sha':SHA(a.read_bytes()),'stock_size':a.stat().st_size} for k,(a,x) in targets.items()}
write(PK/'baseline.json',b)
s=(BASE/'verify_final.py').read_text();s=re.sub("PLAN_SHA='[a-f0-9]+'","PLAN_SHA='"+SHA((PK/'verification-plan.json').read_bytes())+"'",s);(PK/'verify_final.py').write_text(s)
s=(BASE/'unified_patch.py').read_text().replace('Yakuza3-Yui-RU-Unified-R6','Yakuza3-Yui-Linguistic-R1')
s=re.sub("BASELINE_SHA='[a-f0-9]+'","BASELINE_SHA='"+SHA((PK/'baseline.json').read_bytes())+"'",s)
(PK/'unified_patch.py').write_text(s)
refs=load(BASE/'qa-reference-sha256.json')
for n in list(refs)+['glyph_audit.py']:
 refs[n]=SHA((PK/n).read_bytes())
write(PK/'qa-reference-sha256.json',refs)
s=(BASE/'verify_r6.py').read_text().replace('from verify_common import verify as verify_shared','from verify_common import verify as verify_shared\nfrom glyph_audit import audit as glyph_audit').replace("report['status']='PASS'","report['glyphs']=glyph_audit(g)\n  if report['glyphs']['status']!='PASS':raise ValueError('Найдены неотображаемые знаки')\n  print('Знаки: активные поля проверены, известных дефектов:',len(report['glyphs']['findings']),flush=True)\n  report['status']='PASS'").replace('R6-QA-','Linguistic-QA-').replace('Yakuza3_R6_QA_Result.zip','Yakuza3_Linguistic_QA_Result.zip')
(PK/'verify_linguistic.py').write_text(s)
# Old plan is needed to ensure unaffected 13 files still match R6 exactly,
# and to allow clean rollback/check.
write(PK/'r6-before-plan.json',oldplan)
# Source recovery and editorial audit are packaged separately to keep the runtime installer compact.
print('targets',[(k,SHA(a.read_bytes()),SHA(b.read_bytes())) for k,(a,b) in targets.items()])
