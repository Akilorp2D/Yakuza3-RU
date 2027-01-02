"""Normalize five proper names that the historic Polivanov payload left mixed.
Every replacement has equal encoded length and identical timing anchor positions.
Do not convert loanwords or non-Japanese names (sushi, matcha, sashimi, gin/Korean Jin).
"""
import collections,re,struct,hashlib
from pathlib import Path
def clean(changed,reports):
 import build_text_candidate as c
 from par_reader import paris
 from shop_parse import parse as shop_parse
 from shop_rebuild import rebuild_shop
 from dialogue_timing_qa import groups
 forms={
 '\u041a\u0430\u043c\u0443\u0440\u043e\u0447\u043e':'\u041a\u0430\u043c\u0443\u0440\u043e\u0442\u0451',
 '\u0425\u0430\u0446\u0443\u043c\u0430\u0447\u0438':'\u0425\u0430\u0446\u0443\u043c\u0430\u0442\u0438',
 '\u0423\u043c\u0430\u0447\u0438':'\u0423\u043c\u0430\u0442\u0438',
 '\u041a\u0443\u0431\u043e\u0447\u0438':'\u041a\u0443\u0431\u043e\u0442\u0438',
 '\u0428\u0438\u043e\u0440\u0438':'\u0421\u0438\u043e\u0440\u0438',
 }
 forms.update({a.upper():b.upper() for a,b in list(forms.items())})
 assert all(len(a)==len(b) and len(a.translate(c.ENC).encode())==len(b.translate(c.ENC).encode()) for a,b in forms.items())
 c.FORMS=forms;c.forms=forms
 c.PAT=re.compile(r'(?<![\u0410-\u042f\u0401\u0430-\u044f\u0451])(?:'+ '|'.join(re.escape(x) for x in sorted(forms,key=len,reverse=True))+r')(?![\u0410-\u042f\u0401\u0430-\u044f\u0451])')
 c.ENC8=re.compile(b'|'.join(re.escape(x.translate(c.ENC).encode()) for x in sorted(forms,key=len,reverse=True)))
 c.COUNTS.clear();c.CONTEXT.clear();c.BLOCKED.clear()
 results=[]
 def par_update(b,ed):
  # Prefer same-location replacement for uncompressed same-size members.
  q=bytearray(b);append={}
  for e in paris(b):
   if e.name not in ed:continue
   v=ed[e.name]
   if e.flags==0 and len(v)==e.length:q[e.offset:e.offset+e.length]=v
   else:append[e.name]=v
  q=bytes(q)
  if append:q=c.append_par(q,append)
  a={e.name:e for e in paris(b)};z={e.name:e for e in paris(q)}
  assert a.keys()==z.keys()
  for k,e in a.items():
   if k in ed:assert z[k].decoded(q)==ed[k]
   else:assert e==z[k] and e.raw(b)==z[k].raw(q)
  return q
 for rel,b in list(changed.items()):
  ed={}
  if rel=='data/effect.par':continue
  if rel.endswith('.par'):
   for e in paris(b):
    suffix=Path(e.name).suffix.lower();loc=rel+'/'+e.name
    if suffix not in ('.csv','.bin','.msg'):continue
    d=e.decoded(b)
    if rel=='data/auth/subtitle.par' and suffix=='.csv':new=c.subtitle(d,loc)
    elif not c.relevant(d):continue
    elif rel in ('data/bootpar/boot_en.par','data/pausepar/pause_en.par'):new=c.tbl(d,loc)
    elif rel=='data/wdr_par_en/wdr.par' and suffix=='.msg':new=c.message(d,e.name,loc)
    elif '/pac/' in e.name:new=c.pac(d,e.name,loc)
    elif '/shop/' in e.name:
     _,rs=shop_parse(d);news={i:c.change(v,loc+'::'+str(i)) for i,o,v in rs if o and c.change(v,loc,False)!=v};new=rebuild_shop(d,news)
    else:raise ValueError('unsupported matching member '+loc)
    if new!=d:
     assert len(new)==len(d),(loc,len(new),len(d))
     ed[e.name]=new
   q=par_update(b,ed)
  elif rel=='data/scenario_en/mail.bin':q=c.mail(b,rel)
  elif rel.startswith('data/db.ogre3/') and c.relevant(b):q=c.armp(b,rel)
  else:q=b
  if q!=b:
   assert not c.BLOCKED, c.BLOCKED
   changed[rel]=q
   h=hashlib.sha256(q).hexdigest()
   report=next(i for i in reports if i['path']==rel);report['pre_residual_cleanup']=report['sha256'];report['sha256']=h;report['size']=len(q);report['mode']+='; targeted same-length normalization of mixed historical proper names'
   results.append({'path':rel,'changed_members':len(ed),'prior_sha256':hashlib.sha256(b).hexdigest(),'final_sha256':h,'size':len(q)})
   print('CLEAN PROPER NAMES',rel,'members',len(ed),flush=True)
 assert not c.BLOCKED
 counts=[{'before':k[1],'after':k[2],'count':v,'resource':k[0]} for k,v in c.COUNTS.items()]
 return {'rewritten_unique_contexts':len(c.CONTEXT),'occurrences_in_unique_strings':sum(c.COUNTS.values()),'blocked':0,'resources':results,'counts':counts,'excluded_contexts':'Russian loanwords: sushi/matcha/sashimi/gin; non-Japanese name Jin (Korean)'}
