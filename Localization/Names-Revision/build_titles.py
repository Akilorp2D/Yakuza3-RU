import sys,pathlib,collections,io,random,math
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageFont
p=pathlib.Path(sys.argv[1]);g=p/'Graphics';out=g/'Candidate';out.mkdir(exist_ok=True)
from build_text_candidate import append_par,H
old={
 'hamasaki':['ГО ХАМАДЗАКИ','ГЛАВА СЕМЬИ ХАМАДЗАКИ,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ'],
 'kanda':['ЦУЁСИ КАНДА','ГЛАВА СЕМЬИ НИСИКИЯМЫ,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ'],
 'kashiwagi':['ОСАМУ КАСИВАГИ','КАПИТАН КЛАНА ТОДЗЁ,','ГЛАВА СЕМЬИ КАДЗАМЫ'],
 'majima':['ГОРО МАДЗИМА','ГЛАВА СЕМЬИ МАДЗИМЫ,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ'],
 'mine':['ЁСИТАКА МИНЭ','ГЛАВА СЕМЬИ ХАКУХО,','ВХОДЯЩЕЙ В КЛАН ТОДЗЁ']}
new={k:[s.replace('ХАМАДЗАКИ','ХАМАЗАКИ').replace('ТОДЗЁ','ТОДЖО').replace('ЦУЁСИ','ЦУЁШИ').replace('НИСИКИЯМЫ','НИШИКИЯМЫ').replace('КАСИВАГИ','КАШИВАГИ').replace('КАДЗАМЫ','КАЗАМЫ').replace('МАДЗИМ','МАДЖИМ').replace('ЁСИТАКА','ЙОШИТАКА') for s in v] for k,v in old.items()}
def components(im,y0,y1):
 pix=im.load();pts={(x,y) for y in range(y0,y1) for x in range(1024) if (lambda a:a[3]>160 and a[0]>a[1]*1.6 and a[0]>a[2]*1.6)(pix[x,y])};rs=[]
 while pts:
  a=pts.pop();q=[a];z={a}
  while q:
   x,y=q.pop()
   for t in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
    if t in pts:pts.remove(t);q.append(t);z.add(t)
  if len(z)>45:rs.append(z)
 return rs
def box(z):return min(x for x,y in z),min(y for x,y in z),max(x for x,y in z)+1,max(y for x,y in z)+1
def join_marks(rs):
 # Attach the detached diacritic above the corresponding glyph.
 for z in list(rs):
  x,y,a,b=box(z)
  if b-y>15 or len(z)>400:continue
  matches=[w for w in rs if w is not z and box(w)[1]>=b-3 and box(w)[1]-b<6 and min(a,box(w)[2])-max(x,box(w)[0])>5]
  if matches:matches[0].update(z);rs.remove(z)
 return sorted(rs,key=lambda z:box(z)[0])
lib={};images={};lines={}
for k,v in old.items():
 im=Image.open(g/f'ifc_jimaku_{k}.png').convert('RGBA');images[k]=im
 for idx,(s,(y0,y1)) in enumerate(zip(v,[(0,113),(113,176),(176,248)])):
  rs=join_marks(components(im,y0,y1));txt=s.replace(' ','')
  if len(rs)==len(txt)+1 and 'Ы' in txt:
   i=txt.index('Ы');rs[i].update(rs.pop(i+1))
  if len(rs)!=len(txt):raise ValueError((k,idx,len(rs),len(txt),txt))
  pairs=list(zip(txt,rs));lines[k,idx]=pairs
  for ch,z in pairs:
   xy=box(z);mask=Image.new('L',(xy[2]-xy[0],xy[3]-xy[1]));pix=mask.load()
   for x,y in z:pix[x-xy[0],y-xy[1]]=255
   lib.setdefault((ch,idx==0),[]).append((mask,xy))
def sample(ch,large):
 if (ch,large) in lib:return lib[ch,large][0][0].copy()
 if ch in ('Ж','Ш'):
  # Render missing letter shapes as a proper Cyrillic glyph, then distress the contour to match source.
  font=ImageFont.truetype(r'C:\Windows\Fonts\arialbi.ttf',180);bb=font.getbbox(ch);z=Image.new('L',(bb[2]-bb[0]+16,bb[3]-bb[1]+16));ImageDraw.Draw(z).text((8-bb[0],8-bb[1]),ch,font=font,fill=255,stroke_width=2);z=z.crop(z.getbbox());z=z.resize((max(5,int(z.width*.88)),z.height),Image.Resampling.LANCZOS);pad=8;src=Image.new('L',(z.width+2*pad,z.height+2*pad));src.paste(z,(pad,pad));dst=Image.new('L',src.size);sp=src.load();dp=dst.load();
  for y in range(5,src.height-5):
   for x in range(5,src.width-5):
    xx=round(x+2.9*math.sin(y*.19)+1.4*math.sin((x+y)*.43));yy=round(y+2.5*math.sin(x*.17)+1.3*math.sin((x-y)*.31));dp[x,y]=sp[xx,yy]
  return dst.crop(dst.getbbox())
 if (ch,not large) in lib:return lib[ch,not large][0][0].copy()
 raise ValueError(ch)
def make_line(k,i,s):
 pairs=lines[k,i];original=old[k][i]; baseline=max(box(z)[3] for ch,z in pairs if ch not in 'ДЩЦ,РЫ')
 # Reuse glyph masks from this exact line where possible, then same-size atlas glyphs.
 med=sorted([box(z)[3]-box(z)[1] for ch,z in pairs if ch not in ',ЁЙДЩЦР'])[len([1 for ch,z in pairs if ch not in ',ЁЙДЩЦР'])//2]; widths=[];glyphs=[]
 for ch in s:
  if ch==' ':glyphs.append(None);widths.append(round(med*.40));continue
  match=next((z for a,z in pairs if a==ch),None)
  if match is not None:
   x,y,r,b=box(match);mask=Image.new('L',(r-x,b-y));mp=mask.load()
   for xx,yy in match:mp[xx-x,yy-y]=255
   dy=y-baseline
  else:
   mask=sample(ch,i==0)
   ordinary=med
   if ch=='Й':ordinary=round(med*1.19)
   h=ordinary;w=round(mask.width*h/mask.height);mask=mask.resize((w,h),Image.Resampling.LANCZOS);dy=-h
   if ch=='Ш' and i==0:dy=-med
  glyphs.append((mask,dy));widths.append(mask.width+max(1,round(med*.055)))
 width=sum(widths);canvas=Image.new('L',(1024,256));pos=(1024-width)//2
 for one,w in zip(glyphs,widths):
  if one:
   mask,dy=one;canvas.paste(ImageChops.lighter(canvas.crop((pos,baseline+dy,pos+mask.width,baseline+dy+mask.height)),mask),(pos,baseline+dy))
  pos+=w
 # White outline and red brush core, like the source art. Preserve the source line's height.
 rowbox=canvas.getbbox();oldleft=min(box(z)[0] for _,z in pairs);oldright=max(box(z)[2] for _,z in pairs);maxwidth=oldright-oldleft
 if rowbox[2]-rowbox[0]>maxwidth:
  strip=canvas.crop(rowbox).resize((maxwidth,rowbox[3]-rowbox[1]),Image.Resampling.LANCZOS);canvas=Image.new('L',(1024,256));canvas.paste(strip,((1024-maxwidth)//2,rowbox[1]))
 outer=canvas.filter(ImageFilter.MaxFilter(5 if i else 7)).filter(ImageFilter.GaussianBlur(.35));canvas=canvas.filter(ImageFilter.GaussianBlur(.28));rgba=Image.new('RGBA',(1024,256),(245,242,242,0));rgba.putalpha(outer);fill=Image.new('RGBA',(1024,256),(115,16,16,0));fill.putalpha(canvas);rgba.alpha_composite(fill);return rgba
changed={}
for k,ss in new.items():
 im=images[k].copy()
 for i,(before,after) in enumerate(zip(old[k],ss)):
  if before==after:continue
  y0,y1=[(0,113),(113,176),(176,248)][i];im.paste((0,0,0,0),(0,y0,1024,y1));layer=make_line(k,i,after);im.alpha_composite(layer)
 im.save(out/f'ifc_jimaku_{k}.png');changed[k]=im
sheet=Image.new('RGB',(1024,280*5),(22,22,22));dd=ImageDraw.Draw(sheet)
for i,(k,im) in enumerate(changed.items()):sheet.paste(im,(0,i*280),im);dd.text((8,i*280+256),k,fill='white')
sheet.save(out/'preview.png');print('generated preview',list(new.items()))
