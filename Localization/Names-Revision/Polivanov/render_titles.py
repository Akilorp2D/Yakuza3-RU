from pathlib import Path
import math,json,io,hashlib
from PIL import Image,ImageChops,ImageFilter,ImageStat
import argparse
P=argparse.ArgumentParser()
P.add_argument('--names-revision',type=Path,required=True)
P.add_argument('--reference-hd-png',type=Path,required=True,help='Exact approved default HD PNG reference directory')
P.add_argument('--out',type=Path,required=True)
X=P.parse_args();N=X.names_revision.resolve();B=N/'Brush-Alphabet';out=X.out.resolve()
assert not out.exists() and not out.is_relative_to(N) and not out.is_relative_to(X.reference_hd_png.resolve())
out.mkdir(parents=True)
src=(B/'render_unified.py').read_text('utf8')
meta=json.loads((B/'glyphs.json').read_text('utf8'))
atlas={p.name.split('.')[0]:Image.open(p).convert('L') for p in (B/'Glyphs').glob('*.png')}
atlas={chr(int(k[2:],16)):v for k,v in atlas.items()}
from PIL import Image,ImageChops,ImageFilter
R=Image.Resampling.LANCZOS; H=300
def fit(m,w,h):return m.resize((max(1,int(round(w))),max(1,int(round(h)))),R)
def union(c,m,x,y):
 x=round(x);y=round(y);tmp=Image.new('L',c.size);tmp.paste(m,(x,y));return ImageChops.lighter(c,tmp)
# Same original brush compositor, replacing only square max filter with previous exact separable implementation.
def fast_max(im,r):
    # Separable exact square dilation in logarithmic number of C-backed Pillow operations.
    if r<=0:return im
    result=im
    for axis in (0,1):
        rem=r;step=1
        while rem:
            n=min(step,rem);w,h=result.size
            if (axis==0 and n>=w) or (axis==1 and n>=h):raise ValueError((n,w,h))
            left=Image.new('L',result.size);right=Image.new('L',result.size)
            if axis==0:
                left.paste(result.crop((n,0,w,h)),(0,0));right.paste(result.crop((0,0,w-n,h)),(n,0))
            else:
                left.paste(result.crop((0,n,w,h)),(0,0));right.paste(result.crop((0,0,w,h-n)),(0,n))
            result=ImageChops.lighter(ImageChops.lighter(result,left),right)
            rem-=n;step*=2
    return result
import random
code=src[src.index('S=4;RED='):src.index('texts=')]
code=code.replace('m.filter(ImageFilter.MaxFilter(2*round(edge*S)+1))','fast_max(m,round(edge*S))')
exec(code)
exec(src[src.index('texts='):src.index('for name,rows in texts.items():')])
# Russian names only, exact forward glossary names. Include all title inflections.
mapping={'\u0425\u0410\u041c\u0410\u0417\u0410\u041a\u0418':'\u0425\u0410\u041c\u0410\u0414\u0417\u0410\u041a\u0418','\u0422\u041e\u0414\u0416\u041e':'\u0422\u041e\u0414\u0417\u0401','\u0426\u0423\u0401\u0428\u0418':'\u0426\u0423\u0401\u0421\u0418','\u041d\u0418\u0428\u0418\u041a\u0418\u042f\u041c\u042b':'\u041d\u0418\u0421\u0418\u041a\u0418\u042f\u041c\u042b','\u041a\u0410\u0428\u0418\u0412\u0410\u0413\u0418':'\u041a\u0410\u0421\u0418\u0412\u0410\u0413\u0418','\u041a\u0410\u0417\u0410\u041c\u042b':'\u041a\u0410\u0414\u0417\u0410\u041c\u042b','\u041c\u0410\u0414\u0416\u0418\u041c\u0410':'\u041c\u0410\u0414\u0417\u0418\u041c\u0410','\u041c\u0410\u0414\u0416\u0418\u041c\u042b':'\u041c\u0410\u0414\u0417\u0418\u041c\u042b','\u0419\u041e\u0428\u0418\u0422\u0410\u041a\u0410':'\u0401\u0421\u0418\u0422\u0410\u041a\u0410'}
def convert(t):
 for a,b in mapping.items():t=t.replace(a,b)
 return t
def render(rows):
 image=Image.new('RGBA',(1024*S,256*S))
 for i,t in enumerate(rows):
  special='\u0419' in rows[0] or '\u0401' in rows[0]
  cap=([72,43,43] if special else [78,43,43])[i]
  m=render_line(t,cap,[68 if special else 54,142,201][i])
  layer=paint(m,2.3 if i==0 else 1.6,2.1 if i==0 else 1.8)
  image.alpha_composite(layer)
 return image.resize((2048,512),R)
audit=[]
for name,rows in texts.items():
 base=render(rows);gold=Image.open(X.reference_hd_png/f'ifc_jimaku_{name}.png').convert('RGBA')
 diff=ImageChops.difference(base,gold)
 assert (diff.getbbox(alpha_only=False) is None), (name,diff.getbbox(alpha_only=False),ImageStat.Stat(diff).mean)
 print('ORIGINAL HD PNG EXACT',name,flush=True)
 tr=[convert(t) for t in rows]; assert tr!=rows
 new=render(tr);alpha=new.getchannel('A');bb=alpha.getbbox();assert bb[0]>=4 and bb[2]<=2044 and bb[1]>=1 and bb[3]<=511,(name,bb)
 f=out/f'ifc_jimaku_{name}.png';new.save(f);audit.append({'name':name,'rows_default':rows,'rows_polivanov':tr,'bbox':bb,'reference_exact':True,'PNG_sha256':hashlib.sha256(f.read_bytes()).hexdigest()})
 print('ALT HD PNG',name,bb,flush=True)
(out/'TITLE_RENDER.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),'utf8')
