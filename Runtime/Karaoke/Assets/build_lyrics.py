from pathlib import Path
import io,json,re,hashlib,struct,collections
from PIL import Image,ImageDraw,ImageFont
from par import paris
ROOT=Path(__file__).parent
BASE=None
FONT=None
H=lambda x:hashlib.sha256(x).hexdigest()
def render(text,bbox,scale):
    # Draw independently antialiased fill and dark contour at 8x. Compose in
    # straight-alpha space after resizing; no bright RGB in transparent rim.
    ss=8
    font=ImageFont.truetype(str(FONT),32*ss)
    probe=ImageDraw.Draw(Image.new('L',(1,1)))
    box=probe.textbbox((0,0),text,font=font,stroke_width=2*ss)
    w=box[2]-box[0];h=box[3]-box[1]
    fill=Image.new('L',(w+4*ss,h+4*ss))
    rim=Image.new('L',fill.size)
    pos=(2*ss-box[0],2*ss-box[1])
    ImageDraw.Draw(fill).text(pos,text,font=font,fill=255)
    ImageDraw.Draw(rim).text(pos,text,font=font,fill=255,stroke_width=2*ss,stroke_fill=255)
    cb=rim.getbbox();fill=fill.crop(cb);rim=rim.crop(cb)
    x1,y1,x2,y2=bbox
    # Fit without cropping. Keep previous visible line width and height in
    # normalized texture coordinates; this keeps existing cue placement.
    targetw=(x2-x1)*scale;targeth=(y2-y1)*scale
    ratios=(targetw/fill.width,targeth/fill.height)
    ratio=ratios[0]/ratios[1]
    # Avoid horizontally stretching glyphs. Shrink proportionally for lines
    # whose existing aspect is shorter/longer than the selected font.
    if ratio>1.12:targetw=max(1,round(fill.width*ratios[1]*1.12))
    if ratio<0.88:targeth=max(1,round(fill.height*ratios[0]/0.88))
    fp=fill.resize((targetw,targeth),Image.Resampling.LANCZOS)
    rp=rim.resize((targetw,targeth),Image.Resampling.LANCZOS)
    # Force fill opacity no greater than stroke opacity (Lanczos ringing).
    from PIL import ImageChops
    fp=ImageChops.darker(fp,rp)
    outer=Image.new('RGBA',(targetw,targeth),(0,0,0,0));outer.putalpha(rp)
    inner=Image.new('RGBA',outer.size,(255,255,255,0));inner.putalpha(fp)
    textimg=Image.alpha_composite(outer,inner)
    result=Image.new('RGBA',(512*scale,64*scale),(0,0,0,0))
    y=y1*scale+((y2-y1)*scale-targeth)//2
    result.paste(textimg,(x1*scale,y))
    assert result.getchannel('A').getbbox() is not None
    return result,{'old_bbox':bbox,'new_bbox':result.getchannel('A').getbbox(),'font_aspect_ratio':round(ratio,4)}
def dds(im):
    stream=io.BytesIO();im.save(stream,format='DDS',pixel_format='DXT5')
    d=stream.getvalue();assert d[84:88]==b'DXT5'
    assert len(d)==128+im.width*im.height
    rec=Image.open(io.BytesIO(d)).convert('RGBA');assert rec.size==im.size
    return d,rec
def main():
    import argparse
    global BASE,FONT
    p=argparse.ArgumentParser();p.add_argument('--base-ru',type=Path,required=True);p.add_argument('--font',type=Path,required=True);p.add_argument('--out',type=Path,required=True);opts=p.parse_args();BASE=opts.base_ru;FONT=opts.font
    assert H(FONT.read_bytes())=='4d59199834e7439c67ea4949407639961060b21b173833f566eb60ac6fd8f5af'
    data=BASE.read_bytes();assert H(data)=='a5af2d66db9130aa03ae6de182e85e7131ce8e06204e062687bb8a744f18b828'
    lyrics=json.loads((ROOT/'lyrics-ru-local.json').read_text(encoding='utf-8-sig'))
    entries=paris(data); targets=[]
    for e in entries:
        m=re.fullmatch(r'Karaoke_en_e/2d_yk_ok_([a-z]+)(\d+)\.dds',e.name)
        if m:targets.append((e,m[1],int(m[2])))
    assert len(targets)==129 and sum(map(len,lyrics.values()))==129
    allreports={}
    for scale,variant in [(2,'HD')]:
        out=bytearray(data);report=[];sheets={}
        for group,lines in lyrics.items():
            sheets[group]=Image.new('RGB',(1072,70*len(lines)),(45,45,45))
        for e,group,n in targets:
            old=e.decoded(data);src=Image.open(io.BytesIO(old)).convert('RGBA')
            assert src.size==(512,64) and old[84:88]==b'DXT5'
            bb=src.getchannel('A').getbbox()
            assert bb and all(x>=0 for x in bb)
            im,metrics=render(lyrics[group][n-1],bb,scale);raw,decoded=dds(im)
            if scale==1:
                assert e.flags==0 and len(raw)==e.length==e.packed
                out[e.offset:e.offset+len(raw)]=raw
            else:
                out.extend(b'\0'*(-len(out)%2048));pos=len(out);out.extend(raw)
                struct.pack_into('>4I',out,e.record,0,len(raw),len(raw),pos)
            metrics.update({'entry':e.name,'sha256':H(raw),'dimensions':decoded.size,'compressed_bbox':decoded.getchannel('A').point(lambda a:255 if a>16 else 0).getbbox()})
            report.append(metrics)
            sheet=sheets[group];d=ImageDraw.Draw(sheet);d.text((3,(n-1)*70+22),str(n).zfill(2),fill='white')
            sheet.paste(src,(30,(n-1)*70),src)
            view=decoded if scale==1 else decoded.resize((512,64),Image.Resampling.LANCZOS)
            sheet.paste(view,(550,(n-1)*70),view)
            if group=='aishu' and n==1:
                zoom=Image.new('RGB',(1024,256),(45,45,45));o=src.resize((1024,128),Image.Resampling.BILINEAR);nn=decoded.resize((1024,128),Image.Resampling.BILINEAR)
                zoom.paste(o,(0,0),o);zoom.paste(nn,(0,128),nn)
                zoom.save(ROOT/f'{variant}-zoom.png')
        out.extend(b'\0'*(-len(out)%2048)) if scale==2 else None
        new=paris(out);assert [e.name for e in new]==[e.name for e in entries]
        names={e.name for e,g,n in targets};changed=[]
        for a,b in zip(entries,new,strict=True):
            if a.name in names:
                assert a.decoded(data)!=b.decoded(out);changed.append(a.name)
            else:
                assert a==b and a.raw(data)==b.raw(out)
        assert len(changed)==129
        dst=opts.out/'data/minigame/karaoke_en_e.par';dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(out)
        assert H(dst.read_bytes())==H(out)
        for group,sheet in sheets.items():sheet.save(ROOT/f'{variant}-{group}-comparison.png')
        allreports[variant]={'sha256':H(out),'size':len(out),'font_sha256':H(FONT.read_bytes()),'updated_lyric_dds':129,'unchanged_other_entries':19,'dimensions':(512*scale,64*scale),'format':'DXT5','render_report':report}
        print(variant,H(out),len(out),flush=True)
    (ROOT/'typography-audit.json').write_text(json.dumps(allreports,ensure_ascii=False,indent=2),encoding='utf8')
if __name__=='__main__':main()


