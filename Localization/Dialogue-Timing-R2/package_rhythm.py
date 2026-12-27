from pathlib import Path
import sys,json,hashlib,copy,zipfile,shutil,re
sys.path.insert(0,'base')
from par_reader import paris
from quest import entry_values,cmds
from deep_audit import signature
sha=lambda b:hashlib.sha256(b).hexdigest()
READ=lambda p:json.loads(Path(p).read_text(encoding='utf8'))
B=Path('base');R=Path('release');R.mkdir(exist_ok=True)
for f in B.iterdir():
 if f.is_file() and f.name not in ('manifest.json','manifest.sha256','README-RU.txt'):shutil.copyfile(f,R/f.name)
for f in ['phrase_boundaries.py','rhythm-report.json','rhythm-independent.json']:shutil.copyfile(f,R/f)
shutil.copyfile('timing-reference-r2.json',R/'timing-reference.json')
def save(n,o):(R/n).write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf8')
w=Path('rhythm-wdr.par').read_bytes();c=Path('rhythm-common.par').read_bytes();old=(B/'payload/02.bin').read_bytes();oldc=(B/'payload/01.bin').read_bytes()
after=sha(w);ca=sha(c);before=sha(old);cb=sha(oldc)
ref=READ(R/'timing-reference.json');assert after==ref['wdr_sha'] and ca==ref['common_sha']
S=READ(B/'source-reference.json');known=READ(B/'punctuation-audit.json');known['after']=after
members={e.name:e.decoded(w) for e in paris(w)}
# The independent comparison proved all non-wait commands, text, pointers and event positions identical to R1.
for n,r in S['wdr'].items():
 cs={at:(op,x,y,z) for at,op,x,y,z in cmds(members[n])}
 r['cmd_shape']=signature([[at,op,y,z] for at,(op,x,y,z) in cs.items()])
save('source-reference.json',S);save('punctuation-audit.json',known)
for filename in ('pac-patch.json','encount-patch.json','shop-patch.json'):
 d=READ(B/filename);d['after']=after
 if 'after_size' in d:d['after_size']=len(w)
 for n,h in d['members'].items():
  name='wdr_en/'+('pac/' if filename=='pac-patch.json' else '')+n
  h['after']=sha(members[name])
 save(filename,d)
d=READ(B/'common-patch.json');d['after']=ca
if 'after_size' in d:d['after_size']=len(c)
for e in paris(c):d['members'][e.name]['after']=sha(e.decoded(c))
save('common-patch.json',d)
# Add strict phrase-punctuation check to the runtime-derived static gate.
f=R/'dialogue_timing_qa.py';s=f.read_text()
s=s.replace('from par_reader import paris','from par_reader import paris\nfrom phrase_boundaries import anchors')
s=s.replace('ROOT=Path(__file__).parent','ROOT=Path(__file__).parent\nDEC=str.maketrans({v:k for k,v in json.loads((ROOT/\'glyphmap.json\').read_text(encoding=\'utf8\')).items()})')
s=s.replace('prev=-1;pw=-1','prev=-1;pw=-1;phrase=anchors(t.translate(DEC));phrase_seen=set()')
s=s.replace("    pw=pos","    pw=pos\n    a=next((k for k,ps in phrase.items() if pos in ps),None)\n    if a is None:fail('pause_inside_phrase',key,[at,pos,len(t)])\n    elif a in phrase_seen:fail('repeat_phrase_pause',key,[at,pos,a])\n    else:phrase_seen.add(a);counts['phrase_boundary_waits']+=1")
f.write_text(s)
rel='data/wdr_par_en/wdr.par';cr='data/wdr_par_en/common.par'
base=READ(B/'baseline.json');base['targets']={rel:{'stock_shas':[before],'stock_size':len(old)},cr:{'stock_shas':[cb],'stock_size':len(oldc)}}
plan=READ(B/'verification-plan.json');plan['version']='Yui-RU-Dialogue-Timing-R2'
plan['exact'][rel]={'package':'Dialogue-Timing-R2','expected':[after]};plan['exact'][cr]={'package':'Dialogue-Timing-R2','expected':[ca]}
save('baseline.json',base);save('verification-plan.json',plan)
for n in ('unified_patch.py','verify_final.py'):
 f=R/n;s=f.read_text();s=re.sub("PLAN_SHA='[a-f0-9]+'","PLAN_SHA='"+sha((R/'verification-plan.json').read_bytes())+"'",s)
 if n=='unified_patch.py':s=re.sub("BASELINE_SHA='[a-f0-9]+'","BASELINE_SHA='"+sha((R/'baseline.json').read_bytes())+"'",s).replace('Yakuza3-Yui-Dialogue-Timing-R1','Yakuza3-Yui-Dialogue-Timing-R2')
 f.write_text(s)
f=R/'verify_dialogue.py';s=f.read_text().replace('Dialogue-Timing-QA-','Dialogue-Timing-R2-QA-').replace('Yakuza3_Dialogue_Timing_QA_Result.zip','Yakuza3_Dialogue_Timing_R2_QA_Result.zip');f.write_text(s)
for n in ('Install-Yui-Yakuza3-Dialogue-Timing.ps1','Test-Yui-Yakuza3-Dialogue-Timing.ps1'):
 f=R/n;s=f.read_text(encoding='utf-8-sig').replace('Dialogue-Timing-R1','Dialogue-Timing-R2');f.write_text(s,encoding='utf-8-sig')
refs=READ(B/'qa-reference-sha256.json')
for n in list(refs)+['phrase_boundaries.py','rhythm-report.json','rhythm-independent.json','verify_dialogue.py']:refs[n]=sha((R/n).read_bytes())
save('qa-reference-sha256.json',refs)
(R/'README-RU.txt').write_text("""Yui — Dialogue Timing R2 поверх установленного Dialogue Timing R1.
Исправляет искусственные паузы внутри фраз. Осознанные остановки остаются после знаков препинания и в конце реплики, не на простых переносах строк. Избыточные паузы заменены на нейтральную команду.
57 402 реплики проверены. Перенос 13 060 пауз; отключение 17 348 лишних. 95 508 активных пауз на границах фраз. 137 054 обязательные команды и все остальные не связанные с паузой команды сохранены побайтно относительно R1. Текст, EXE, сохранения и другие 17 игровых файлов не изменены.
Пример: «Такуя у меня.» / «Хочешь его вернуть,» / «приходи одна.» / «В полицию не звони». Удалены остановки после «его» и «приходи». Полное игровое прохождение NOT TESTED.
Закройте игру. -Mode install; -Mode restore возвращает R1. Test-Yui-Yakuza3-Dialogue-Timing.ps1 запускает полный статический тест.
""",encoding='utf8')
from unified_patch import write_payload
out=Path('Yakuza3_Yui_Dialogue_Timing_R2.zip')
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=7) as z:
 targets=[]
 for i,(path,p) in enumerate([(cr,Path('rhythm-common.par')),(rel,Path('rhythm-wdr.par'))],1):
  row=write_payload(z,f'payload/{i:02}.bin',p);row.update(path=path,mode='full',guard={'stock_shas':base['targets'][path]['stock_shas']});targets.append(row)
 m={'version':'Yakuza3-Yui-Dialogue-Timing-R2','exe':base['exe'],'targets':targets}
 raw=json.dumps(m,ensure_ascii=False,indent=2).encode();z.writestr('manifest.json',raw);z.writestr('manifest.sha256',sha(raw)+'\n')
 for f in sorted(R.iterdir()):
  if f.is_file():z.write(f,f.name)
with zipfile.ZipFile(out) as z:assert z.testzip() is None;z.extractall(R)
print(out,sha(out.read_bytes()),out.stat().st_size)
