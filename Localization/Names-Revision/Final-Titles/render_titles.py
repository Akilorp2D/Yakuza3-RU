import sys,pathlib,collections,io,math,random
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageFont
from itertools import groupby
p=pathlib.Path(sys.argv[1]);g=p/'Graphics';out=p/'Graphics-Reference'/'RestoreStyle-R5';out.mkdir(parents=True,exist_ok=True)
old={
 'hamasaki':['ГО ХАМАДЗАКИ','ГЛАВА СЕМЬИ ХАМАДЗАКИ,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ'],
 'kanda':['ЦУЁСИ КАНДА','ГЛАВА СЕМЬИ НИСИКИЯМЫ,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ'],
 'kashiwagi':['ОСАМУ КАСИВАГИ','КАПИТАН КЛАНА ТОДЗЁ,','ГЛАВА СЕМЬИ КАДЗАМЫ'],
 'majima':['ГОРО МАДЗИМА','ГЛАВА СЕМЬИ МАДЗИМЫ,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ'],
 'mine':['ЁСИТАКА МИНЭ','ГЛАВА СЕМЬИ ХАКУХО,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ']}
new={k:[s.replace('ХАМАДЗАКИ','ХАМАЗАКИ').replace('ТОДЗЁ','ТОДЖО').replace('ЦУЁСИ','ЦУЁШИ').replace('НИСИКИЯМЫ','НИШИКИЯМЫ').replace('КАСИВАГИ','КАШИВАГИ').replace('КАДЗАМЫ','КАЗАМЫ').replace('МАДЗИМ','МАДЖИМ').replace('ЁСИТАКА','ЙОШИТАКА') for s in v] for k,v in old.items()}
YB=[(0,113),(113,176),(176,248)]
def box(z):return min(x for x,y in z),min(y for x,y in z),max(x for x,y in z)+1,max(y for x,y in z)+1
def comps(im,y0,y1):
 pix=im.load();pts={(x,y) for y in range(y0,y1) for x in range(1024) if (lambda a:a[3]>160 and a[0]>a[1]*1.6 and a[0]>a[2]*1.6)(pix[x,y])};rs=[]
 while pts:
  a=pts.pop();q=[a];z={a}
  while q:
   x,y=q.pop()
   for t in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
    if t in pts:pts.remove(t);q.append(t);z.add(t)
  if len(z)>45:rs.append(z)
 for z in list(rs):
  x,y,a,b=box(z)
  if b-y>15 or len(z)>400:continue
  matches=[w for w in rs if w is not z and box(w)[1]>=b-3 and box(w)[1]-b<6 and min(a,box(w)[2])-max(x,box(w)[0])>5]
  if matches:matches[0].update(z);rs.remove(z)
 return sorted(rs,key=lambda z:box(z)[0])
# Assign every nonzero-alpha source pixel to the nearest red glyph. Preserve exact original RGBA, including fractional edge alpha and outline.
def split_line(im,txt,i):
 y0,y1=YB[i];rs=comps(im,y0,y1);chars=txt.replace(' ','')
 if len(rs)==len(chars)+1 and 'Ы' in chars:
  j=chars.index('Ы');rs[j].update(rs.pop(j+1))
 assert len(rs)==len(chars),(txt,len(rs),len(chars));labels={pt:j for j,z in enumerate(rs) for pt in z};front=list(labels);
 # Grow a nearest-label field across the source's outlines and shadows. 8-connected distance gives deterministic ties by red-core label.
 for _ in range(14):
  nxt=[]
  for x,y in front:
   j=labels[x,y]
   for xx,yy in ((x-1,y),(x+1,y),(x,y-1),(x,y+1),(x-1,y-1),(x+1,y-1),(x-1,y+1),(x+1,y+1)):
    if 0<=xx<1024 and y0<=yy<y1 and (xx,yy) not in labels:labels[xx,yy]=j;nxt.append((xx,yy))
  front=nxt
 pix=im.load();glyphs=[Image.new('RGBA',(1024,256)) for z in rs];gps=[a.load() for a in glyphs];missing=[]
 for y in range(y0,y1):
  for x in range(1024):
   v=pix[x,y]
   if not v[3]:continue
   j=labels.get((x,y))
   if j is None:j=min(range(len(rs)),key=lambda k:(max(0,box(rs[k])[0]-x,x-box(rs[k])[2]))**2+(max(0,box(rs[k])[1]-y,y-box(rs[k])[3]))**2)
   gps[j][x,y]=v
 assert len(missing)<12,(txt,len(missing));data=[]
 for ch,z,img in zip(chars,rs,glyphs):
  rect=img.getbbox();b=box(z);data.append({'char':ch,'im':img.crop(rect),'rect':rect,'core':b})
 return data
images={};lines={};library=collections.defaultdict(list)
for k,ss in old.items():
 im=Image.open(g/f'ifc_jimaku_{k}.png').convert('RGBA');images[k]=im
 for i,s in enumerate(ss):
  gg=split_line(im,s,i);lines[k,i]=gg
  for a in gg:library[a['char'],i==0].append(a)
def redmask(a):
 im=a['im'];m=Image.new('L',im.size);m.putdata([round(alpha*min(1,max(0,(r-g)/92))) for r,g,b,alpha in im.getdata()]);bb=m.getbbox();return m.crop(bb)
def sample(ch,big):return library[ch,big][0]
S=4
def upright(m,slope=.16):
 m=m.resize((m.width*S,m.height*S),Image.Resampling.LANCZOS);pad=round(m.height*slope);canvas=Image.new('L',(m.width+pad*2,m.height));canvas.paste(m,(pad,0));v=canvas.transform(canvas.size,Image.Transform.AFFINE,(1,-slope,pad*.5,0,1,0),Image.Resampling.BICUBIC);return v.crop(v.getbbox())
def italic(m,slope=.16):
 pad=round(m.height*slope);v=Image.new('L',(m.width+pad*2,m.height));v.paste(m,(pad,0));v=v.transform(v.size,Image.Transform.AFFINE,(1,slope,-pad*.5,0,1,0),Image.Resampling.BICUBIC);return v.crop(v.getbbox())
def synth(ch,big,h):
 if ch=='Ж':
  # Wide hand-lettered six-ended Ж. Diagonal stems are individually shaped,
  # with the same slant and stroke proportions as native Р/К/Х.
  size=100; m=Image.new('L',(144*4,110*4));draw=ImageDraw.Draw(m)
  polys=[[(60,4),(81,3),(58,103),(37,102)],
         [(15,6),(35,3),(67,49),(55,64),(44,48),(9,17)],
         [(109,3),(132,6),(122,21),(62,64),(52,47)],
         [(47,49),(65,56),(21,102),(0,101),(4,87)],
         [(60,46),(71,50),(112,90),(102,104),(80,100),(51,63)]]
  for poly in polys:draw.polygon([(round((x+4)*4),round(y*4)) for x,y in poly],fill=255)
  # Match imperfect brush edges, not waves: small smoothly correlated displacements.
  rng=random.Random(9217+1046); w,h0=m.size; step=18; noise=[]
  for _ in range(2):
   z=Image.new('L',(w//step+2,h0//step+2));z.putdata([rng.randrange(256) for _ in range(z.width*z.height)]);noise.append(z.resize(m.size,Image.Resampling.BICUBIC).load())
  a=m.load();v=Image.new('L',m.size);b=v.load()
  for y in range(h0):
   for x in range(w):b[x,y]=a[min(w-1,max(0,round(x+(noise[0][x,y]-127)*.080))),min(h0-1,max(0,round(y+(noise[1][x,y]-127)*.080))) ]
  m=v.crop(v.getbbox());m=m.resize((round(m.width*.91),m.height),Image.Resampling.LANCZOS)
 elif ch in ('Ш','Й'):
  # A single proper glyph, rendered at high resolution, then a soft, nonperiodic
  # contour variation of the same magnitude as the previous brush lettering.
  font=ImageFont.truetype(r'C:\Windows\Fonts\arialbi.ttf',220);bb=font.getbbox(ch);m=Image.new('L',(bb[2]-bb[0]+32,bb[3]-bb[1]+32));ImageDraw.Draw(m).text((16-bb[0],16-bb[1]),ch,font=font,fill=255,stroke_width=5);m=m.crop(m.getbbox())
  if ch=='Й':h=round(h*1.17)
  ratio={'Ж':.94,'Ш':.96,'Й':.72}[ch];w=round(h*ratio);m=m.resize((w*S,h*S),Image.Resampling.LANCZOS);pad=6*S;z=Image.new('L',(m.width+2*pad,m.height+2*pad));z.paste(m,(pad,pad));rng=random.Random(9217+ord(ch));step=6*S;nx=math.ceil(z.width/step)+1;ny=math.ceil(z.height/step)+1;nodes={}
  for iy in range(ny):
   for ix in range(nx):nodes[ix,iy]=(rng.uniform(-1.8,1.8)*S,rng.uniform(-1.8,1.8)*S)
  mesh=[]
  for iy in range(ny-1):
   for ix in range(nx-1):
    x0=ix*step;y0=iy*step;x1=min((ix+1)*step,z.width);y1=min((iy+1)*step,z.height)
    if x0>=x1 or y0>=y1:continue
    quad=[]
    for x,y,k in ((x0,y0,(ix,iy)),(x0,y1,(ix,iy+1)),(x1,y1,(ix+1,iy+1)),(x1,y0,(ix+1,iy))):dx,dy=nodes[k];quad.extend((x+dx,y+dy))
    mesh.append(((x0,y0,x1,y1),tuple(quad)))
  m=z.transform(z.size,Image.Transform.MESH,mesh,Image.Resampling.BICUBIC)
  # Small irregular nicks and soft brush swell, not a periodic waveform. 4x masks
  # are resampled only once for the final texture, keeping smooth subpixel edges.
  w,h0=m.size;noise1=Image.new('L',(max(2,w//(3*S)),max(2,h0//(3*S))));noise2=noise1.copy();noise1.putdata([rng.randrange(256) for _ in range(noise1.width*noise1.height)]);noise2.putdata([rng.randrange(256) for _ in range(noise2.width*noise2.height)]);nx=noise1.resize((w,h0),Image.Resampling.BICUBIC).load();ny=noise2.resize((w,h0),Image.Resampling.BICUBIC).load();src=m.load();warp=Image.new('L',m.size);dst=warp.load()
  for y in range(5,h0-5):
   for x in range(5,w-5):dst[x,y]=src[min(w-1,max(0,round(x+(nx[x,y]-127)*S*.008))),min(h0-1,max(0,round(y+(ny[x,y]-127)*S*.008))) ]
  m=warp.crop(warp.getbbox())
 else:
  a=sample(ch,big) if (ch,big) in library else sample(ch,not big);z=redmask(a);m=z.resize((z.width*S,z.height*S),Image.Resampling.LANCZOS)
 # Render outlines at oversampled resolution. Source outline is thinner than the previous candidate; use 1.4px small, 2.2px top.
 m=m.crop(m.getbbox());w=round(m.width*h/m.height);m=m.resize((w*S,h*S),Image.Resampling.LANCZOS);pad=5*S;fill=Image.new('L',(m.width+2*pad,m.height+2*pad));fill.paste(m,(pad,pad));rad=round((2.1 if big else 1.35)*S);outer=fill.filter(ImageFilter.MaxFilter(2*rad+1));shadow=outer.filter(ImageFilter.MaxFilter(2*S+1));base=Image.new('RGBA',fill.size,(31,18,18,0));base.putalpha(shadow.point(lambda a:round(a*.40)));white=Image.new('RGBA',fill.size,(244,239,239,0));white.putalpha(outer);base.alpha_composite(white);red=Image.new('RGBA',fill.size,(115,16,16,0));red.putalpha(fill);base.alpha_composite(red);base=base.resize((base.width//S,base.height//S),Image.Resampling.LANCZOS);return base.crop(base.getbbox())
import difflib
def compose(k,i,before,after):
 gg=lines[k,i];big=i==0;oldchars=before.replace(' ','');newchars=after.replace(' ','');med=sorted(a['core'][3]-a['core'][1] for a in gg if a['char'] not in ',ЁЙДЩЦР')[len([1 for a in gg if a['char'] not in ',ЁЙДЩЦР'])//2];base=max(a['core'][3] for a in gg if a['char'] not in 'ДЩЦ,РЫ')
 mapped={};deleted={};
 for tag,x,y,a,b in difflib.SequenceMatcher(None,oldchars,newchars,autojunk=False).get_opcodes():
  if tag=='equal':
   for z in range(y-x):mapped[a+z]=gg[x+z]
  elif tag=='replace':
   for z in range(b-a):deleted[a+z]=gg[min(x+z,y-1)] if y>x else None
 tokens=[];idx=0
 for ch in after:
  if ch==' ':tokens.append(None);continue
  if idx in mapped:a=mapped[idx];im=a['im'];rect=a['rect'];core=a['core'];tokens.append((im,rect[1],core[0]-rect[0],core[2]-core[0]))
  elif ch in ('Ж','Ш','Й'):
   im=synth(ch,big,med);core=redmask({'im':im});r0=max(2,(im.width-core.width)//2);dy=base-im.height+3;tokens.append((im,dy,r0,core.width))
  else:
   a=next((x for x in gg if x['char']==ch),None) or (sample(ch,big) if (ch,big) in library else None)
   if a:im=a['im'];rect=a['rect'];core=a['core'];tokens.append((im,base-(core[3]-rect[1]),core[0]-rect[0],core[2]-core[0]))
   else:im=synth(ch,big,med);tokens.append((im,base-im.height+3,3,im.width-6))
  idx+=1
 gap=max(1,round(med*.080));wordgap=round(med*.37);width=sum(wordgap if t is None else t[3]+gap for t in tokens)-gap;pos=(1024-width)//2;row=Image.new('RGBA',(1024,256))
 for t in tokens:
  if t is None:pos+=wordgap;continue
  im,y,off,w=t;row.alpha_composite(im,(pos-off,y));pos+=w+gap
 return row
res={}
for k,ss in new.items():
 im=images[k].copy()
 for i,(before,after) in enumerate(zip(old[k],ss)):
  if before==after:continue
  y0,y1=YB[i];im.paste((0,0,0,0),(0,y0,1024,y1));im.alpha_composite(compose(k,i,before,after))
 im.save(out/f'ifc_jimaku_{k}.png');res[k]=im
sheet=Image.new('RGB',(1024,280*5),(35,35,35));d=ImageDraw.Draw(sheet)
for i,(k,im) in enumerate(res.items()):sheet.paste(im,(0,i*280),im);d.text((8,i*280+256),k,fill='white')
sheet.save(out/'preview.png');print('Source RGBA preserved for existing glyphs; preview only')
