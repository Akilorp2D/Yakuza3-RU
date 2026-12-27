from pathlib import Path
from struct import unpack_from as u, iter_unpack, pack_into
import json,re
from collections import Counter,defaultdict
from par import paris

def table(b):
    h=b[:464]
    assert u('>I',h,4)[0]==7
    parts=[]
    p=464
    for j in range(7):
        typ,n,s,z=u('>4I',h,16+64*j+48)
        assert not z
        parts.append((n,b[p:p+s]));p+=s
    assert p==len(b)
    return h,parts

def cstrings(table,enc='utf-8'):
    n,b=table
    bits=b.split(b'\0',n)
    assert len(bits)==n+1
    return [s.decode(enc) for s in bits[:-1]],bits[-1]

def msgs(par):
    return {e.name.split('/')[-1][3:-4]:e.decoded(par) for e in paris(par) if '/msg/' in e.name}
def entries(d):
    assert d[5] in (8,16,64) and u('>I',d,8)[0]==24
    n=u('>H',d,28)[0]
    loc=set()
    for i in range(n):
        node=32+12*i
        cnt=d[node+2]
        off=u('>I',d,node+4)[0]
        if d[node+9:node+11]!=b'w\x08': raise ValueError(f'node {node}')
        for k in range(cnt):
            desc=off+16*k
            count,mode=u('>HH',d,desc+8)
            count &= 0xff
            if mode!=0x0664: raise ValueError(f'desc mode {desc}:{mode:x}')
            p=u('>I',d,desc+4)[0]
            assert p+12*count<=len(d)
            loc.update(range(p,p+12*count,12))
    return sorted(loc)

def entry_values(d):
    ls=[]
    for p in entries(d):
        sz,voice,flags,text,cmd=u('>HBBII',d,p)
        # Some text records point at a shared zero or a length-prefixed UTF-8 string.
        s=d[text:].split(b"\0",1)[0].decode("utf-8") if sz else ""
        ls.append((p,sz,voice,flags,text,cmd,s))
    return ls

def cmds(d):
    vs=entry_values(d)
    if not vs: return []
    # Commands consume consecutive 16-byte slots ending by the next record or text pool.
    lo=min(v[5] for v in vs)
    hi=min(v[4] for v in vs)
    assert hi>=lo
    hi -= (hi-lo)%16
    return [(p,*u('>4I',d,p)) for p in range(lo,hi,16)]

if __name__=='__main__':
    source='Yakuza3_R4_Progress_Profiles_Fix.zip.boot.par.substory'
    h,rows=table(Path(source).read_bytes())
    # one tail byte per progress row in TITLE: one-based display order; byte index 1 is blank
    titles,tail=cstrings(rows[0]); ex,_=cstrings(rows[3]); jid=[v for v, in iter_unpack('>I',rows[2][1])]
    status=list(iter_unpack('>II',rows[5][1]))
    en=msgs(Path('inputs/wdr.par').read_bytes())
    ja=msgs(Path('inputs/wdr(1).par').read_bytes())
    assert en.keys()==ja.keys()
    good=[]; fail=[]
    for k,d in en.items():
        try: es=entry_values(d);good.append((k,len(es)))
        except Exception as e: fail.append((k,str(e)))
    print('Parsed',len(good), 'failure',len(fail),fail[:24], Counter(v.split()[0] if v else 'assert/empty' for _,v in fail).most_common(10))
    print('title lookup',len(set(tail)),len(titles),len(tail),Counter(tail).most_common(8))
    by=defaultdict(list)
    for i,(q,name,x) in enumerate(zip(jid,tail,ex,strict=True)):
        if q!=0xffffffff:
            by[q].append((i,name,x))
    print('journal',sum(len(x) for x in by.values()),'scenarios',len(by))
    print([(q,len(es),sorted({v for _,v,_ in es}), [titles[v] for v in sorted({v for _,v,_ in es}) if v<len(titles)]) for q,es in list(by.items())[:13]])
    kinds=Counter(); named={}; found=defaultdict(set)
    for k,_ in good:
        try: cs=cmds(en[k])
        except Exception as e: kinds['command error']+=1; continue
        for p,a,b,c,d in cs:
            if a in (0x01030001,0x03120001,0x02010014):
                kinds[a]+=1
                if a==0x01030001 and c>>16 in by: found[c>>16].add(k)
    print(kinds,'direct flags',len(found),len(set().union(*found.values())), 'missing', sorted(by.keys()-found.keys()))
    doc={'by':by,'titles':titles,'direct':{k:sorted(v) for k,v in sorted(found.items())}}
    Path('journal-and-flags.json').write_text(json.dumps(doc,ensure_ascii=False,indent=2))

def footers(d):
    voice_begin, nv, nn, text_begin = u('>IHHI',d,12)
    assert voice_begin+16*nv==text_begin
    offs=[u('>I',d,text_begin+4*i)[0] for i in range(nn)]
    assert all(text_begin+4*nn<=p<len(d) for p in offs)
    vals=[(p,d[p:d.index(b'\0',p)].decode("utf-8","surrogateescape")) for p in offs]
    return voice_begin,text_begin,vals
