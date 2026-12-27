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
def canonical(t):return t.replace('\r\n',' ').replace('\r',' ').replace('\n',' ')
def measure(t):return len(visible(t))
def plan(t):
    old=t.replace('\r\n','\n').replace('\r','\n')
    flat=old.replace('\n',' ')
    mask={i for m in TAG.finditer(flat) for i in range(m.start(),m.end())}
    points=[i for i in range(1,len(flat)-1) if flat[i]==' ' and i not in mask and not flat[i-1].isspace() and not flat[i+1].isspace()]
    @lru_cache(None)
    def solve(start,left):
        if left==1:
            w=measure(flat[start:]);return ((WIDTH-w)**2,()) if 0<w<=WIDTH else None
        best=None
        for p in points:
            if p<=start:continue
            line=flat[start:p];w=measure(line)
            if w>WIDTH:break
            tail=solve(p+1,left-1)
            if not tail:continue
            end=visible(line).rstrip('»”"')
            pen=0 if end.endswith(('.','?','!','…')) else 12 if end.endswith((',',':',';')) else 35
            if re.search(r'(?:^| )(?:в|на|к|с|у|о|из|за|по|и|но|а|что|от|до|не|для|под|над|при|если)$',end,re.I):pen+=160
            v=(tail[0]+(WIDTH-w)**2+pen,(p,)+tail[1])
            if best is None or v[0]<best[0]:best=v
        return best
    for cnt in range(1,4):
        res=solve(0,cnt)
        if res:
            breaks={p:('\r\n' if i<t.count('\r\n') else '\n') for i,p in enumerate(res[1])}
            out=''.join(breaks.get(i,c) for i,c in enumerate(flat))
            assert canonical(out)==canonical(t)
            return out
    return None
def issue(t,new):
    old=visible(t).split('\n');n=visible(new).split('\n')
    if len(n)<len(old):return 'excess_explicit_lines'
    # Detect a large avoidable hole before a continued phrase.
    # Do not destroy intentional clause/sentence boundaries with good-sized lines.
    if len(old)==len(n) and len(old)>1:
        for i in range(len(old)-1):
            a,b=old[i],old[i+1]
            if not b.strip():continue
            if len(a)<WIDTH*.60 and not a.rstrip('»”"').endswith(('.', '?','!','…',':',';')) and len(a)+1+len(b.split()[0])<=WIDTH:
                if len(n[i])>=len(a)+7 and min(map(len,n[:-1]))>=min(map(len,old[:-1])):return 'premature_line_break'
    return None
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
        if '\n' not in t and '\r' not in t:counts['no_authored_break']+=1;continue
        counts['with_authored_break']+=1
        source=refs.get((scene,r[0]),{}).get('en','')
        key=e.name+':'+str(r[0]);nw=plan(t)
        if nw is None:
            counts['no_feasible_three_lines']+=1;oversize.append([scene,r[0],t,source,'special' if not normal(t,c,source) or key in fref.get('excluded_details',{}) or key in fref.get('orphan_excluded',{}) else 'ordinary']);continue
        reason=issue(t,nw)
        if not reason:continue
        counts['candidates']+=1
        # These are not ordinary text: authored paragraphs, menu choice/action data, multi-page or special flow.
        if not normal(t,c,source) or '\n\n' in visible(t) or '<Sign' in t or not source or key in fref.get('orphan_excluded',{}) or key in fref.get('excluded_details',{}):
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
