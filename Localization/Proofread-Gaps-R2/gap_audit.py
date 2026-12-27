"""Static estimates of prematurely wrapped ordinary WDR dialogue.
Separates avoidable large line-end gaps from punctuation/intentional breaks.
Does not interpret special screens as ordinary dialogue; no actual game render.
"""
import json,re,sys,collections
from pathlib import Path
sys.path.insert(0,'b')
from par_reader import paris
from dialogue_timing_qa import groups, DEC
from flow_qa import visible, normal
from layout_model import px
P=Path
refs={(r['scene'],r['offset']):r for r in map(json.loads,P('rows.jsonl').open())}
def audit(blob):
 counts=collections.Counter(); findings=[]
 for e in paris(blob):
  if '/msg/' not in e.name: continue
  scene=e.name.split('/')[-1][3:-4]
  for row,cmds in groups(e.decoded(blob)):
   if not row[-1]: continue
   counts['rows']+=1
   t=row[-1].translate(DEC)
   original=refs.get((scene,row[0]),{}).get('en','')
   v=visible(t)
   if '\n' not in v: continue
   counts['authored_break_rows']+=1
   if not original or not normal(t,cmds,original) or '\n\n' in v or any(x in t for x in ('⑬','⑮','♪','<Action:','<Sign')):
    counts['special_or_uncalibrated']+=1; continue
   lines=v.split('\n')
   for i,(a,b) in enumerate(zip(lines,lines[1:])):
    if not a.strip() or not b.strip(): continue
    w=px(a); nxt=b.split()[0]; gap=960-w
    if gap<200 or px(a+' '+nxt)>960: continue
    # Keep deliberate stops after a sentence, a hesitation or a colon introducing a list.
    kind='sentence_boundary' if re.search(r'[.!?…:;][»”")]*$',a) else 'clause_boundary' if a.endswith(',') else 'mid_phrase'
    counts[kind]+=1
    findings.append({'scene':scene,'offset':row[0],'line':i,'kind':kind,'gap_px_estimate':gap,'line_px_estimate':w,'next_word':nxt,'text':t,'source':original})
   # Internal repeated spaces are listed independently: can be authored for alignment.
   if re.search(r'(?<=\S)[ \u3000]{2,}(?=\S)',v):
    counts['internal_multiple_spaces']+=1
    findings.append({'scene':scene,'offset':row[0],'kind':'internal_multiple_spaces','text':t,'source':original})
 return {'status':'ESTIMATE_ONLY','counts':dict(counts),'findings':findings,'runtime':'NOT TESTED','budget_px':960,'minimum_gap_px':200}
if __name__=='__main__':
 report=audit(P(sys.argv[1]).read_bytes());P(sys.argv[2]).write_text(json.dumps(report,ensure_ascii=False,indent=2));print(report['counts'])
