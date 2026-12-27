import sys,json,hashlib,shutil,re
from pathlib import Path
sys.path.insert(0,'b')
from par_reader import paris
sha=lambda b:hashlib.sha256(b).hexdigest()
prior,chapter=sys.argv[1:3]
r=Path(chapter);r.mkdir(exist_ok=True)
base=Path('current.par').read_bytes();fixed=Path('candidate.par').read_bytes()
t=json.loads(Path(prior,'plan.json').read_text())['targets'][0]
def restore_ver(ver):
 old=bytearray(base)
 assert sha(old)==t['sha']['base']
 for p in t['patches']:
  o=p['offset'];n=p['size'];a,z=[Path(prior,p['variants'][k]['file']).read_bytes() for k in ('base',ver)];assert old[o:o+n]==a;old[o:o+n]=z
 assert sha(old)==t['sha'][ver];return bytes(old)
versions={prior if k=='fixed' else k:restore_ver(k) for k in t['sha']}
versions['fixed']=fixed
es={e.name:e for e in paris(base)};assert es=={e.name:e for e in paris(fixed)}
p=[]
for i,(k,e) in enumerate(es.items()):
 vals={v:e.raw(b) for v,b in versions.items()}
 if len(set(vals.values()))==1:continue
 q={'offset':e.offset,'size':len(vals['base']),'variants':{}}
 for ver,v in vals.items():
  name=f'{i:04d}-{ver}.bin';(r/name).write_bytes(v);q['variants'][ver]={'file':name,'sha':sha(v)}
 p.append(q)
stprior=json.loads(Path(prior,'plan.json').read_text())['targets'][1]
sv={}
for k,h in stprior['sha'].items():
 k2=prior if k=='fixed' else k
 n='current' if k=='base' else k2
 payload=Path('subs',n+'.par').read_bytes()
 assert sha(payload)==h,(k,h)
 sv[k2]=payload
sf=Path('subs/candidate.par').read_bytes();sv['fixed']=sf;sb=sv['base'];(r/'subtitle.payload').write_bytes(sf)
for n in ('safe.py','par.py','par_reader.py','quest.py','glyphmap.json','dialogue_timing_qa.py','flow_qa.py','phrase_boundaries.py'):
 shutil.copyfile(Path('b',n),r/n)
refs=('timing-reference.json','flow-reference.json','qa-report.json','apply-results.json',f'reviewed-{chapter}.json','edits.tsv')
for n in refs:shutil.copyfile(n,r/n)
shutil.copyfile('subs/review-report.json',r/'subtitle-review.json')
st={e.name:sha(repr([l.split('\t',2)[:2] for l in e.decoded(sb).decode('utf-16').splitlines()]).encode()) for e in paris(sb)}
count=sum(x['before']!=x['after'] for x in json.load(open('apply-results.json'))['applied'])
plan={'exe':'8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b','targets':[{'path':'data/wdr_par_en/wdr.par','sha':{k:sha(v) for k,v in versions.items()},'patches':p,'members':{k:sha(e.raw(fixed)) for k,e in es.items()}},{'path':'data/auth/subtitle.par','sha':{k:sha(v) for k,v in sv.items()},'payload':'subtitle.payload','members':{e.name:sha(e.decoded(sf)) for e in paris(sf)},'timing':st}],'refs':{n:sha((r/n).read_bytes()) for n in refs+('subtitle-review.json',)},'changed_text_rows':count}
raw=json.dumps(plan,ensure_ascii=False,indent=2).encode();(r/'plan.json').write_bytes(raw)
s=Path(prior,'switch.py').read_text()
s=re.sub(r"variant=next\(k for k in .*? if t\['sha'\]\[k\]==h\)", "variant=next(k for k in reversed(t['sha']) if t['sha'][k]==h)",s)
s=re.sub(r"установлена вычитка (?:глав|до) [^\"]+",f"установлена вычитка до {chapter[2:]} главы",s)
s=re.sub(r"PLAN_SHA='[0-9a-f]+'",f"PLAN_SHA='{sha(raw)}'",s)
(r/'switch.py').write_text(s)
name=f'Install-Yui-Yakuza3-Proofread-{chapter.capitalize()}.ps1'
s=next(Path(prior).glob('Install-Yui-Yakuza3-Proofread-*.ps1')).read_text(encoding='utf-8-sig').replace(prior.capitalize(),chapter.capitalize())
s=re.sub(r'Chapter \w+ proofread',f'Chapter {chapter[2:]} proofread',s)
(r/name).write_text(s,encoding='utf-8-sig')
print('plan',sha(raw),'wdr',sha(fixed),'sub',sha(sf),'changed',count)
# prior exact WDR fixture
Path(prior+'.par').write_bytes(versions[prior])
