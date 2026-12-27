from build import *
import struct
from verify_final import parse_menu,u,raw
# Preserve every byte except confirmed text content. Only use same-size mapping.
def fix_text(d,o,t):
 s=t.encode();n=dash(t).encode();assert len(n)==len(s) and d[o:o+len(s)]==s
 if s!=n:d[o:o+len(s)]=n
 return n.decode()
def fix_table(d,member,tabref,plan):
 q=bytearray(d);n=struct.unpack_from('>I',d,4)[0];p=16+64*n;c=0
 for at,k,typ,count,vals,tail in fields(d):
  sz=struct.unpack_from('>I',d,at+56)[0];pos=p;new=[]
  for i,(prefix,s) in enumerate(vals):
   pos+=len(prefix);v=fix_text(q,pos,s)
   if v!=s:
    c+=1
    # Update old exact row reference, if present.
    if member.startswith('pause_en/'):
     for rr in plan.get('pause',{}).get('rows',[]):
      if rr['member']==member and rr['column']==k and rr['index']==i:
       assert bytes.fromhex(rr['after'])==s.encode();rr['after']=v.encode().hex()
   new.append((prefix,v));pos+=len(s.encode())+1
  if new!=vals:
   key=member+'::'+k
   if key in tabref:
    r=tabref[key];assert r['signature']==signature([(p.hex(),s) for p,s in vals])
    r['signature']=signature([(p.hex(),s) for p,s in new])
  p+=sz
 assert p==len(d)
 # Parse again and ensure only known text fields changed, IDs/tails preserved.
 aa=list(fields(d));bb=list(fields(q));assert len(aa)==len(bb)
 for a,b in zip(aa,bb):
  assert a[:4]==b[:4] and a[5]==b[5]
  assert [(p,dash(s)) for p,s in a[4]]==b[4]
 return bytes(q),c
def fix_armp(d,known_menu,plan):
 q=bytearray(d);seen=set();c=0
 if known_menu:
  refs=collections.defaultdict(list)
  for n,i,p,ptr,s in menu_rows(d):
   if '—'.encode() not in s and '–'.encode() not in s:continue
   t=s.decode();refs[ptr].append((n,i,p,t))
  for ptr,rows in refs.items():
   t=rows[0][3];assert all(x[3]==t for x in rows)
   fix_text(q,ptr,t);seen.add(ptr);c+=1
   for n,i,p,t in rows:
    for r in plan.get('menu',{}).get('rows',[]):
     if r['table']==n and r['row']==i:
      assert r['pointer']==p and bytes.fromhex(r['after'])==t.encode();r['after']=dash(t).encode().hex()
  aa=list(menu_rows(d));bb=list(menu_rows(q))
  for a,b in zip(aa,bb):
   assert a[:4]==b[:4]
   if a[3] in seen:assert b[4]==dash(a[4].decode()).encode()
   else:assert a==b
 else:
  # Narrow matcher for text table strings: require exact UTF8 mapped-Russian
  # C-string AND at least one aligned little endian reference to its start.
  candidates=set()
  for mark in ('—','–'):
   for m in re.finditer(re.escape(mark.encode()),d):
    ptr=d.rfind(b'\0',0,m.start())+1;end=d.find(b'\0',m.start())
    if end<0:continue
    try:t=d[ptr:end].decode()
    except UnicodeDecodeError:continue
    human=t.translate(dec)
    if not re.search('[А-Яа-яЁё]',human):continue
    ref=[x.start() for x in re.finditer(re.escape(ptr.to_bytes(4,'little')),d[:ptr]) if x.start()%4==0]
    if not ref:continue
    candidates.add(ptr)
  for ptr in sorted(candidates):
   end=d.index(0,ptr);t=d[ptr:end].decode();fix_text(q,ptr,t);c+=1;seen.add(ptr)
 return bytes(q),c
def fix_mail(d):
 # 161 messages, each 32-byte record; sender/subject plus vector of body segments.
 off,n,_,_=struct.unpack_from('>4I',d);assert off==16 and n==161
 refs=[]
 for i in range(n):
  at=off+32*i;s,b,p,c,*_=struct.unpack_from('>8I',d,at);assert p+4*c<=len(d)
  refs.extend((s,b));refs.extend(struct.unpack_from('>'+str(c)+'I',d,p) if c else ())
 refs=[p for p in refs if p];assert len(refs)==755
 q=bytearray(d);count=0
 for ptr in sorted(set(refs)):
  assert 0<ptr<len(d);t=d[ptr:d.index(0,ptr)].decode('utf8')
  if dash(t)!=t:fix_text(q,ptr,t);count+=1
 return bytes(q),count
def main():
 plan=read('verification-plan.json');tabref=read('table-reference.json');counts={};targets={}
 for rel,n in [('data/bootpar/boot_en.par','boot_en.par'),('data/pausepar/pause_en.par','pause_en.par')]:
  a=(P/n).read_bytes();ch={};total=0
  for e in paris(a):
   d=e.decoded(a)
   if not any(x.encode() in d for x in ('—','–')):continue
   q,c=fix_table(d,e.name,tabref,plan)
   if q!=d:ch[e.name]=q;total+=c
  b=append_par(a,ch);counts[rel]=total;targets[rel]=(a,b);(P/(n+'.polish')).write_bytes(b)
 for rel,n,k in [('data/db.ogre3/en/msg.bin','msg.bin',True),('data/db.ogre3/en/msg_replacer.bin','msg_replacer.bin',False),('data/scenario_en/mail.bin','mail.bin',None)]:
  a=(P/n).read_bytes();b,c=fix_mail(a) if k is None else fix_armp(a,k,plan);counts[rel]=c;targets[rel]=(a,b);(P/(n+'.polish')).write_bytes(b)
 save(PK/'table-reference.json',tabref);save(P/'plan-other.json',plan)
 save(P/'other-audit.json',{'counts':counts,'targets':{k:{'before':SHA(a),'after':SHA(b),'size':len(b)} for k,(a,b) in targets.items()}})
 print('OTHER',counts)
if __name__=='__main__':main()
