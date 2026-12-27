"""Audit/prepare exact 2-byte glyph remap for known text pools, subtitles, mail.
Default read-only. Generate edited files only with explicit --out after real font gate.
"""
from pathlib import Path
import argparse,struct,json,collections,hashlib
from verify_final import u,raw,parse_menu
from par_reader import paris
from deep_audit import ENC,DEC
OLD='ï';NEW='Ö';A=OLD.encode();B=NEW.encode()
def sha(d):return hashlib.sha256(d).hexdigest()
def patch_strings(b,pointers,special=frozenset()):
    out=bytearray(b);edits=[];visited=set();examples=[]
    for p in sorted(set(pointers)):
        if not p:continue
        if p in special:continue
        s=raw(b,p)
        if A not in s:continue
        t=s.decode('utf8')
        # All translated source strings use the glyph map, not ordinary Latin words.
        d=t.translate(DEC)
        if not any('\u0400'<=c<='\u04ff' and c!='ц' for c in d):
            # A standalone title/name 'ц' is also valid, but needs manual review.
            examples.append((p,d))
        new=s.replace(A,B);assert len(s)==len(new);out[p:p+len(s)]=new
        for i in range(len(s)-1):
            if s[i:i+2]==A:visited.add(p+i);edits.append(p+i)
    assert all(x==y or i in visited or i-1 in visited for i,(x,y) in enumerate(zip(b,out,strict=True)))
    return bytes(out),{'referenced_utf8_occurrences':len(edits),'raw_occurrences':b.count(A),'unreferenced_raw_occurrences':b.count(A)-len(edits),'unusual_standalone':examples}
def armp_pointers(b,root_table=False):
    tabs={'root':u(b,16)} if root_table else parse_menu(b)
    ps=[];special=set();invalid=[];rows_count=0;pool_count=0
    for name,tab in tabs.items():
        n=u(b,tab);ns=u(b,tab+8);ro=u(b,tab+28);pool=u(b,tab+36)
        if not(0<=n<100000 and 0<=ns<100000):raise ValueError((name,n,ns))
        if ns==0:continue
        for i in range(ns):
            ptr=u(b,pool+4*i)
            if ptr:
                if not 0<ptr<len(b):raise ValueError((name,i,ptr))
                ps.append(ptr);pool_count+=1
        for i in range(1,n):
            rp=u(b,ro+i*4)
            if not rp:continue
            k=u(b,rp)
            if not 0<=k<ns:raise ValueError((name,i,k,ns))
            ptr=u(b,pool+4*k)
            if ptr:rows_count+=1
            if name=='common' and i==269:special.add(ptr)
    return ps,special,{'tables':len(tabs),'rows':rows_count,'pool_refs':pool_count}
def patch_armp(b,root_table=False):
    ps,sp,meta=armp_pointers(b,root_table)
    out,report=patch_strings(b,ps,sp)
    assert armp_pointers(out,root_table)==(ps,sp,meta)
    return out,dict(report,**meta)
def patch_mail(b):
    def ptrs(d):
        be=lambda i:struct.unpack_from('>I',d,i)[0]
        start,n=be(0),be(4);assert start==16 and n==161
        ps=[]
        for i in range(n):
            at=start+32*i;ps += [be(at),be(at+4)]
            arr,count=be(at+8),be(at+12);assert 0<=count<100
            ps += [be(arr+4*j) for j in range(count)]
        ps=[x for x in ps if x];assert len(ps)==755
        for p in ps:assert 0<p<len(d);raw(d,p).decode('utf8')
        return ps
    ps=ptrs(b);out,report=patch_strings(b,ps);assert ptrs(out)==ps
    return out,dict(report,active_refs=len(ps))
def patch_subtitles(b):
    out=bytearray(b);changed=0;changes={};compressed=[]
    for e in paris(b):
        d=e.decoded(b);s=d.decode('utf16')
        if OLD not in s:continue
        # The exact UTF-16 CSV consists of frame begin, frame end, translated text.
        rows=[r.split('\t',2) for r in s.splitlines() if r]
        assert all(len(r)==3 for r in rows)
        assert all(OLD not in '\t'.join(r[:2]) for r in rows)
        t=s.replace(OLD,NEW);d2=t.encode('utf16')
        assert len(d2)==len(d) and d2[:2]==d[:2]
        changed+=s.count(OLD);changes[e.name]=d2
        if not e.flags:out[e.offset:e.offset+len(d2)]=d2
        else:
            compressed.append(e.name);out.extend(b'\0'*(-len(out)%2048));pos=len(out);out.extend(d2)
            struct.pack_into('>4I',out,e.record,0,len(d2),len(d2),pos)
    out.extend(b'\0'*(-len(out)%2048)) if compressed else None
    new=paris(out);old=paris(b);assert len(new)==149
    for a,c in zip(old,new,strict=True):
        assert a.name==c.name and c.decoded(out)==changes.get(a.name,a.decoded(b))
    return bytes(out),{'scenes':len(changes),'referenced_utf16_occurrences':changed,'compressed_members_rebuilt':compressed}
def main():
 a=argparse.ArgumentParser();a.add_argument('--game',type=Path,required=True);a.add_argument('--out',type=Path);v=a.parse_args()
 rows={
 'data/db.ogre3/en/msg.bin':patch_armp,
 'data/db.ogre3/en/msg_replacer.bin':patch_armp,
 'data/db.ogre3/en/middle_file_reactive_obj_name.bin':lambda b:patch_armp(b,True),
 'data/scenario_en/mail.bin':patch_mail,
 'data/auth/subtitle.par':patch_subtitles,
 }
 result={}
 for rel,fn in rows.items():
    b=(v.game/rel).read_bytes();d,rep=fn(b);result[rel]=dict(rep,before=sha(b),after=sha(d))
    if v.out:
       p=v.out/rel;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(d)
 print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
