"""Apply hash-pinned DDS byte ranges to the exact previous manual editions, never to a live game."""
from pathlib import Path
import argparse,sys,hashlib,json,zipfile
H=lambda b:hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--repo',type=Path,required=True);p.add_argument('--input',type=Path,required=True);p.add_argument('--edition',choices=('default','polivanov'),required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert not a.out.exists();a.out.mkdir(parents=True)
 sys.path.insert(0,str(a.repo/'Localization/Names-Revision'));from par_reader import paris
 from build_text_candidate import append_par
 spec=json.loads((Path(__file__).parent/'graphic-names-patches.json').read_text('utf8'));patches=spec['patches'];report=[]
 def patch(old,plan,where):
  entries={e.name:e for e in paris(old)};q=bytearray(old);append={};direct={};allnew={}
  for n,k in plan.items():
   e=entries[n];src=e.decoded(old)
   if isinstance(k,dict):dst=patch(src,k,where+'::'+n)
   else:
    x=patches[k];assert H(src)==x['before'] and len(src)==x['size'];v=bytearray(src)
    for off,h in x['spans']:
     b=bytes.fromhex(h);assert 128<=off and off+len(b)<=len(v);v[off:off+len(b)]=b
    dst=bytes(v);assert H(dst)==x['after'] and dst[:128]==src[:128] and len(dst)==len(src)
   allnew[n]=dst
   if not e.flags and e.length==len(dst):q[e.offset:e.offset+e.length]=dst;direct[n]=dst
   else:append[n]=dst
  q=bytes(q);assert paris(q)==paris(old)
  for n,e in entries.items():
   assert e.raw(q)==(direct[n] if n in direct else e.raw(old))
  result=append_par(q,append);now={e.name:e for e in paris(result)};assert entries.keys()==now.keys()
  for n,e in entries.items():
   if n in allnew:assert now[n].decoded(result)==allnew[n]
   else:assert now[n]==e and e.raw(old)==now[n].raw(result)
  return result
 with zipfile.ZipFile(a.input) as z:
  for rel,plan in spec['plans'][a.edition].items():
   old=z.read(rel);assert H(old)==spec['root_hashes'][a.edition][rel],rel;new=patch(old,plan,rel);dst=a.out/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(new);assert H(dst.read_bytes())==H(new)
   report.append({'path':rel,'before_sha256':H(old),'after_sha256':H(new),'size_before':len(old),'size_after':len(new),'top_level_modified_members':len(plan)});print('ARCHIVE PASS',a.edition,rel,H(new),flush=True)
 (a.out/'GRAPHIC_RESOURCES_REPORT.json').write_text(json.dumps(report,indent=2),'utf8')
if __name__=='__main__':main()
