"""Audit UTF-8 encoded Cyrillic ц in the exact R3 boot/pause UI resources.

Dry run is the default. This never writes the game directory. Staging requires
an exact approved positive slot-probe report and a spec with the tested font SHA.
"""
from __future__ import annotations
import argparse, hashlib, json, re, struct, sys
from collections import Counter
from pathlib import Path
import ui_layout
ROOT=Path(__file__).resolve().parent
OLD='ï';NEW='Ö';ob=OLD.encode();nb=NEW.encode()
assert len(ob)==len(nb)==2
TARGETS={
 'data/bootpar/boot_en.par':'9424be0b07b4b4cd4aa51dd1ef695e414d47a7488fabbdeb50e8a032b595b56c',
 'data/pausepar/pause_en.par':'ebb34bcbea2acfb0af759f58002640298a0601a337ea9095368eda4af98c225c',
}
KEEP_REGIONAL={'pause_en/ability.bin','pause_en/substory.bin','pause_en/complete_armsshop.bin','pause_en/complete_shopeat.bin'}
CONTROL=re.compile(r'<[^<>\n\r]+>|\$\{[^{}\n\r]+\}|%(?:\d+\$)?(?:\d+)?[sdf]')
WORD=re.compile(r'[\wÀ-ÿ¡-¦]+',re.UNICODE)
CYR=re.compile(r'[А-Яа-яЁё]')
def sha(b):return hashlib.sha256(b).hexdigest()
def occurrences(b,needle=ob):
 start=0
 while (p:=b.find(needle,start))>=0:
  yield p
  start=p+len(needle)
def decoded_text_locations(b,tb):
 # Use the maintained table parser for type/row/prefix/tail semantics, then
 # independently map each parsed text value to its byte range.
 cols=list(tb.fields(b))
 p=16+64*len(cols)
 nd=struct.unpack_from('>I',b,4)[0]
 if nd!=len(cols):raise ValueError('column count mismatch')
 for hdr,c,t,count,vals,tail in cols:
  n=struct.unpack_from('>I',b,hdr+56)[0]
  q=p
  if t in (0,2):
   for j,(tag,text) in enumerate(vals):
    if b[q:q+len(tag)]!=tag:raise ValueError('index prefix mismatch')
    q+=len(tag)
    raw=text.encode('utf-8')
    if b[q:q+len(raw)+1]!=raw+b'\0':raise ValueError('string position mismatch')
    yield c,t,j,tag,q,raw,text
    q+=len(raw)+1
  if b[q:p+n]!=tail:raise ValueError('column tail mismatch')
  p+=n
 if p!=len(b):raise ValueError('table end mismatch')
def classify_text(raw,text,dec,other):
 covered=set()
 for m in CONTROL.finditer(text):covered.update(range(m.start(),m.end()))
 words={p:str(m[0]) for m in WORD.finditer(text) for p in range(m.start(),m.end())}
 raw_offset=0
 for i,c in enumerate(text):
  if c==OLD:
   if i in covered:why='control-token'
   elif not any(x in other for x in words.get(i,'')):why='ambiguous-no-other-encoded-Cyrillic-in-word'
   elif not CYR.search(text.translate(dec)):why='non-Cyrillic'
   else:why='encoded-Cyrillic-word'
   yield raw_offset,why,words.get(i,'').translate(dec)
  raw_offset+=len(c.encode('utf-8'))
 if raw_offset!=len(raw):raise ValueError('string byte count mismatch')
def scan_table(name,b,tb,dec,other):
 before=list(occurrences(b));after=list(occurrences(b,nb))
 info={'member':name,'raw_old_utf8_hits':len(before),'raw_new_utf8_hits':len(after),'occurrences':[],'existing_candidate_occurrences':[]}
 if not before and not after:return info,b
 gate=None
 if name in KEEP_REGIONAL:
  if name.endswith(('/ability.bin','/substory.bin')):
   ui_layout.legacy_rows(name.rsplit('/',1)[-1],b)
   gate='regional-CP932-untouched'
  else:
   ui_layout.legacy_rows(name.rsplit('/',1)[-1],b)
   gate='regional-default-untouched'
 elif b.startswith(b'DDS ') and name.lower().endswith('.dds'):
  gate='verified-DDS-binary'
 elif b.startswith(b'\x89PNG\r\n\x1a\n') and name.lower().endswith('.png'):
  gate='verified-PNG-binary'
 if gate is not None:
  info['occurrences']=[dict(offset=x,state=gate) for x in before]
  info['existing_candidate_occurrences']=[dict(offset=x,state=gate) for x in after]
  return info,b
 r=bytearray(b);found=set();changes=[]
 try:locations=list(decoded_text_locations(b,tb))
 except (ValueError,AssertionError,UnicodeError,struct.error,IndexError) as err:
  info['reason']=f'{type(err).__name__}: {err}'
  info['occurrences']=[dict(offset=x,state='unparsed-member') for x in before]
  info['existing_candidate_occurrences']=[dict(offset=x,state='unparsed-member') for x in after]
  return info,b
 after_found=set()
 for c,t,j,tag,q,raw,text in locations:
  if NEW in text:
   for x in occurrences(raw,nb):
    p=q+x;after_found.add(p)
    info['existing_candidate_occurrences'].append(dict(offset=p,state='existing-candidate-in-display-text',column=c,row=j,row_index_hex=tag.hex()))
  if OLD not in text:continue
  for x,state,word in classify_text(raw,text,dec,other):
   p=q+x
   if p not in before or p in found:raise ValueError('duplicate or absent hit')
   found.add(p)
   info['occurrences'].append(dict(offset=p,state=state,column=c,row=j,row_index_hex=tag.hex(),decoded_word=word))
   if state=='encoded-Cyrillic-word':
    r[p:p+len(ob)]=nb
    changes.append(p)
 for p in before:
  if p not in found:info['occurrences'].append(dict(offset=p,state='validated-non-string-binary-or-tail'))
 for p in after:
  if p not in after_found:info['existing_candidate_occurrences'].append(dict(offset=p,state='validated-non-string-binary-or-tail'))
 r=bytes(r)
 if changes:
  a1=list(decoded_text_locations(b,tb));a2=list(decoded_text_locations(r,tb))
  if len(a1)!=len(a2):raise ValueError('table rows changed')
  for x,y in zip(a1,a2,strict=True):
   if x[:5]!=y[:5]:raise ValueError('column, index or pointer changed')
   want=bytearray(x[5])
   for hit in changes:
    if x[4]<=hit<x[4]+len(want):want[hit-x[4]:hit-x[4]+len(ob)]=nb
   if bytes(want)!=y[5] or CONTROL.findall(x[6])!=CONTROL.findall(y[6]):raise ValueError('text or token beyond approved scope changed')
  allowed={p+x for p in changes for x in range(len(ob))}
  if len(r)!=len(b) or any(x!=y and i not in allowed for i,(x,y) in enumerate(zip(b,r))):
   raise ValueError('non-target binary changed')
  info.update(before_sha256=sha(b),after_sha256=sha(r),changed_occurrences=len(changes))
 return info,r
def patch_archive(b,old_entries,changes,par):
 r=bytearray(b);record_changes=set()
 for e in old_entries:
  if e.name not in changes:continue
  new=changes[e.name]
  if e.flags not in (0,0x80000000):raise ValueError(f'Unsupported entry flags on {e.name}')
  if len(new)!=e.length:raise ValueError(f'Member size changed: {e.name}')
  # Store patch as an appended raw member; original stored bytes and every
  # unaffected directory entry survive exactly.
  r.extend(b'\0'*((-len(r))%0x800))
  p=len(r);r.extend(new)
  struct.pack_into('>4I',r,e.record,0,len(new),len(new),p)
  record_changes.update(range(e.record,e.record+16))
 r.extend(b'\0'*((-len(r))%0x800))
 r=bytes(r)
 if any(a!=x and i not in record_changes for i,(a,x) in enumerate(zip(b,r))):raise ValueError('Unexpected archive change')
 new_entries=par.paris(r)
 if [e.name for e in new_entries]!=[e.name for e in old_entries]:raise ValueError('Archive paths changed')
 for e,n in zip(old_entries,new_entries,strict=True):
  if e.name in changes:
   if n.decoded(r)!=changes[e.name]:raise ValueError('Rebuilt member mismatch')
  elif e!=n or e.raw(b)!=n.raw(r):raise ValueError(f'Unchanged member mismatch: {e.name}')
 return r
def safety_gate(args):
 if not args.stage:return
 if not args.slot_result:raise ValueError('Staging requires --slot-result with verified positive in-game probe')
 p=json.loads(args.slot_result.read_text(encoding='utf-8-sig'))
 # Explicit decision should be authored only after actual visual QA. A hash
 # locks the decision to the exact slot candidate, not any other font.
 if p.get('result')!='PASS_IN_GAME' or p.get('old_char')!=OLD or p.get('new_char')!=NEW or not re.fullmatch('[a-f0-9]{64}',p.get('font_sha256','')):
  raise ValueError('No verified positive in-game slot probe decision')
 return p['font_sha256']
def run(args):
 base=args.base
 font_sha=safety_gate(args)
 if args.stage:
  candidate=args.font_candidate or args.game/'data/fontpar/font_hd_en.par'
  if sha(candidate.read_bytes())!=font_sha:raise ValueError('Candidate font hash differs from in-game slot test')
 glyph=json.loads((base/'glyphmap.json').read_text(encoding='utf-8'))
 if glyph.get('ц')!=OLD or NEW in glyph.values():raise ValueError('Glyph map is not exact expected baseline for this remap')
 other=set(glyph.values())-{OLD};dec=str.maketrans({v:k for k,v in glyph.items()})
 par,tb,_=ui_layout.get_parsers(base)
 result={'mode':'stage' if args.stage else 'dry-run','runtime':'NOT TESTED','old_slot':f'U+{ord(OLD):04X}','candidate_slot':f'U+{ord(NEW):04X}','files':{}}
 staged={}
 for path,h in TARGETS.items():
  b=(args.game/path).read_bytes()
  if sha(b)!=h:raise ValueError(f'Exact R3 preimage mismatch: {path}')
  ent=par.paris(b);infos=[];changes={}
  for e in ent:
   d=e.decoded(b)
   info,new=scan_table(e.name,d,tb,dec,other)
   if info['raw_old_utf8_hits'] or info['raw_new_utf8_hits']:infos.append(info)
   if d!=new:changes[e.name]=new
  totals=Counter(x['state'] for m in infos for x in m['occurrences'])
  candidate=Counter(x['state'] for m in infos for x in m['existing_candidate_occurrences'])
  result['files'][path]={'before_sha256':h,'stored_raw_old_utf8_hits':len(list(occurrences(b))), # compressed/raw and padding: audit only
                         'decoded_raw_old_utf8_hits':sum(m['raw_old_utf8_hits'] for m in infos),
                         'decoded_raw_new_utf8_hits':sum(m['raw_new_utf8_hits'] for m in infos),
                         'touched_members':len(changes),'resolved_states':dict(totals),'existing_candidate_states':dict(candidate),'members':infos}
  if args.stage:
   accepted={'encoded-Cyrillic-word','control-token','regional-CP932-untouched','regional-default-untouched','verified-DDS-binary','verified-PNG-binary','validated-non-string-binary-or-tail'}
   unresolved={k:v for k,v in totals.items() if k not in accepted}
   if unresolved:raise ValueError(f'Unresolved decoded hits in {path}: {unresolved}')
   # No releasable stage if new slot already used in unknown binary content.
   # It is kept intact and reported, not silently mapped in advance.
   unresolved_candidate={k:v for k,v in candidate.items() if k not in accepted}
   if unresolved_candidate:raise ValueError(f'Candidate slot already present in text or unknown data in {path}: {unresolved_candidate}')
   staged[path]=patch_archive(b,ent,changes,par) if changes else b
   result['files'][path]['after_sha256']=sha(staged[path])
 if args.out:
  args.out.mkdir(parents=True,exist_ok=True)
  (args.out/'remap-ui-audit.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
  for p,b in staged.items():(args.out/Path(p).name).write_bytes(b)
 print(json.dumps({p:{k:v for k,v in r.items() if k!='members'} for p,r in result['files'].items()},ensure_ascii=False,indent=2))
 return 0
def main():
 a=argparse.ArgumentParser(description=__doc__)
 a.add_argument('--game',type=Path,required=True)
 a.add_argument('--base',type=Path,default=ROOT/'base')
 a.add_argument('--out',type=Path)
 a.add_argument('--stage',action='store_true')
 a.add_argument('--slot-result',type=Path)
 a.add_argument('--font-candidate',type=Path)
 args=a.parse_args()
 if args.stage and not args.out:a.error('--stage requires an output directory')
 if args.out and (args.game.resolve()==args.out.resolve() or args.game.resolve() in args.out.resolve().parents):
  a.error('Output directory must be outside the game')
 try:return run(args)
 except (ValueError,OSError) as exc:print(str(exc),file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
