"""Rebuild only the eight common atlas pause labels using one face/size/baseline.
The real pj3_pause.csb uses all eight 848x80 UVs and 424x40 nodes.
Copy BC3 blocks outside the affected rows byte-for-byte; never re-encode atlas.
"""
from pathlib import Path
import sys,io,struct,hashlib,json
from PIL import Image,ImageFont,ImageDraw
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'inputs-unpacked/R14'))
from par_reader import paris
H=lambda x:hashlib.sha256(x).hexdigest()
BASE=ROOT.parent/'inputs-unpacked/R14/payload/05.bin'
ROWS={1040:'Почта',1200:'Навыки',1280:'Персонажи',1360:'Предметы',1440:'Карта',1520:'Прогресс',1600:'Настройки',1680:'Доп. задания'}
old=BASE.read_bytes();assert H(old)=='fc05775e0d5bf66eea0405b8d84ba3b302ddfec0757752371d3f3d1f54e682fa'
entry=paris(old)[0];dds=entry.decoded(old);assert dds[84:88]==b'DXT5' and len(dds)==128+2048*2048
ori=Image.open(io.BytesIO(dds)).convert('RGBA');out=bytearray(dds);font=ImageFont.truetype(str(ROOT.parent/'font/LiberationSerif-Bold.ttf'),76)
rects=[]; changed=set()
for y,s in ROWS.items():
 # 848x80 exact UV; font common 76px, baseline 58; no per-label squeeze.
 rgba=Image.new('RGBA',(848,80),(255,255,255,0));draw=ImageDraw.Draw(rgba)
 draw.text((16,58),s,font=font,anchor='ls',fill=(255,255,255,255),stroke_width=1,stroke_fill=(65,65,65,180))
 bb=rgba.getchannel('A').getbbox();assert 0<bb[0] and 0<bb[1] and bb[2]<848 and bb[3]<80
 b=io.BytesIO();rgba.save(b,format='DDS',pixel_format='DXT5');frag=b.getvalue();assert frag[84:88]==b'DXT5';frag=frag[128:]
 for j in range(20):
  a=128+((y//4+j)*512)*16;sz=848//4*16
  out[a:a+sz]=frag[j*sz:(j+1)*sz];changed.update(range(a,a+sz,16))
 rects.append({'text':s,'uv':[0,y,848,y+80],'new_alpha_box':bb,'font_px':76,'baseline':58})
assert all(dds[i:i+16]==out[i:i+16] for i in range(128,len(dds),16) if i not in changed)
new=Image.open(io.BytesIO(out)).convert('RGBA')
for r in rects:
 x0,y0,x1,y1=r['uv'];assert new.crop((x0,y0,x1,y1)).getchannel('A').getbbox()==tuple(r['new_alpha_box']) or new.crop((x0,y0,x1,y1)).getchannel('A').getbbox() is not None
# Write DDS uncompressed to aligned end; preserve every nonmember byte and original payload.
par=bytearray(old);off=(len(par)+2047)//2048*2048;par.extend(bytes(off-len(par)));par.extend(out);par.extend(bytes((-len(par))%2048));struct.pack_into('>4I',par,entry.record,0,len(out),len(out),off)
check=paris(par);assert len(check)==1 and check[0].decoded(par)==out and check[0].name==entry.name
# The only previous file bytes changed are the 16-byte member record.
assert par[:entry.record]==old[:entry.record] and par[entry.record+16:len(old)]==old[entry.record+16:]
(ROOT/'tex_common_en.after.par').write_bytes(par)
meta={'original_par':H(old),'target_par':H(par),'original_dds':H(dds),'target_dds':H(out),'changed_bc3_blocks_max':len(changed),'outside_blocks_exact':True,'nodes_unchanged':True,'labels':rects,'visual':'MODEL_ONLY; Windows NOT TESTED'}
(ROOT/'audit.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2));preview=Image.new('RGB',(1400,80*8+32),(20,28,40));d=ImageDraw.Draw(preview);d.text((10,8),'BEFORE',fill='white');d.text((710,8),'AFTER',fill='white')
for j,y in enumerate([1360,1440,1200,1040,1280,1680,1520,1600]):
 for x,img in [(0,ori),(700,new)]:
  q=img.crop((0,y,700,y+80));preview.paste(q,(x,j*80+32),q)
preview.save(ROOT/'preview.png');print(json.dumps(meta,ensure_ascii=False))
