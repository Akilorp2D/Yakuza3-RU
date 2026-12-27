"""Apply the approved HD introduction cards to the exact previous 1.0 resource."""
import argparse,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from par_reader import paris
from build_text_candidate import append_par,H

def main():
    p=argparse.ArgumentParser();p.add_argument('--game',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();root=a.game.resolve();out=a.out.resolve();assert not out.is_relative_to(root) and not out.exists()
    audit=json.loads((HERE/'audit.json').read_text(encoding='utf-8'));prev=(root/'data/effect.par').read_bytes();assert H(prev)==audit['effect_before']
    changes={k:(HERE/'Approved-HD-DDS'/Path(k).name).read_bytes() for k in audit['changed_members']};assert len(changes)==5 and all(len(d)==1048704 and d[84:88]==b'DXT5' and H(d)==audit['changed_members'][k] for k,d in changes.items())
    result=append_par(prev,changes);assert H(result)==audit['effect_after'];dst=out/'data/effect.par';dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(result);print('PASS',H(result),len(paris(result)),'members')
if __name__=='__main__':main()
