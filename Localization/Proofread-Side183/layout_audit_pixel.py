"""Conservative reflow of ordinary dialogue: no language or event changes."""
import sys,json,re,struct,hashlib,collections
from pathlib import Path
from functools import lru_cache
sys.path.insert(0,'b')
from par_reader import paris
from quest import footers
from dialogue_timing_qa import groups,DEC, normalized, getcap, TAG, all_rows
from flow_qa import visible,displayed_lines,risk,normal,WIDTH
P=Path;sha=lambda b:hashlib.sha256(b).hexdigest()
tref=json.loads(P('timing-reference.json').read_text()); fref=json.loads(P('flow-reference.json').read_text())
enc=str.maketrans(json.loads(P('b/glyphmap.json').read_text()))
refs={(r['scene'],r['offset']):r for r in map(json.loads,P('rows.jsonl').open())}
from layout_model import canonical,plan,issue,pixel_orphan
b=P('layout-base.par').read_bytes();out=bytearray(b);counts=collections.Counter();changes=[];excluded=[];remaining=[];oversize=[]
for e in paris(b):
    if '/msg/' not in e.name:continue
    scene=e.name.split('/')[-1][3:-4];d=e.decoded(b);rows=groups(d);by={r[0]:(r,c) for r,c in rows}
    vb,_,_=footers(d);ps=sorted(set(r[4] for r,c in rows));nextp=dict(zip(ps,ps[1:]+[vb]));o=bytearray(d)
    pointers=collections.Counter(r[4] for r,c in rows);changed={}
    for r,c in rows:
        if not r[-1]:continue
        counts['scenario_rows']+=1
        t=r[-1].translate(DEC)
        if '\n' not in t and '\r' not in t:
            counts['no_authored_break']+=1
            if not pixel_orphan(t):continue
        else:counts['with_authored_break']+=1
        source=refs.get((scene,r[0]),{}).get('en','')
        key=e.name+':'+str(r[0]);nw=plan(t)
        if nw is None:
            counts['no_feasible_three_lines']+=1;oversize.append([scene,r[0],t,source,'special' if not normal(t,c,source) or key in fref.get('excluded_details',{}) or key in fref.get('orphan_excluded',{}) else 'ordinary']);continue
        reason=issue(t,nw)
        if not reason:continue
        counts['candidates']+=1
        # These are not ordinary text: authored paragraphs, menu choice/action data, multi-page or special flow.
        if (not normal(t,c,source) and not (scene=='00ee0036' and r[0]==1844 and reason=='split_number' and t.count('\n')==nw.count('\n')==source.count('\n')==1)) or '\n\n' in visible(t) or '<Sign' in t or not source or key in fref.get('orphan_excluded',{}) or key in fref.get('excluded_details',{}):
            excluded.append([scene,r[0],reason,'special_or_unclassified',t,nw]);continue
        if pointers[r[4]]!=1 or e.flags&0x80000000:
            remaining.append([scene,r[0],reason,'shared_or_compressed',t,nw]);continue
        mode=tref['mode_overrides'].get(key,'all_sign')
        before=normalized(t,mode);after=normalized(nw,mode)
        if len(before)!=len(after) or canonical(before)!=canonical(after) or getcap(c)!=len(after):
            remaining.append([scene,r[0],reason,'different_reveal_length',t,nw]);continue
        if displayed_lines(nw)>3 or risk(nw):remaining.append([scene,r[0],reason,'flow_risk',t,nw]);continue
        raw=nw.translate(enc).encode();end=nextp[r[4]]
        if len(raw)+1>end-r[4] or any(d[r[4]+r[1]+1:end]):
            remaining.append([scene,r[0],reason,'allocation_or_padding',t,nw]);continue
        o[r[4]:end]=raw+bytes(end-r[4]-len(raw));struct.pack_into('>H',o,r[0],len(raw))
        changed[r[0]]=nw;changes.append({'scene':scene,'offset':r[0],'before':t,'after':nw,'reason':reason})
        counts['fixed_'+reason]+=1
    if changed:
        assert footers(o)==footers(d)
        ng={r[0]:(r,c) for r,c in groups(o)}
        for r,c in rows:
            rr,cc=ng[r[0]];assert cc==c # every command byte identical, including position and duration
            if r[0] not in changed:assert rr==r
            else:
                assert rr[0]==r[0] and rr[2:6]==r[2:6] and rr[-1].translate(DEC)==changed[r[0]]
                assert canonical(rr[-1].translate(DEC))==canonical(r[-1].translate(DEC))
        assert len(o)==len(d) and e.raw(b)==d
        out[e.offset:e.offset+e.length]=o;counts['members_changed']+=1
# Other sources separately, with actual explicit line counts but no generic WDR box assumption.
for n,r,c in all_rows(b,P('common.par').read_bytes(),tref):
    if '/msg/' in n or not r[-1]:continue
    typ='encount' if '/encount/' in n else 'pac' if '/pac/' in n else 'common'
    counts[typ+'_rows_scanned']+=1
    if '\n' in r[-1]:counts[typ+'_authored_break']+=1
    new=plan(r[-1].translate(DEC)) if '\n' in r[-1] else None
    if new and issue(r[-1].translate(DEC),new):counts[typ+'_different_ui_candidates']+=1
P('candidate.par').write_bytes(out)
report={'counts':dict(counts),'changes':changes,'excluded':excluded,'remaining':remaining,'oversize':oversize,'sha':sha(out),'baseline':sha(b),'width_proxy':WIDTH,'runtime':'NOT TESTED','all_commands_unchanged':True,'meaningful_text_unchanged':True}
P('layout-review.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(counts,'excluded',len(excluded),'remaining',len(remaining))
print('samples',json.dumps(changes[:8],ensure_ascii=False))
print('remaining samples',json.dumps(remaining[:5],ensure_ascii=False))
