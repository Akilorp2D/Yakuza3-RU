import re
from functools import lru_cache
from dialogue_timing_qa import TAG
from flow_qa import visible,WIDTH
def canonical(t):return t.replace('\r\n',' ').replace('\r',' ').replace('\n',' ')
def measure(t):return len(visible(t))
def px(s):return sum(15 if c==' ' else 9 if c in '.,' else 42 if c in '⑬⑮♪' else 21 for c in s)
def wrapped(line,budget):
    out=[];cur=''
    for word in line.split():
        trial=(cur+' '+word).lstrip()
        if cur and px(trial)>budget:out.append(cur);cur=word
        else:cur=trial
    if cur:out.append(cur)
    return out or ['']
def pixel_orphan(t):
    if any(x in t for x in ('⑬','⑮','♪','<Action:','<Sign')):return False
    s=visible(t).split('\n')
    for budget in (960,1000):
        lines=sum([wrapped(x,budget) for x in s],[])
        if len(lines)<2 or len(lines[-1].split())!=1:return False
        # A standalone sentence, a stammer or a deliberate trailing pause is not necessarily a bad wrap.
        if lines[-2].rstrip('»”"').endswith(('.', '?','!','…',':',';')):return False
    return True
def plan(t):
    old=t.replace('\r\n','\n').replace('\r','\n')
    flat=old.replace('\n',' ')
    mask={i for m in TAG.finditer(flat) for i in range(m.start(),m.end())}
    points=[i for i in range(1,len(flat)-1) if flat[i]==' ' and i not in mask and not flat[i-1].isspace() and not flat[i+1].isspace() and not (flat[i-1].isdigit() and re.match(r"\d{3}\b",flat[i+1:]))]
    @lru_cache(None)
    def solve(start,left):
        if left==1:
            w=measure(flat[start:]);return ((WIDTH-w)**2,()) if 0<w<=WIDTH and px(visible(flat[start:]))<=960 and (start==0 or len(visible(flat[start:]).split())>=2) else None
        best=None
        for p in points:
            if p<=start:continue
            line=flat[start:p];w=measure(line)
            if w>WIDTH or px(visible(line))>960:break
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
    if re.search(r'\d\s*\n\s*\d{3}\b',visible(t)) and not re.search(r'\d\s*\n\s*\d{3}\b',visible(new)):return 'split_number'
    if pixel_orphan(t) and not pixel_orphan(new) and new!=t:return "estimated_pixel_orphan"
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
