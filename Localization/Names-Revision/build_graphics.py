"""Extract exact previous caption textures, render revised lettering, pack DXT5.
Use a separate working directory; never modifies the previous game installation.
Requires Pillow 12.3.0 and Windows Arial Bold Italic.
"""
import argparse,io,json,subprocess,sys
from pathlib import Path
from PIL import Image
from par_reader import paris
from build_text_candidate import append_par,H

def main():
 p=argparse.ArgumentParser();p.add_argument('--game',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();assert not a.out.resolve().is_relative_to(a.game.resolve())
 previous=json.loads((Path(__file__).parent/'manifest-before.json').read_text(encoding='utf8'));effect=a.game/'data/effect.par';b=effect.read_bytes();assert H(b)==next(t['translated'] for t in previous['targets'] if t['path']=='data/effect.par')
 g=a.out/'Graphics';g.mkdir(parents=True,exist_ok=True);members={e.name:e for e in paris(b) if e.name.startswith('./introduction_en/') and e.name.endswith('.dds')};assert len(members)==5
 for n,e in members.items():
  d=e.decoded(b);Image.open(io.BytesIO(d)).convert('RGBA').save(g/(Path(n).stem+'.png'))
 subprocess.run([sys.executable,'-B',str(Path(__file__).parent/'build_titles.py'),str(a.out)],check=True)
 ch={};out=g/'Candidate'
 for n,e in members.items():
  im=Image.open(out/(Path(n).stem+'.png')).convert('RGBA');s=io.BytesIO();im.save(s,format='DDS',pixel_format='DXT5');d=s.getvalue();assert len(d)==len(e.decoded(b))==262272 and d[84:88]==b'DXT5' and Image.open(io.BytesIO(d)).size==(1024,256);ch[n]=d
 new=append_par(b,ch);dest=a.out/'staged/data/effect.par';dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(new);print(H(new))
if __name__=='__main__':main()
