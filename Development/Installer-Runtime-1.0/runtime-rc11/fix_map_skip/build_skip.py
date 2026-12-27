import sys,hashlib,struct,json
from pathlib import Path
from io import BytesIO
from PIL import Image,ImageDraw,ImageFont,ImageFilter
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'italic_audit'))
from par import paris
H=lambda b:hashlib.sha256(b).hexdigest()
root=Path(__file__).resolve().parent
src=root.parent/'combined_1_10/base/data/2d/sprite_en.par'
b=src.read_bytes()
assert H(b)=='e3b46a5ebcb9292ddc22980c511015c050dcf61dc3f14271c94eaabb8fbcb520'
e=next(x for x in paris(b) if x.name=='./2d_cf_icon_skip.dds')
old=e.decoded(b); original=Image.open(BytesIO(old));assert original.size==(128,64) and original.getbbox()==(68,36,124,61)
# Preserve serif style and original 25px total ink height; no condensed bitmap.
scale=4; f=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf',28*scale)
mask=Image.new('L',(256*scale,64*scale))
d=ImageDraw.Draw(mask)
name='Пропустить';bbox=f.getbbox(name)
# right margin 5, top matches original
x=251*scale-bbox[2]; y=36*scale-bbox[1]
d.text((x,y),name,font=f,fill=255)
mask=mask.resize((256,64),Image.Resampling.LANCZOS)
# Clip resampling overshoot outside the intended alpha rectangle (transparent padding).
# White face and faint original-style black shadow, no colored blocks.
face=Image.new('RGBA',(256,64),(255,255,255,0));face.putalpha(mask)
shadowalpha=Image.new('L',(256,64));shadowalpha.paste(mask,(1,1));shadowalpha=shadowalpha.filter(ImageFilter.GaussianBlur(0.35)).point(lambda a: round(a*0.42))
shadow=Image.new('RGBA',(256,64),(0,0,0,0));shadow.putalpha(shadowalpha)
out=Image.alpha_composite(shadow,face)
# suppress tiny isolated interpolation-only alpha ringing beyond 1px from ink.
a=out.getchannel('A');a=a.point(lambda p:p if p>=8 else 0);out.putalpha(a)
box=a.getbbox(); print('PNG bbox',box);assert box[0]>=96 and box[2]<=254 and box[1]>=33 and box[3]<=63
# Discard speculative palette changes: DXT5 same format, copy unchanged DDS header with updated width/linear size.
dds=BytesIO();out.save(dds,format='DDS',pixel_format='DXT5');dds=dds.getvalue()
assert len(dds)==16512 and dds[84:88]==b'DXT5'
header=bytearray(old[:128]);struct.pack_into('<I',header,16,256);struct.pack_into('<I',header,20,16384)
new=bytes(header)+dds[128:];decoded=Image.open(BytesIO(new));assert decoded.size==(256,64)
dbbox=decoded.getbbox();print('DDS bbox',dbbox);assert dbbox[0]>=96 and dbbox[2]<=255 and dbbox[1]>=32 and dbbox[3]<=64
# Existing exact archive length preserved, move only replacement resource into an aligned unoccupied gap.
# Other members' offsets/data/metadata unchanged; gap contains stale unused old data, no live member.
start=0x2d000;end=start+len(new);assert start%0x800==0
entries=paris(b);assert all(end<=v.offset or start>=v.offset+len(v.raw(b)) for v in entries)
q=bytearray(b);q[start:end]=new;struct.pack_into('>4I',q,e.record,0,len(new),len(new),start)
r=bytes(q);assert len(r)==len(b)
new_entries=paris(r);assert len(entries)==len(new_entries)==130
for olde,newe in zip(entries,new_entries):
 assert olde.name==newe.name
 if olde.name==e.name:
  assert newe.decoded(r)==new
 else:
  assert olde==newe and olde.raw(b)==newe.raw(r)
outpath=root/'sprite_en.after.par';outpath.write_bytes(r)
(root/'skip.before.dds').write_bytes(old);(root/'skip.after.dds').write_bytes(new)
# Visual evidence: same output geometry as original coordinates (1280 logical display scaled to 1920).
# Render black checkerboard to expose compressed artifacts and compare actual alpha.
vis=Image.new('RGBA',(430,120),(36,36,36,255));vis.alpha_composite(original,(260,0));vis.alpha_composite(decoded,(132,56));
vd=ImageDraw.Draw(vis);vd.text((12,10),'Original 128 × 64',fill='white');vd.text((12,68),'Russian 256 × 64',fill='white');vis.resize((860,240),Image.Resampling.NEAREST).save(root/'skip_compare.png')
# Actual right-aligned positions, using exact CActionCamera and second cinematic path constants.
assert 1172-256+dbbox[0]-1004>=8
rec={'archive_before':H(b),'archive_after':H(r),'archive_size':len(r),'member':e.name,'member_before':H(old),'member_after':H(new),'offset_before':e.offset,'offset_after':start,'changed_members':1,'unchanged_members':129,'original_bbox':original.getbbox(),'new_bbox':dbbox,'new_dimensions':decoded.size,'gap_logical':1172-256+dbbox[0]-1004,'runtime_geometry_sites':['0x1ffacf','0x491e05'],'runtime':'NOT TESTED'}
(root/'skip_report.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec,indent=2))
