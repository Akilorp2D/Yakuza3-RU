import json, hashlib, collections
from pathlib import Path
from par_reader import paris
from dialogue_timing_qa import groups, DEC
from layout_model import canonical,plan,issue,pixel_orphan
ROOT=Path(__file__).parent
def verify_layout(wdr,report=None):
    if report is None:report=json.loads((ROOT/'layout-review.json').read_text(encoding='utf-8'))
    exempt={(x[0],x[1]) for x in report['excluded']+report['oversize']}
    changes={(x['scene'],x['offset']):x for x in report['changes']}
    seen=set();counts=collections.Counter();problems=[]
    for e in paris(wdr):
        if '/msg/' not in e.name:continue
        scene=e.name.split('/')[-1][3:-4]
        for r,c in groups(e.decoded(wdr)):
            if not r[-1]:continue
            counts['scenario_rows']+=1
            key=(scene,r[0]);t=r[-1].translate(DEC)
            if key in changes:
                seen.add(key);x=changes[key]
                if t!=x['after'] or canonical(t)!=canonical(x['before']):problems.append((key,'correction mismatch'))
            if '\n' not in t and '\r' not in t:
                if not pixel_orphan(t):continue
            else:counts['authored_break']+=1
            if key in exempt:counts['special']+=1;continue
            new=plan(t)
            if new is None:problems.append((key,'no feasible three-line model'))
            elif issue(t,new):problems.append((key,issue(t,new)))
    if seen!=set(changes):problems.append(('coverage',len(seen),len(changes)))
    if counts['scenario_rows']!=report['counts']['scenario_rows']:problems.append(('scenario count',counts['scenario_rows']))
    counts['fixed_checked']=len(seen)
    return {'status':'MODEL_PASS' if not problems else 'FAIL','counts':dict(counts),'problems':problems,'runtime':'NOT TESTED'}
if __name__=='__main__':
    import sys
    p=Path(sys.argv[1]);r=verify_layout(p.read_bytes());print(r);raise SystemExit(0 if r['status']=='MODEL_PASS' else 1)
