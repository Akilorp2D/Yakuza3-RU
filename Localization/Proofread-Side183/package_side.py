'''Package one exact revision of proofread WDR, preserving all other files.'''
from pathlib import Path
import json, hashlib, shutil,re,sys
sys.path.insert(0,'b')
from par_reader import paris
P=Path;sha=lambda b:hashlib.sha256(b).hexdigest()
prior,chapter=sys.argv[1:3];r=P(chapter);r.mkdir(exist_ok=True)
pp=json.load(open(P(prior,'plan.json')));t=pp['targets'][0]
# Reconstruct prior target from immutable original or known exact prior.
if prior=='layout':
    b=bytearray(P('current.par').read_bytes());assert sha(b)==t['sha']['base']
    for q in t['patches']:
        a,z=[P(prior,q['variants'][k]['file']).read_bytes() for k in ('base','fixed')]
        o=q['offset'];n=q['size'];assert bytes(b[o:o+n])==a;b[o:o+n]=z
    b=bytes(b)
else:b=P(prior+'.par').read_bytes()
assert sha(b)==t['sha']['fixed'];P(prior+'.par').write_bytes(b)
f=P('candidate.par').read_bytes();es={e.name:e for e in paris(b)};assert es=={e.name:e for e in paris(f)}
patches=[]
for i,e in enumerate(es.values()):
    a,z=e.raw(b),e.raw(f)
    if a==z:continue
    q={'offset':e.offset,'size':len(a),'variants':{}}
    for v,z2 in [('base',a),('fixed',z)]:
        n=f'{i:04d}-{v}.bin';(r/n).write_bytes(z2);q['variants'][v]={'file':n,'sha':sha(z2)}
    patches.append(q)
for n in ('safe.py','par_reader.py','par.py','quest.py','glyphmap.json','dialogue_timing_qa.py','flow_qa.py','phrase_boundaries.py'):
    shutil.copyfile(P('b',n),r/n)
refs=('timing-reference.json','flow-reference.json','qa-report.json','layout-review.json','layout_model.py','layout_verify.py',f'reviewed-{chapter}.json','apply-results.json','edits.tsv')
if P('pixel-width-report.json').exists():refs+=('pixel_width_audit.py','pixel-width-report.json')
if P('color-repair-report.json').exists():refs+=('color_anchor_audit.py','color_repair.py','color-repair-report.json','color-anchor-report.json')
for n in refs:shutil.copyfile(n,r/n)
plan={'exe':pp['exe'],'targets':[{'path':t['path'],'sha':{'base':sha(b),'fixed':sha(f)},'patches':patches,'members':{k:sha(e.raw(f)) for k,e in es.items()}}],'refs':{n:sha((r/n).read_bytes()) for n in refs}}
raw=json.dumps(plan,ensure_ascii=False,indent=2).encode();(r/'plan.json').write_bytes(raw)
s=P(prior,'switch.py').read_text();s=re.sub(r"PLAN_SHA='[0-9a-f]+'",f"PLAN_SHA='{sha(raw)}'",s)
s=s.replace('установлены вычитка 12 глав и исправленные переносы','установлена вычитка побочных историй')
if "from color_repair import verify as color_verify" not in s:
    s=s.replace("from layout_verify import verify_layout","from layout_verify import verify_layout\nif (Path(__file__).parent/'color-repair-report.json').exists():\n from color_repair import verify as color_verify")
    s=s.replace("  v=verify_layout(b);","  if (ROOT/'color-repair-report.json').exists():\n   cr=json.loads((ROOT/'color-repair-report.json').read_text(encoding='utf-8'));print('Цветовые позиции:',color_verify(b,cr),'PASS; экран NOT TESTED',flush=True)\n  v=verify_layout(b);")
(r/'switch.py').write_text(s)
s=P('layout','Install-Yui-Yakuza3-Proofread-Layout.ps1').read_text(encoding='utf-8-sig').replace('Proofread-Layout-Backup',f'Proofread-{chapter.capitalize()}-Backup').replace('Dialogue layout stopped','Side story editorial patch stopped')
(r/f'Install-Yui-Yakuza3-Proofread-{chapter.capitalize()}.ps1').write_text(s,encoding='utf-8-sig')
print('plan',sha(raw),'base',sha(b),'fixed',sha(f),'members',len(patches))
