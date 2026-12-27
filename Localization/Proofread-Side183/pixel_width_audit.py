"""Conservative model calibrated to a real 1920x1080 gameplay frame.
Not an engine renderer. Punctuation/Latin/icons outside calibration get upper bounds.
Reports candidates, never edits game files.
"""
import json,re,hashlib,collections,sys
from pathlib import Path
from par_reader import paris
from dialogue_timing_qa import groups, DEC
from flow_qa import visible,normal
LIMIT=960
def width(s):
 return sum(15 if c==' ' else 9 if c in '.,' else 42 if c in '⑬⑮♪' else 21 for c in s)
def wrapped(line,budget):
 out=[];cur=''
 for word in line.split():
  next=(cur+' '+word).lstrip()
  if cur and width(next)>budget:out.append(cur);cur=word
  else:cur=next
 if cur:out.append(cur)
 return out or ['']
def audit(b):
 counts=collections.Counter(); examples={}; candidates=[];orphans=[]
 for e in paris(b):
  if '/msg/' not in e.name:continue
  scene=e.name.split('/')[-1][3:-4]
  for r,c in groups(e.decoded(b)):
   if not r[-1]:continue
   t=r[-1].translate(DEC);v=visible(t);counts['text_rows']+=1
   lines=v.split('\n');ws=[width(x) for x in lines]
   if not normal(t,c,t) or any(x in t for x in ('⑬','⑮','<Action:')):
    counts['special_or_uncalibrated']+=1;continue
   if len(lines)>1:counts['explicit_break_rows']+=1
   # Count line widths as upper bound, not overflow: engine can itself wrap.
   if any(w>LIMIT for w in ws):
    counts['over_budget_segments']+=1
    if len(examples.setdefault('over_budget_segments',[]))<20:examples['over_budget_segments'].append([scene,r[0],ws,v])
   scenarios=[sum([wrapped(x,b) for x in lines],[]) for b in (960,1000)]
   if all(len(x)>3 for x in scenarios):
    counts['estimated_overflow_both']+=1
    if len(examples.setdefault('estimated_overflow_both',[]))<20:examples['estimated_overflow_both'].append([scene,r[0],scenarios,v])
   if all(len(x)>1 and len(x[-1].split())==1 for x in scenarios):
    counts['estimated_orphan_both']+=1
    orphans.append([scene,r[0],scenarios,v])
    if len(examples.setdefault('estimated_orphan_both',[]))<20:examples['estimated_orphan_both'].append([scene,r[0],scenarios,v])
   for i in range(len(lines)-1):
    a,z=lines[i:i+2]
    if not z.strip() or not a.strip():continue
    # Deliberate sentence/clause breaks, lists and blank lines are not a defect.
    if a.rstrip('»”"').endswith(('.', '?','!','…',':',';')):continue
    if len(a.split())<3 or len(z.split())<3 or ws[i]<LIMIT*.57:
     if width(a+' '+z)<=LIMIT and len(a+' '+z)<=47:
      counts['merge_candidate']+=1;candidates.append([scene,r[0],i,ws,v])
      break
 return {'status':'ESTIMATE_ONLY','calibration':{'screen':'1920x1080','frame':'Yakuza3_KXltkNUwZi.jpg','sha256':'99e1519e267b25b434fe5a57e1faf93c84967e82fba9a0d3a5270b2c3477fca5','origin_x':458,'observed_ink_width':[810,334,220],'estimated_advance':[816,345,228],'cyrillic_px':21,'space_px':15,'comma_period_px':9,'conservative_segment_budget_px':LIMIT,'actual_engine_break_limit':'NOT VERIFIED'},'counts':dict(counts),'examples':examples,'merge_candidates':candidates,'orphan_candidates':orphans,'runtime':'NOT TESTED'}
if __name__=='__main__':
 result=audit(Path(sys.argv[1]).read_bytes());Path(sys.argv[2]).write_text(json.dumps(result,ensure_ascii=False,indent=2));print(result['counts'])
