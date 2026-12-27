"""Build a staged text-only naming candidate from an exact, unpacked RU installation.
Never writes the source installation. Does not claim visual asset or game QA.
"""
import argparse,collections,difflib,hashlib,json,re,struct,sys
from pathlib import Path
from par_reader import paris
from table_reader import fields
from quest import entry_values,footers
from shop_parse import parse as shop_parse
from shop_rebuild import rebuild_shop
from dialogue_timing_qa import groups,normalized,getcap
HERE=Path(__file__).parent
G=json.loads((HERE/'glyphmap.json').read_text(encoding='utf8')); ENC=str.maketrans(G); DEC=str.maketrans({v:k for k,v in G.items()})
MAP=json.loads((HERE/'glossary.json').read_text(encoding='utf8'))
REF=json.loads((HERE/'timing-reference.json').read_text(encoding='utf8'))
# Explicit names and declensions. Do not transliterate arbitrary Russian words.
FORMS={}
for a,b in MAP.items():
    if a==b:continue
    FORMS[a]=b
    if a.endswith('а') and b.endswith('а'):
        for f in ('ы','е','у','ой','ою','ам','ами','ах'):
            FORMS[a[:-1]+f]=b[:-1]+f
# Incomplete name stems are allowed only for confirmed full names / case endings.
for a,b,ends in [ ('Мадзим','Маджим',('а','ы','е','у','ой','ою')),('Додзим','Доджим',('а','ы','е','у','ой','ою')),('Кадзам','Казам',('а','ы','е','у','ой','ою')),('Кадзу','Казу',('ма','мы','ме','му','мой','мою','ки','о','хиро','то','я','си','ё')),('Нисики','Нишики',('яма','ямы','яме','яму','ямой','ямою'))]:
    for f in ends: FORMS[a+f]=b+f
for k in ('Мадзим','Додзим','Кадзам'):FORMS.pop(k,None)
forms={**FORMS, **{k.upper():v.upper() for k,v in FORMS.items()}}
for t in ('Суси','Сёги','Сётю','Додзё'):
    if t in MAP:forms[t.lower()]=MAP[t].lower()
PAT=re.compile(r'(?<![А-Яа-яЁё])(?:'+ '|'.join(re.escape(x) for x in sorted(forms,key=len,reverse=True))+r')(?![А-Яа-яЁё])')
COUNTS=collections.Counter();CONTEXT=[];BLOCKED=[]
H=lambda b:hashlib.sha256(b).hexdigest()
def human_replace(s):return PAT.sub(lambda m:forms[m[0]],s)
def change(s,location,record=True):
    human=s.translate(DEC); changed=human_replace(human)
    if changed==human:return s
    if record:
        for m in PAT.finditer(human):COUNTS[(location.split('::')[0],m[0],forms[m[0]])]+=1
        CONTEXT.append({'location':location,'before':human,'after':changed})
    # Only change the encoded spans, preserving unmapped symbols and special slots.
    return replace_spans(s,human)
def replace_spans(s,human):
    assert len(s)==len(human)
    out=[];pos=0
    for m in PAT.finditer(human):out.extend([s[pos:m.start()],forms[m[0]].translate(ENC)]);pos=m.end()
    out.append(s[pos:]);return ''.join(out)
def blocked(loc,err):BLOCKED.append({'location':loc,'error':str(err)})
def append_par(old,changes):
    if not changes:return old
    q=bytearray(old);ms=paris(old)
    for e in ms:
        if e.name not in changes:continue
        d=changes[e.name];p=(len(q)+2047)//2048*2048;q.extend(bytes(p-len(q)));q.extend(d)
        struct.pack_into('>4I',q,e.record,0,len(d),len(d),p)
    q.extend(bytes((-len(q))%2048));q=bytes(q)
    for a,b in zip(ms,paris(q),strict=True):
        assert a.name==b.name
        if a.name in changes: assert b.decoded(q)==changes[a.name]
        else: assert a==b and a.raw(old)==b.raw(q)
    return q
def subtitle(d,loc):
    s=d.decode('utf-16');out=[]
    for i,line in enumerate(s.splitlines(keepends=True)):
        vals=line.split('\t',2)
        if len(vals)==3:vals[2]=change(vals[2],f'{loc}::{i}');out.append('\t'.join(vals))
        else:out.append(line)
    result=''.join(out);a=s.splitlines();b=result.splitlines();assert len(a)==len(b)
    assert all(x.split('\t')[:2]==y.split('\t')[:2] for x,y in zip(a,b));return result.encode('utf-16')
def tbl(d,loc):
    fs=list(fields(d)); n=len(fs);out=bytearray(d[:16+64*n]);p=16+64*n;expected=[]
    for at,k,typ,count,vals,tail in fs:
        oldsize=struct.unpack_from('>I',d,at+56)[0]
        if typ in (0,2):
            v=[(pref,change(s,f'{loc}::{k}/{i}')) for i,(pref,s) in enumerate(vals)]
            payload=b''.join(pref+s.encode()+b'\0' for pref,s in v)+tail
        else:v=vals;payload=d[p:p+oldsize]
        struct.pack_into('>I',out,at+56,len(payload));out.extend(payload);p+=oldsize
        expected.append((at,k,typ,count,v,tail))
    assert p==len(d) and list(fields(out))==expected
    return bytes(out)
def patch_cstring(q,p,s,new):
    a=s.encode();b=new.encode();assert q[p:p+len(a)+1]==a+b'\0'
    if len(b)>len(a):raise ValueError(f'growth {len(a)}->{len(b)}')
    q[p:p+len(a)+1]=b+b'\0'*(len(a)+1-len(b))
def mail(d,loc):
    off,n,_,_=struct.unpack_from('>4I',d);assert off==16 and n==161
    refs=[]
    for i in range(n):
        at=off+32*i;s,b,p,c,*_=struct.unpack_from('>8I',d,at);assert p+4*c<=len(d)
        refs.extend((at,at+4));refs.extend(range(p,p+4*c,4))
    q=bytearray(d);pointers=collections.defaultdict(list)
    for pos in refs:
        ptr=struct.unpack_from('>I',d,pos)[0]
        if ptr:pointers[ptr].append(pos)
    for ptr,ps in pointers.items():
        s=d[ptr:d.index(0,ptr)].decode('utf8');new=change(s,loc+'::'+str(ptr))
        if s==new:continue
        if len(new.encode())<=len(s.encode()):patch_cstring(q,ptr,s,new)
        else:blocked(loc+'::'+str(ptr),'mail growth requires verified relocation')
    return bytes(q)
# Raw database text resources: only text strings with an aligned pointer; no global replacement.
def armp(d,loc):
    q=bytearray(d);candidates={}
    for a,b in FORMS.items():
        for key in (a,a.upper(),a.lower()):
            for m in re.finditer(re.escape(key.translate(ENC).encode()),d):
                p=d.rfind(b'\0',0,m.start())+1;end=d.find(b'\0',m.start())
                if end<0:continue
                try:s=d[p:end].decode('utf8')
                except UnicodeDecodeError:continue
                new=change(s,loc+'::'+str(p),False)
                if new==s:continue
                candidates[p]=(s,new)
    for p,(s,new) in sorted(candidates.items()):
        # Require a known aligned pointer to the start of the c-string.
        refs=[m.start() for m in re.finditer(re.escape(p.to_bytes(4,'little')),d[:p]) if m.start()%4==0]
        if not refs:blocked(loc+'::'+str(p),'pointer not verified');continue
        if len(new.encode())>len(s.encode()):
            newpos=len(q);q.extend(change(s,loc+'::'+str(p)).encode()+b'\0')
            for at in refs:struct.pack_into('<I',q,at,newpos)
            assert all(struct.unpack_from('<I',q,at)[0]==newpos for at in refs)
        else:patch_cstring(q,p,s,change(s,loc+'::'+str(p)))
    return bytes(q)
def map_positions(a,b):
    # Map character boundaries through exact diff. A changed word's interior is
    # never used as a new wait point; shift it to the same relative boundary.
    m={0:0,len(a):len(b)}
    for tag,i,j,k,l in difflib.SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag=='insert':continue
        for x in range(i,j+1):m[x]=k+x-i if tag=='equal' else k+round((x-i)*(l-k)/max(j-i,1))
    m[0]=0;m[len(a)]=len(b);return m
def message(d,member,loc):
    rows=groups(d);q=bytearray(d);refs=collections.defaultdict(list); voice_begin,text_begin,foot=footers(d);spans=[];new_speakers={}
    for r,c in rows:
        if r[1]:refs[r[4]].append((r,c))
    for p,items in refs.items():
        s=items[0][0][-1];new=change(s,loc+'::'+str(p),False)
        if new==s:continue
        assert all(r[-1]==s for r,c in items)

        planned={};ok=True
        for r,c in items:
            key=member+':'+str(r[0]);mode=REF['mode_overrides'].get(key,'all_sign');a=normalized(s,mode);b=normalized(new,mode)
            if len(a)==len(b):continue
            cap=getcap(c)
            if cap!=len(a):blocked(loc+'::'+str(p),f'caption position anchor mismatch {cap} != {len(a)}');ok=False;break
            mp=map_positions(a,b)
            for at,op,x,y,z in c:
                pos=x&65535
                if pos not in mp:blocked(loc+'::'+str(p),f'command position {pos} outside {len(a)}');ok=False;break
                nx=(x&0xffff0000)|mp[pos]
                if at in planned and planned[at]!=nx:ok=False;break
                planned[at]=nx
            if not ok:break
        if not ok:continue
        if len(new.encode())>len(s.encode()):
            payload=change(s,loc+'::'+str(p)).encode()+b'\0';oldlen=len(s.encode())+1;payload+=bytes((-(len(payload)-oldlen))%4);spans.append((p,p+oldlen,payload))
        else:patch_cstring(q,p,s,change(s,loc+'::'+str(p)))
        for r,c in items:struct.pack_into('>H',q,r[0],len(new.encode()))
        for at,nx in planned.items():struct.pack_into('>I',q,at+4,nx)
    # Speaker names are a distinct indexed footer, not dialogue text.
    for p,s in dict(foot).items():
        if p in refs:continue
        new=change(s,loc+'::speaker/'+str(p),False)
        if new==s:continue
        if len(new.encode())>len(s.encode()):new_speakers[p]=change(s,loc+'::speaker/'+str(p))
        else:patch_cstring(q,p,s,change(s,loc+'::speaker/'+str(p)))
    def move(v):
        return v+sum(len(b)-(z-a) for a,z,b in spans if z<=v)
    for a,z,b in sorted(spans,reverse=True):q[a:z]=b
    shift=move(voice_begin)-voice_begin
    if spans:
        struct.pack_into('>I',q,12,voice_begin+shift);struct.pack_into('>I',q,20,text_begin+shift)
        for r,c in rows:struct.pack_into('>I',q,r[0]+4,move(r[4]))
    for i,(p,s) in enumerate(foot):
        np=p+shift
        if p in new_speakers:np=len(q);q.extend(new_speakers[p].encode()+b'\0')
        struct.pack_into('>I',q,text_begin+shift+4*i,np)
    out=bytes(q);newrows=groups(out)
    assert len(rows)==len(newrows)
    for (r,c),(rr,cc) in zip(rows,newrows):
        assert r[0]==rr[0] and r[2:4]==rr[2:4] and r[5]==rr[5] and len(c)==len(cc)
        assert all(a[0:2]==b[0:2] and a[3:]==b[3:] for a,b in zip(c,cc))
        if r[-1]!=rr[-1]:assert rr[-1]==change(r[-1],loc,False) and rr[1]==len(rr[-1].encode())
    return out

def pac(d,member,loc):
    q=bytearray(d); basename=Path(member).name
    for name,i,dp,k in REF['pac_rows']:
        if name!=basename:continue
        kk,p,end,n,typ=struct.unpack_from('>IIIHH',d,12+i*16);assert kk==k
        sz,ct,flag,off,cp=struct.unpack_from('>HBBII',d,p+dp);o=p+off
        text=d[o:o+sz].decode('utf8');assert d[o+sz]==0
        new=change(text,loc+'::'+str(i)+'/'+str(dp),False)
        if new==text:continue
        if len(new.encode())>sz:blocked(loc+'::'+str(i),'PAC growth');continue
        key=member+':'+str(i)+':'+str(dp);mode=REF['mode_overrides'].get(key,'all_sign')
        a=normalized(text,mode);b=normalized(new,mode);c=[(p+cp+16*j,*struct.unpack_from('>4I',d,p+cp+16*j)) for j in range(ct)]
        if len(a)!=len(b):
            if getcap(c)!=len(a):blocked(loc+'::'+str(i),'PAC terminal anchor mismatch');continue
            mp=map_positions(a,b)
            if any((x&65535) not in mp for _,op,x,y,z in c):blocked(loc+'::'+str(i),'PAC command anchor mismatch');continue
            for at,op,x,y,z in c:struct.pack_into('>I',q,at+4,(x&0xffff0000) | mp[x&65535])
        patch_cstring(q,o,text,change(text,loc+'::'+str(i)+'/'+str(dp)));struct.pack_into('>H',q,p+dp,len(new.encode()))
        assert q[o:o+len(new.encode())]==new.encode()
    return bytes(q)

# Detect any mapped name in raw bytes before parsing, to avoid touching unrelated members.
ENC8=re.compile(b'|'.join(re.escape(x.translate(ENC).encode()) for x in sorted(forms,key=len,reverse=True)))
def relevant(d):return ENC8.search(d) is not None

def main():
    p=argparse.ArgumentParser();p.add_argument('--game',type=Path,required=True);p.add_argument('--manifest',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    assert a.game.resolve()!=a.out.resolve() and not a.out.resolve().is_relative_to(a.game.resolve())
    a.out.mkdir(parents=True,exist_ok=True);m=json.loads(a.manifest.read_text(encoding='utf8'));audit=[]
    for t in m['targets']:
        rel=t['path'];f=a.game/rel;b=f.read_bytes();assert H(b)==t['translated'],rel
        o=b;ch={}
        if f.suffix=='.par':
            for e in paris(b):
                suffix=Path(e.name).suffix.lower();loc=rel+'/'+e.name
                if suffix not in ('.csv','.bin','.msg'):continue
                d=e.decoded(b)
                try:
                    if rel=='data/auth/subtitle.par' and suffix=='.csv':new=subtitle(d,loc)
                    elif not relevant(d):continue
                    elif rel in ('data/bootpar/boot_en.par','data/pausepar/pause_en.par'):new=tbl(d,loc)
                    elif rel=='data/wdr_par_en/wdr.par' and suffix=='.msg':new=message(d,e.name,loc)
                    elif '/pac/' in e.name:new=pac(d,e.name,loc)
                    elif '/shop/' in e.name:
                        _,rs=shop_parse(d);ed={i:change(v,loc+'::'+str(i)) for i,o,v in rs if o and change(v,loc,False)!=v};new=rebuild_shop(d,ed)
                    else:blocked(loc,'unhandled member with candidate name');continue
                    if new!=d:ch[e.name]=new
                except (AssertionError,ValueError,UnicodeError,struct.error,IndexError) as err:blocked(loc,f'{type(err).__name__}: {err}')
            o=append_par(b,ch)
        elif rel=='data/scenario_en/mail.bin':o=mail(b,rel)
        elif rel.startswith('data/db.ogre3/') and relevant(b):o=armp(b,rel)
        if o!=b:
            dest=a.out/'staged'/rel;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(o)
            assert H(dest.read_bytes())==H(o)
        audit.append({'path':rel,'before':H(b),'after':H(o),'changed_members':len(ch),'size':len(o)})
        print(rel,'changed' if o!=b else 'unchanged',len(ch),'blocked',len(BLOCKED),flush=True)
    report={'status':'PARTIAL_CANDIDATE_NOT_FOR_RELEASE','assets':audit,'occurrences':[{'asset':k[0],'before':k[1],'after':k[2],'count':v} for k,v in COUNTS.items()],'changed_contexts':CONTEXT,'blocked':BLOCKED,'visuals':'NOT UPDATED','runtime':'NOT TESTED'}
    (a.out/'text-candidate-audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('candidate rows',len(CONTEXT),'blocked',len(BLOCKED),flush=True)

if __name__=='__main__':main()
