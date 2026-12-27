"""Conservative post-editorial reflow of large empty line-end gaps.
Only ordinary WDR text, exact same content and commands; no engine rendering claim.
"""
import json,re,struct,hashlib,collections
from pathlib import Path
import sys
sys.path.insert(0,'b')
from par_reader import paris
from quest import footers
from dialogue_timing_qa import groups, DEC, normalized, getcap
from flow_qa import visible, risk, displayed_lines,normal
from layout_model import canonical,px,pixel_orphan,issue,plan
from dense_layout_model import dense_plan
from gap_audit import audit
P=Path;sha=lambda b:hashlib.sha256(b).hexdigest()
tref=json.load(open('timing-reference.json'));fref=json.load(open('flow-reference.json'))
enc=str.maketrans(json.load(open('b/glyphmap.json')))
refs={(r['scene'],r['offset']):r for r in map(json.loads,P('rows.jsonl').open())}
b=P('side183.par').read_bytes();out=bytearray(b);counts=collections.Counter();changes=[];excluded=[]
before=audit(b);findings={(x['scene'],x['offset']) for x in before['findings'] if x['kind']=='mid_phrase' and x['gap_px_estimate']>=300}
def bad_boundary(line,nextline):
 line=line.rstrip('»”")')
 if line.endswith(('.', '?','!','…',':',';',',')):return False
 w=line.split()[-1].lower().strip('«"(')
 if w in 'в на к с у о из за по и но а что от до не для под над при если словно будто как бы либо или ни два две три четыре пять шесть семь восемь девять десять один одна одно'.split():return True
 # Conservative adjective ending heuristic, used only to reject a newly introduced break.
 if re.search(r'[а-яё]{3,}(?:ую|юю|ая|яя|ое|ее|ого|его|ому|ему|ыми|ими|ый|ий|ой|ых|их)$',w):return True
 if re.match(r'[А-ЯЁ]',nextline) and re.search(r'[А-ЯЁ][а-яё]+$',line):return True
 return False
for e in paris(b):
 if '/msg/' not in e.name:continue
 scene=e.name.split('/')[-1][3:-4];d=e.decoded(b);rows=groups(d);by={r[0]:(r,c) for r,c in rows}
 vb,_,_=footers(d);ps=sorted(set(r[4] for r,c in rows));nextp=dict(zip(ps,ps[1:]+[vb]));o=bytearray(d)
 pointers=collections.Counter(r[4] for r,c in rows);changed={}
 for r,c in rows:
  if (scene,r[0]) not in findings:continue
  t=r[-1].translate(DEC);key=e.name+':'+str(r[0]);nw=dense_plan(t)
  orig=refs[(scene,r[0])]['en']
  counts['candidates']+=1
  if not nw or nw==t or risk(nw) or displayed_lines(nw)>3 or pixel_orphan(nw):
   counts['no_safe_plan']+=1;continue
  a,z=visible(t).split('\n'),visible(nw).split('\n')
  if not (len(z)<len(a) or (len(z)==len(a) and min(map(px,z[:-1]))>=min(map(px,a[:-1]))+120)):
   counts['no_material_improvement']+=1;continue
  # Do not introduce a new mid-phrase break after a short function word, adjective or numeral.
  old_bad={(aa.split()[-1],bb.split()[0]) for aa,bb in zip(a,a[1:]) if aa.split() and bb.split() and bad_boundary(aa,bb)}
  if any(aa.split() and bb.split() and bad_boundary(aa,bb) and (aa.split()[-1],bb.split()[0]) not in old_bad for aa,bb in zip(z,z[1:])):
   counts['semantic_boundary_guard']+=1;continue
  if not normal(t,c,orig) or key in fref.get('excluded_details',{}) or key in fref.get('orphan_excluded',{}):
   counts['special']+=1;continue
  if pointers[r[4]]!=1 or e.flags&0x80000000:
   counts['shared_or_compressed']+=1;continue
  mode=tref['mode_overrides'].get(key,'all_sign');pre=normalized(t,mode);post=normalized(nw,mode)
  if len(pre)!=len(post) or canonical(pre)!=canonical(post) or getcap(c)!=len(post):
   counts['reveal_guard']+=1;continue
  # Existing global verify must remain green.
  legacy=plan(nw)
  if legacy is None or issue(nw,legacy):
   counts['existing_layout_guard']+=1;continue
  raw=nw.translate(enc).encode();end=nextp[r[4]]
  if len(raw)+1>end-r[4] or any(d[r[4]+r[1]+1:end]):
   counts['allocation_guard']+=1;continue
  o[r[4]:end]=raw+bytes(end-r[4]-len(raw));struct.pack_into('>H',o,r[0],len(raw));changed[r[0]]=nw
  changes.append({'scene':scene,'offset':r[0],'before':t,'after':nw,'reason':'large_gap_dense_reflow'})
  counts['fixed']+=1
 if changed:
  assert footers(o)==footers(d)
  ng={r[0]:(r,c) for r,c in groups(o)}
  for r,c in rows:
   rr,cc=ng[r[0]];assert cc==c
   if r[0] not in changed:assert rr==r
   else:
    assert rr[0]==r[0] and rr[2:6]==r[2:6] and rr[-1].translate(DEC)==changed[r[0]]
    assert canonical(rr[-1].translate(DEC))==canonical(r[-1].translate(DEC))
  assert len(o)==len(d) and e.raw(b)==d
  out[e.offset:e.offset+e.length]=o;counts['members_changed']+=1
after=audit(out)
report={'status':'MODEL_ONLY','counts':dict(counts),'before_counts':before['counts'],'after_counts':after['counts'],'changes':changes,'base':sha(b),'fixed':sha(out),'runtime':'NOT TESTED','all_commands_unchanged':True,'meaningful_text_unchanged':True}
P('dense-layout-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));P('gap-after.json').write_text(json.dumps(after,ensure_ascii=False,indent=2))
P('candidate.par').write_bytes(out)
print(json.dumps({k:v for k,v in report.items() if k!='changes'},ensure_ascii=False))
print(json.dumps(changes[:12],ensure_ascii=False))
