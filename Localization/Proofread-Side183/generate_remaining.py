import json,collections,sys
n,prefix,out=sys.argv[1:]
rs=list(map(json.loads,open('rows.jsonl')));d=json.load(open(f'reviewed-side{n}.json'));s={}
for v in d.values():
 if isinstance(v,dict):
  for a,c in v.get('scenes',{}).items():s[a]=max(s.get(a,0),c)
sc=collections.defaultdict(list)
for r in rs:
 if r['scene'].startswith(tuple(prefix.split(','))) and r['scene'] not in s: sc[r['scene']].append(r)
sel=[];rows=[]
for a,v in sc.items():
 if rows and len(rows)+len(v)>400:break
 sel.append(a);rows.extend(v)
g={}
for r in rows:g.setdefault((r['ja'],r['ru'],r['en']),[]).append(f"{r['scene']}:{r['offset']}")
out=[{'i':i,'ja':k[0],'ru':k[1],'en':k[2],'ids':v} for i,(k,v) in enumerate(g.items())];json.dump(out,open(sys.argv[3],'w'),ensure_ascii=False,indent=2);print(sel,len(rows),len(out))
