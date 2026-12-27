"""Read-only source-backed color anchor analysis. No mutation."""
from pathlib import Path
import collections,json,re,sys
from par_reader import paris
from dialogue_timing_qa import groups,normalized,TAG,DEC
def by_scene(b):
 return {e.name.split('/')[-1][3:-4]:{r[0]:(r,c) for r,c in groups(e.decoded(b))} for e in paris(b) if '/msg/' in e.name}
def tags(t,mode):
 return [(m[0],len(normalized(t[:m.start()],mode))) for m in TAG.finditer(t) if m[0].startswith('<Color:')]
def cmds(c):
 return [(at,op,x&65535,y,z) for at,op,x,y,z in c if op>>16 in (0x0207,0x0208)]
def tag_pairs(t,c,mode):
 ts=tags(t,mode);cs=cmds(c)
 if len(ts)!=len(cs):return None
 for (tag,pos),(at,op,x,y,z) in zip(ts,cs):
  if tag=='<Color:Default>':
   if op!=0x02080000: return None
  elif tag[7:-1].isdigit():
   if op!=(0x02070000|int(tag[7:-1])):return None
  elif re.fullmatch(r'<Color:(?:[0-9]{1,3},){3}[0-9]{1,3}>',tag):
   red,green,blue,alpha=map(int,tag[7:-1].split(','))
   if max(red,green,blue,alpha)>255 or op!=0x020700ff or z!=((alpha<<24)|(red<<16)|(green<<8)|blue):return None
  else:return None
 return [(tag,pos,at,op,x,y,z) for (tag,pos),(at,op,x,y,z) in zip(ts,cs)]
def proof(scene,offset,t,c,mode,E,J):
 a=tag_pairs(t,c,mode)
 if not a:return None
 src=[]
 for dic in (E,J):
    rr,cc=dic.get(scene,{}).get(offset,(None,None))
    if rr is None:return None
    z=tag_pairs(rr[-1],cc,'all_sign')
    if z is None or any(pos!=x for tag,pos,at,op,x,y,z in z):return None
    src.append(z)
 def signature(a):return [(z[0],z[3],z[5],z[6]) for z in a]
 if not all(signature(a)==signature(s) for s in src):return None
 return {at:pos for tag,pos,at,op,x,y,z in a}
def main():
 E=by_scene(Path('en.par').read_bytes());J=by_scene(Path('ja.par').read_bytes());ref=json.load(open('b/timing-reference.json'));b=Path(sys.argv[1]).read_bytes()
 count=collections.Counter();confirmed=[];uncertain=[]
 for e in paris(b):
  if '/msg/' not in e.name:continue
  scene=e.name.split('/')[-1][3:-4]
  for r,c in groups(e.decoded(b)):
   if not r[-1]:continue
   t=r[-1].translate(DEC)
   if not tags(t,'all_sign') and not cmds(c):continue
   count['color_rows']+=1;mode=ref['mode_overrides'].get(e.name+':'+str(r[0]),'all_sign');a=tag_pairs(t,c,mode)
   if a is None:
    count['tag_command_mismatch']+=1;continue
   if all(pos==x for tag,pos,at,op,x,y,z in a):count['already_aligned']+=1;continue
   count['misaligned']+=1
   src=[]
   for dic in (E,J):
    rr,cc=dic.get(scene,{}).get(r[0],(None,None))
    if rr is None:break
    z=tag_pairs(rr[-1],cc,'all_sign')
    if z is None or any(pos!=x for tag,pos,at,op,x,y,z in z):break
    src.append(z)
   if len(src)==2 and all([(z[0],z[3],z[5],z[6]) for z in a]==[(z[0],z[3],z[5],z[6]) for z in s] for s in src):
    count['both_sources_prove']+=1
    confirmed.append({'scene':scene,'offset':r[0],'mode':mode,'text':t,'positions':[[tag,x,pos,at] for tag,pos,at,op,x,y,z in a]})
   else:
    count['not_proven']+=1;uncertain.append([scene,r[0],t])
 Path('color-anchor-report.json').write_text(json.dumps({'counts':count,'confirmed':confirmed,'uncertain':uncertain,'runtime':'NOT TESTED','status':'READ_ONLY'},ensure_ascii=False,indent=2));print(count)
if __name__=='__main__':main()
