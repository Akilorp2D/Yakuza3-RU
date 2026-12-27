import json,hashlib,sys
from pathlib import Path
P=Path;sha=lambda b:hashlib.sha256(b).hexdigest()
b=bytearray(P('a/payload/01.bin').read_bytes())
x=json.loads(P('d/plan.json').read_text());assert sha(b)==x['before']
for r in x['members']:
 o=r['offset'];n=r['old_length'];new=P('d',r['payload']).read_bytes()
 assert sha(b[o:o+n])==r['old_sha'] and sha(new)==r['new_sha'] and len(new)==r['new_length']
 b[o:o+n]=new+bytes(n-len(new));p=r['record'];assert b[p:p+16].hex()==r['table_before'];b[p:p+16]=bytes.fromhex(r['table_after'])
assert sha(b)==x['after'];print('popup',sha(b))
x=json.loads(P('e/plan.json').read_text());assert sha(b)==x['before']
for r in x['patches']:
 o=r['offset'];a=bytes.fromhex(r['before']);z=bytes.fromhex(r['after']);assert b[o:o+len(a)]==a and len(a)==len(z);b[o:o+len(a)]=z
assert sha(b)==x['after'];print('trainee',sha(b))
for root,ver in [('c','r2'),('b','fixed')]:
 x=next(t for t in json.loads(P(root,'plan.json').read_text())['targets'] if t['path']=='data/wdr_par_en/wdr.par')
 assert sha(b)==x['sha']['base']
 for r in x['patches']:
  o=r['offset'];n=r['size'];a,z=[P(root,r['variants'][k]['file']).read_bytes() for k in ('base',ver)];assert b[o:o+n]==a and len(a)==len(z)==n;b[o:o+n]=z
 assert sha(b)==x['sha'][ver];print(root,sha(b))
P('current.par').write_bytes(b)
