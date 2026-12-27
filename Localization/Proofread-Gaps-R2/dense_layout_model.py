from layout_model import *
from functools import lru_cache
def dense_plan(t):
    old=t.replace('\r\n','\n').replace('\r','\n')
    flat=old.replace('\n',' ')
    mask={i for m in TAG.finditer(flat) for i in range(m.start(),m.end())}
    points=[i for i in range(1,len(flat)-1) if flat[i]==' ' and i not in mask and not flat[i-1].isspace() and not flat[i+1].isspace() and not (flat[i-1].isdigit() and re.match(r"\d{3}\b",flat[i+1:]))]
    @lru_cache(None)
    def solve(start,left):
        if left==1:
            w=measure(flat[start:]);return (0,()) if 0<w<=WIDTH and px(visible(flat[start:]))<=960 and (start==0 or (len(visible(flat[start:]).split())>=2 and px(visible(flat[start:]))>=200)) else None
        best=None
        for p in points:
            if p<=start:continue
            line=flat[start:p];w=measure(line)
            if w>WIDTH or px(visible(line))>960:break
            tail=solve(p+1,left-1)
            if not tail:continue
            end=visible(line).rstrip('»”"')
            pen=0 if end.endswith(('.','?','!','…')) else 12 if end.endswith((',',':',';')) else 35
            if re.search(r'(?:^| )(?:в|на|к|с|у|о|из|за|по|и|но|а|что|от|до|не|для|под|над|при|если)$',end,re.I):pen+=700
            # Heuristic: do not split an adjective from its following word unless necessary.
            if re.search(r'(?:[а-яё]{3,})(?:ую|юю|ая|яя|ое|ее|ого|его|ому|ему|ыми|ими|ый|ий|ой|ых|их)$',end,re.I):pen+=160
            # Keep paired proper names and honorifics together where possible.
            if re.search(r'[А-ЯЁ][а-яё]+$',end) and re.match(r'[А-ЯЁ]',visible(flat[p+1:])):pen+=300
            v=(tail[0]+((960-px(visible(line)))/21)**2+pen,(p,)+tail[1])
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
