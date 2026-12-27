"""Audit exact textual U+00EF → U+00D6 in Yakuza 3 WDR/common; stdlib only.

Default: python remap_wdr.py --game PATH [--report audit.json]
Candidate only: add --build-candidate DIR --slot-proof proof.json
No writes to game. Proof must attest a successful in-game width/legibility microtest
and pin both exact source archive hashes; the program cannot independently run the game.
"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys

WDR='data/wdr_par_en/wdr.par'
COMMON='data/wdr_par_en/common.par'
OLD='ï'
NEW='Ö'
OB=OLD.encode('utf-8')
NB=NEW.encode('utf-8')
TEXT_MEMBER=re.compile(r'^wdr_en/msg/uid[0-9a-f]{8}\.msg$',re.I)
TAG=re.compile(r'<[^<>\n\r]+>|%(?:\d+\$)?[sdf]|\$\{[^}]+\}')
SPECIAL=re.compile(r'[\u2460-\u249b\u3251-\u325f\u32b1-\u32bf]')
LATIN_WORD=re.compile(r'[A-Za-z]+ï[A-Za-z]+')
CIRCUMSTANCE='in-game slot microtest, not automated evidence'
def hashb(x):return hashlib.sha256(x).hexdigest()

def deps():
    here=Path(__file__).resolve().parent
    for p in (here,here/'base'):
        if all((p/x).is_file() for x in ('quest.py','par.py','par_reader.py','glyphmap.json')):
            sys.path.insert(0,str(p))
            from par_reader import paris
            from quest import entry_values,footers,cmds
            g=json.loads((p/'glyphmap.json').read_text(encoding='utf-8-sig'))
            if g.get('ц')!=OLD or NEW in g.values():
                raise ValueError('Неожиданный glyphmap: старый или новый слот занят')
            return paris,entry_values,footers,cmds
    raise FileNotFoundError('Нужны quest.py/par.py/par_reader.py/glyphmap.json рядом или в base/')

def strings_wdr(b, entry_values, footers):
    rows=entry_values(b)
    _,_,f=footers(b)
    pointers={}
    for at,size,voice,flags,off,cmd,t in rows:
        if not size:continue
        if not 0<=off<len(b) or off+len(t.encode('utf-8','surrogateescape'))>=len(b) or b[off+len(t.encode('utf-8','surrogateescape'))]!=0:
            raise ValueError(f'Некорректный указатель WDR 0x{at:x}')
        prev=pointers.setdefault(off,(t,'entry'))
        if prev[0]!=t:raise ValueError(f'Несогласованный shared pointer 0x{off:x}')
    for off,t in f:
        prev=pointers.setdefault(off,(t,'footer'))
        if prev[0]!=t:raise ValueError(f'Несогласованный footer pointer 0x{off:x}')
    return pointers

def strings_popup(b):
    # Existing ai_popup parser contract: two tables of identical count of absolute offsets.
    if len(b)<0x2a8 or b[:8]!=b'\x00\x00\x00\x18\x00\x00\x00\x08':
        raise ValueError('Неизвестный ai_popup header')
    out={};entries=[]
    for p in range(8,0x2a8,4):
        q=struct.unpack_from('>I',b,p)[0]
        if not q:continue
        if not 0x2a8<=q<=len(b)-12:raise ValueError(f'ai_popup: bad header pointer {p:x}')
        n,a,c=struct.unpack_from('>III',b,q)
        if c!=a+n*4 or a<0x2a8 or c+n*4>len(b):raise ValueError(f'ai_popup arrays {q:x}')
        entries.append((a,c+n*4))
        for start in (a,c):
            for i in range(n):
                off=struct.unpack_from('>I',b,start+i*4)[0]
                if not off:continue
                if not 0x2a8<=off<len(b):raise ValueError(f'ai_popup string pointer {off:x}')
                s=b[off:b.index(0,off)].decode('utf-8')
                out[off]=s,'popup'
    if any(a<=o<z for o in out for a,z in entries):
        raise ValueError('ai_popup string overlaps pointer table')
    return out

def analyze(member,data,pointers):
    actionable={};excluded=[];target_new=[];counts=Counter()
    for off,(s,kind) in pointers.items():
        raw=s.encode('utf-8','surrogateescape')
        if data[off:off+len(raw)+1] != raw+b'\0':raise ValueError(f'{member}: source bytes at {off:x}')
        consumed=set()
        tagged=set(i for t in TAG.finditer(s) for i in range(*t.span()))
        latin=set(i for t in LATIN_WORD.finditer(s) for i in range(*t.span()))
        p=off
        for i,c in enumerate(s):
            if c==NEW:target_new.append((p,kind));counts['preexisting_'+kind]+=1
            if c==OLD:
                if i in tagged or i in latin:
                    excluded.append(dict(offset=f'0x{p:x}',kind=kind,reason='tag' if i in tagged else 'Latin word'))
                else:
                    if actionable.setdefault(p,kind)!=kind:
                        raise ValueError(f'{member}: aliased incompatible record at {p:x}')
                    consumed.add(p)
            p+=len(c.encode('utf-8','surrogateescape'))
    raw={x.start() for x in re.finditer(re.escape(OB),data)}
    outside=sorted(raw-set(actionable)-{int(r['offset'],16) for r in excluded})
    counts.update(actionable.values())
    counts['raw_old_matches']=len(raw)
    counts['old_outside_validated_text']=len(outside)
    counts['excluded_text']=len(excluded)
    counts['raw_new_matches']=data.count(NB)
    return dict(counts=dict(counts), actionable=actionable, excluded=excluded,
                outside=[f'0x{i:x}' for i in outside],
                preexisting=[dict(offset=f'0x{i:x}',kind=k) for i,k in target_new])

def audit_archives(paths, parsers):
    paris,entry_values,footers,cmds=parsers
    results={};archive_plans={};source={}
    for rel,path in paths.items():
        b=path.read_bytes();members=paris(b);source[rel]=b
        tally=Counter();matches=[];edits={};errors=[]
        for e in members:
            try:
                d=e.decoded(b)
                if TEXT_MEMBER.fullmatch(e.name):
                    ptr=strings_wdr(d,entry_values,footers);tally['scenarios']+=1
                elif rel==COMMON and e.name=='common/ai_popup.bin':
                    ptr=strings_popup(d);tally['popup_strings']+=len(ptr)
                else:
                    tally['unsupported_non_text_members']+=1
                    if OB in d or NB in d:
                        matches.append(dict(member=e.name,kind='opaque_binary',raw_old=d.count(OB),raw_new=d.count(NB),
                                            old_offsets=[f'0x{m.start():x}' for m in re.finditer(re.escape(OB),d)]))
                        tally['opaque_raw_old']+=d.count(OB);tally['opaque_raw_new']+=d.count(NB)
                    continue
                row=analyze(e.name,d,ptr);tally.update(row['counts'])
                if row['actionable']:
                    edits[e.name]=tuple(sorted(row['actionable']))
                if row['actionable'] or row['excluded'] or row['outside'] or row['preexisting']:
                    matches.append(dict(member=e.name,kind='parsed_text',edits=len(row['actionable']),
                                        counts=row['counts'],excluded=row['excluded'],outside=row['outside'],
                                        preexisting=row['preexisting']))
            except Exception as x:
                errors.append(dict(member=e.name,error=repr(x)))
        results[rel]=dict(sha256=hashb(b),member_count=len(members),changed_members=len(edits),
                          counts=dict(tally),errors=errors,matches=matches)
        archive_plans[rel]=edits
    return results,archive_plans,source

def validate_proof(proof,audit):
    if (proof.get('status')!='PASS' or proof.get('source')!=CIRCUMSTANCE
        or proof.get('old_codepoint')!='U+00EF' or proof.get('new_codepoint')!='U+00D6'
        or not proof.get('screenshot') or proof.get('width_and_appearance_confirmed') is not True):
        raise ValueError('Требуется прошедший микротест нового слота в игре')
    for rel,scanned in audit.items():
        if proof.get('source_sha256',{}).get(rel)!=scanned['sha256']:
            raise ValueError(f'Скрин/тест не привязан к точному архиву: {rel}')
        t=scanned['counts']
        if scanned['errors'] or any(t.get(k) for k in ('excluded_text','old_outside_validated_text',
                                'preexisting_entry','preexisting_footer','preexisting_popup')):
            raise ValueError(f'Неразрешённые совпадения или ошибки разбора: {rel}')
    if audit[WDR]['counts'].get('scenarios')!=2799 or not audit[COMMON]['counts'].get('popup_strings'):
        raise ValueError('Не подтверждено полное покрытие двух архивов')

def same_rows(before,after,entries,footers,commands):
    x,y=entries(before),entries(after)
    assert len(x)==len(y) and all(a[:-1]==b[:-1] and a[-1].replace(OLD,NEW)==b[-1] for a,b in zip(x,y))
    a,b,u=footers(before);c,d,v=footers(after)
    assert (a,b,len(u))==(c,d,len(v))
    assert all(p==q and s.replace(OLD,NEW)==t for (p,s),(q,t) in zip(u,v))
    assert commands(before)==commands(after)
    assert all(TAG.findall(a[-1])==TAG.findall(b[-1]) and SPECIAL.findall(a[-1])==SPECIAL.findall(b[-1]) for a,b in zip(x,y))

def build(rel,old,plan,parsers):
    paris,entries,footers,cmds=parsers
    ms=paris(old);changes={};out=bytearray(old);record_bytes=set()
    for e in ms:
        if e.name not in plan:continue
        before=e.decoded(old);new=bytearray(before)
        allowed=set()
        for p in plan[e.name]:
            if new[p:p+2]!=OB:raise ValueError(f'Guard mismatch {e.name}:{p:x}')
            new[p:p+2]=NB;allowed.update((p,p+1))
        new=bytes(new)
        assert len(new)==len(before) and all(x==y or i in allowed for i,(x,y) in enumerate(zip(before,new)))
        if rel==WDR:same_rows(before,new,entries,footers,cmds)
        else:
            p,q=strings_popup(before),strings_popup(new)
            assert p.keys()==q.keys() and all((s.replace(OLD,NEW),k)==q[o] for o,(s,k) in p.items())
        if e.flags not in (0,0x80000000):raise ValueError('Unexpected archive flags')
        out.extend(b'\0'*((-len(out))%0x800));pos=len(out);out.extend(new)
        struct.pack_into('>4I',out,e.record,0,len(new),len(new),pos)
        record_bytes.update(range(e.record,e.record+16));changes[e.name]=new
    out.extend(b'\0'*((-len(out))%0x800));res=bytes(out)
    assert all(x==y or i in record_bytes for i,(x,y) in enumerate(zip(old,res)))
    after=paris(res)
    assert [e.name for e in ms]==[e.name for e in after]
    for e,a in zip(ms,after):
        if e.name not in changes:
            assert e==a and e.raw(old)==a.raw(res)
            if rel==WDR and TEXT_MEMBER.fullmatch(e.name):same_rows(e.decoded(old),a.decoded(res),entries,footers,cmds)
        else: assert a.decoded(res)==changes[e.name]
    return res

def outside(path,game):
    p=path.resolve()
    if p==game or game in p.parents:raise ValueError('Папка результата должна быть вне папки игры')
    return p

def atomic(path,data):
    if path.exists():raise FileExistsError(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_name(path.name+'.tmp')
    with temp.open('xb') as f:f.write(data)
    temp.replace(path)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--game',type=Path,required=True)
    p.add_argument('--report',type=Path)
    p.add_argument('--build-candidate',type=Path)
    p.add_argument('--slot-proof',type=Path)
    a=p.parse_args(argv)
    if a.build_candidate and not a.slot_proof:p.error('--build-candidate requires --slot-proof (successful in-game microtest)')
    game=a.game.resolve(strict=True)
    parsers=deps()
    audit,plan,source=audit_archives({r:game/r for r in (WDR,COMMON)},parsers)
    report=dict(mode='AUDIT ONLY',old_codepoint='U+00EF',new_codepoint='U+00D6',
                bytes_before=OB.hex(),bytes_after=NB.hex(),archives=audit,game_modified=False)
    if a.build_candidate:
        target=outside(a.build_candidate,game)
        proof=json.loads(a.slot_proof.read_text(encoding='utf-8-sig'))
        validate_proof(proof,audit)
        # Rebuild and validate both before any payload is written.
        outputs={rel:build(rel,source[rel],plan[rel],parsers) for rel in source}
        for rel in outputs:
            if (target/rel).exists():raise FileExistsError(target/rel)
        for rel,result in outputs.items():atomic(target/rel,result)
        report.update(mode='OFFLINE CANDIDATE ONLY',output_sha256={k:hashb(v) for k,v in outputs.items()})
    if a.report:atomic(outside(a.report,game),(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(report['mode'])
    for rel,q in audit.items():print(rel,q['sha256'],q['counts'],'members to edit',q['changed_members'],'errors',q['errors'])
    return 2 if any(q['errors'] for q in audit.values()) else 0
if __name__=='__main__':sys.exit(main())
