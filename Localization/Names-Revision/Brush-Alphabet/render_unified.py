"""Full Cyrillic brush lettering based on Edo SZ, with individually designed Cyrillic strokes.
Texture rendering uses a single outline and soft black shadow per line, not per-glyph patchwork.
"""
from PIL import Image,ImageDraw,ImageFont,ImageChops,ImageFilter
from pathlib import Path
import sys,math,json,collections
p=Path(sys.argv[1]);out=p/'BrushAlphabet'/'Unified-R5';out.mkdir(exist_ok=True)
H=300; PAD=90; font=ImageFont.truetype(str(p/'BrushAlphabet'/'edosz.ttf'),530)
R=Image.Resampling.LANCZOS; B=Image.Resampling.BICUBIC
SLANT=.30

def crop(m):return m.crop(m.getbbox())
def fit(m,w,h):return m.resize((max(1,int(round(w))),max(1,int(round(h)))),R)
def shear(m,s):
 w,h=m.size;pad=math.ceil(abs(s)*h)+4;z=Image.new('L',(w+2*pad,h));z.paste(m,(pad,0));return crop(z.transform(z.size,Image.Transform.AFFINE,(1,s,-s*h/2,0,1,0),B))
def raw(ch):
 box=font.getbbox(ch);m=Image.new('L',(box[2]-box[0]+30,box[3]-box[1]+30));ImageDraw.Draw(m).text((15-box[0],15-box[1]),ch,font=font,fill=255);return crop(m)
def close(m,n=5):return m.filter(ImageFilter.MaxFilter(n)).filter(ImageFilter.MinFilter(n))
latin={}
for ch in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789':
 m=raw(ch);m=shear(m,-SLANT);m=fit(m,m.width*H/m.height,H);z=Image.new('L',(m.width+18,m.height+18));z.paste(m,(9,9));z=close(z,19).filter(ImageFilter.MaxFilter(13));latin[ch]=crop(z)
# A natural vertical brush stroke, with the original Edo edge texture and tapered ends.
brush=latin['I']; brush=close(brush,9)
def canvas(w):return Image.new('L',(round(w*H)+2*PAD,H+2*PAD))
def union(c,m,x,y):
 x=round(x);y=round(y);tmp=Image.new('L',c.size);tmp.paste(m,(x,y));return ImageChops.lighter(c,tmp)
def put(c,m,x,y,w,h):return union(c,fit(m,w*H,h*H),PAD+x*H,PAD+y*H)
def stroke(c,x1,y1,x2,y2,t=.20):
 dx=(x2-x1)*H;dy=(y2-y1)*H;length=math.hypot(dx,dy);m=fit(brush,t*H*1.53,length+t*H*.38);ang=math.degrees(math.atan2(dx,dy));m=m.rotate(ang,resample=B,expand=True);cx=PAD+(x1+x2)*H/2;cy=PAD+(y1+y2)*H/2;return union(c,m,cx-m.width/2,cy-m.height/2)
def strokes(w,coords):
 c=canvas(w)
 for a in coords:c=stroke(c,*a)
 return c
# Base glyphs use the original font's exact outlines. Glyphs without a Latin equivalent are drawn with native brush strokes.
base={'А':'A','В':'B','Е':'E','К':'K','М':'M','Н':'H','О':'O','Р':'P','С':'C','Т':'T','У':'Y','Х':'X','З':'3'}
glyph={}
for ch,lat in base.items():
 m=latin[lat]; c=canvas(m.width/H);glyph[ch]=put(c,m,0,0,m.width/H,1)
# For the lower bowl of Б, Ь, Ъ, Ы use the genuine Edo B bowl (not an unrelated font).
bowl=latin['B'].crop((0,round(latin['B'].height*.48),latin['B'].width,latin['B'].height));bowl=crop(bowl)
def soft(w=.72):
 c=strokes(w,[(.12,.06,.12,.91,.22)]);return put(c,bowl,.03,.43,w-.05,.56)
glyph['Ь']=soft();glyph['Б']=stroke(soft(),.10,.10,.65,.10,.22)
glyph['Ъ']=stroke(soft(.78),-.10,.10,.17,.10,.20)
glyph['Ы']=stroke(soft(.64),.87,.06,.86,.92,.22)
glyph['Г']=strokes(.65,[(.13,.09,.13,.92,.23),(.12,.10,.62,.10,.22)])
glyph['Д']=strokes(.94,[(.17,.85,.39,.09,.20),(.37,.10,.69,.10,.22),(.68,.08,.68,.88,.23),(.04,.89,.86,.89,.20),(.06,.89,.06,1.10,.18),(.84,.89,.84,1.10,.18)])
glyph['Л']=strokes(.77,[(.07,.91,.33,.11,.21),(.31,.10,.63,.10,.21),(.63,.08,.63,.92,.24)])
glyph['П']=strokes(.78,[(.10,.10,.10,.92,.23),(.10,.10,.67,.10,.22),(.67,.10,.67,.92,.23)])
glyph['И']=strokes(.80,[(.10,.07,.10,.92,.22),(.10,.90,.68,.09,.21),(.69,.07,.69,.92,.23)])
glyph['Ж']=strokes(1.13,[(.56,.07,.55,.92,.22),(.11,.08,.56,.47,.19),(.99,.08,.56,.47,.19),(.06,.92,.56,.47,.22),(.99,.91,.56,.47,.22)])
glyph['Ф']=strokes(.92,[(.45,-.04,.45,1.05,.23)]);glyph['Ф']=put(glyph['Ф'],latin['O'],.00,.16,.91,.68)
glyph['Ц']=strokes(.78,[(.10,.07,.10,.91,.23),(.67,.07,.67,.91,.23),(.10,.91,.68,.91,.22),(.68,.91,.68,1.12,.18)])
glyph['Ч']=strokes(.75,[(.10,.06,.10,.50,.23),(.10,.47,.35,.58,.21),(.35,.58,.65,.49,.21),(.65,.06,.65,.92,.23)])
glyph['Ш']=strokes(1.09,[(.10,.06,.10,.91,.23),(.53,.06,.53,.91,.23),(.97,.06,.97,.91,.23),(.10,.91,.97,.91,.22)])
glyph['Щ']=stroke(glyph['Ш'],.97,.91,.97,1.12,.18)
glyph['Э']=put(canvas(.77),latin['C'].transpose(Image.Transpose.FLIP_LEFT_RIGHT),0,0,.77,1);glyph['Э']=stroke(glyph['Э'],.30,.48,.68,.48,.18)
glyph['Ю']=strokes(1.12,[(.11,.07,.11,.92,.23),(.11,.48,.46,.48,.20)]);glyph['Ю']=put(glyph['Ю'],latin['O'],.36,0,.76,1)
glyph['Я']=put(canvas(.83),latin['R'].transpose(Image.Transpose.FLIP_LEFT_RIGHT),0,0,.83,1)
# Diacritics use native brush shape (two dabs / a visibly curved breve).
glyph['Ё']=glyph['Е'].copy();glyph['Ё']=put(glyph['Ё'],raw('.'),.15,-.20,.17,.13);glyph['Ё']=put(glyph['Ё'],raw('.'),.47,-.20,.17,.13)
glyph['Й']=glyph['И'].copy();u=latin['U'].crop((0,round(latin['U'].height*.51),latin['U'].width,latin['U'].height));glyph['Й']=put(glyph['Й'],crop(u),.23,-.25,.36,.19)
ALPH='АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ';assert set(glyph)==set(ALPH)
for ch in '0123456789':
 m=latin[ch];glyph[ch]=put(canvas(m.width/H),m,0,0,m.width/H,1)
for ch in ',.!?:-':
 m=raw(ch);h=.21 if ch in ',.' else (.39 if ch in ':-' else .96);y=.86 if ch==',' else .79 if ch=='.' else .31 if ch=='-' else .25 if ch==':' else 0;w=m.width/m.height*h;glyph[ch]=put(canvas(w),m,0,y,w,h)
# Shear the entire character on its fixed baseline. No clipping / synthetic periodic noise.
# Direct affine keeps the cap-height reference and accent/descender positions.
meta={};atlas={}
for ch,c in glyph.items():
 w,h=c.size;z=Image.new('L',(w+2*PAD,h));z.paste(c,(PAD,0));v=z.transform(z.size,Image.Transform.AFFINE,(1,(.36),-(.36)*(PAD+H),0,1,0),B);rect=v.getbbox();mask=v.crop(rect);assert mask.width>0 and mask.height>0;atlas[ch]=mask;meta[ch]={'top':rect[1]-PAD,'bottom':rect[3]-PAD,'width':mask.width,'height':mask.height}
# Lowercase Cyrillic is intentionally small-caps mapped to the same brush shapes (the game's cards use uppercase).
for ch in ALPH:atlas[ch.lower()]=atlas[ch];meta[ch.lower()]=dict(meta[ch])
for ch in atlas:
 assert atlas[ch].getbbox() and atlas[ch].width>3
# Layout at 4x native resolution, preserve common baseline and native nominal line heights.
S=4;RED=(115,16,16);WHITE=(235,235,235)
def render_line(text,cap,center_y,maxwidth=950):
 # Slight negative spacing, like stock lettering; keep letters visibly separated.
 scale=cap*S/H; items=[]; cursor=8*S; previous=None; top=round(center_y*S-cap*S/2); clearance=round((5.5 if cap>60 else 3.9)*S)
 for ch in text:
  if ch==' ':
   cursor+=round(cap*.32*S);previous=None;continue
  m=atlas[ch];r=meta[ch];g=fit(m,m.width*scale,m.height*scale); yy=top+round(r['top']*scale);edge={}
  for y in range(g.height):
   bb=g.crop((0,y,g.width,y+1)).point(lambda a:255 if a>110 else 0).getbbox()
   if bb:edge[yy+y]=(bb[0],bb[2])
  x=cursor
  if previous is not None:
   px,pedge,pw=previous; common=edge.keys()&pedge.keys()
   if common:
    x=max(px+round(.15*cap*S),max(px+pedge[y][1]-edge[y][0]+clearance for y in common))
  items.append((g,x,yy));cursor=x+g.width;previous=(x,edge,g.width)
 width=max(x+g.width for g,x,y in items)+8*S
 base=Image.new('L',(width,256*S));
 for g,x,y in items:base=union(base,g,x,y)
 x0,y0,x1,y1=base.getbbox();strip=base.crop((x0,0,x1,256*S));
 if strip.width>maxwidth*S:strip=fit(strip,maxwidth*S,256*S)
 m=Image.new('L',(1024*S,256*S));m.paste(strip,((1024*S-strip.width)//2,0));return m

def paint(m,edge,shadow_sigma):
 # Combine shadow from the whole line, then white stroke and red core. No per-letter box artifacts.
 rect=m.getbbox();pad=round((edge+shadow_sigma*4+2)*S);bounds=(max(0,rect[0]-pad),max(0,rect[1]-pad),min(m.width,rect[2]+pad),min(m.height,rect[3]+pad)); orig=m.size;m=m.crop(bounds)
 outer=m.filter(ImageFilter.MaxFilter(2*round(edge*S)+1));shadow=outer.filter(ImageFilter.GaussianBlur(shadow_sigma*S));shadow=shadow.point(lambda a:round(a*.72));
 layer=Image.new('RGBA',m.size,(0,0,0,0));layer.putalpha(shadow);white=Image.new('RGBA',m.size,WHITE+(0,));white.putalpha(outer);layer.alpha_composite(white);red=Image.new('RGBA',m.size,RED+(0,));red.putalpha(m);layer.alpha_composite(red);result=Image.new('RGBA',orig);result.paste(layer,bounds[:2]);return result

texts={
 'hamasaki':['ГО ХАМАЗАКИ','ГЛАВА СЕМЬИ ХАМАЗАКИ,','ВХОДЯЩЕЙ В КЛАН ТОДЖО'],
 'kanda':['ЦУЁШИ КАНДА','ГЛАВА СЕМЬИ НИШИКИЯМЫ,','ВХОДЯЩЕЙ В КЛАН ТОДЖО'],
 'kashiwagi':['ОСАМУ КАШИВАГИ','КАПИТАН КЛАНА ТОДЖО,','ГЛАВА СЕМЬИ КАЗАМЫ'],
 'majima':['ГОРО МАДЖИМА','ГЛАВА СЕМЬИ МАДЖИМЫ,','ВХОДЯЩЕЙ В КЛАН ТОДЖО'],
 'mine':['ЙОШИТАКА МИНЭ','ГЛАВА СЕМЬИ ХАКУХО,','ВХОДЯЩЕЙ В КЛАН ТОДЖО']}
for name,rows in texts.items():
 image=Image.new('RGBA',(1024*S,256*S));
 for i,t in enumerate(rows):
  cap=([72,43,43] if ('Й' in rows[0] or 'Ё' in rows[0]) else [78,43,43])[i];m=render_line(t,cap,[68 if ('Й' in rows[0] or 'Ё' in rows[0]) else 54,142,201][i]);layer=paint(m,2.3 if i==0 else 1.6,2.1 if i==0 else 1.8);image.alpha_composite(layer)
 image2=image.resize((2048,512),R);hd=out/'HD';hd.mkdir(exist_ok=True);image2.save(hd/f'ifc_jimaku_{name}.png');image=image.resize((1024,256),R);assert image.getbbox()[1]>0 and image.getbbox()[3]<256,(name,image.getbbox());image.save(out/f'ifc_jimaku_{name}.png')
# Alphabet sheet includes each uppercase glyph plus digits; a visible reference grid is not a game asset.
show=Image.new('RGB',(1400,((len(ALPH)+9)//10+1)*165),(40,40,40));d=ImageDraw.Draw(show);label=ImageFont.truetype(r'C:\Windows\Fonts\arial.ttf',20)
for i,ch in enumerate(ALPH+'0123456789'):
 x=(i%10)*140;y=(i//10)*165;m=atlas[ch];r=meta[ch];scale=80/H;z=fit(m,m.width*scale,m.height*scale);b=Image.new('L',(140,130));b.paste(z,((140-z.width)//2,28+round(r['top']*scale)));edge=b.filter(ImageFilter.MaxFilter(5));d.rectangle((x,y,x+139,y+164),outline=(80,80,80));show.paste(WHITE,(x,y,x+140,y+130),edge);show.paste(RED,(x,y,x+140,y+130),b);d.text((x+58,y+137),ch,font=label,fill='white')
show.save(out/'Brush-Cyrillic-Alphabet.png'); glyphdir=out/'Glyphs';glyphdir.mkdir(exist_ok=True);
for ch in ALPH+'0123456789,.!?:-':atlas[ch].save(glyphdir/f'U+{ord(ch):04X}.png');
(out/'glyphs.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2),encoding='utf-8');print('GLYPH COVERAGE',len(ALPH),'upper',len(ALPH),'lower',10,'digits',6,'punctuation')
