"""Apply the approved five DDS and one subtitle correction to exact prior 1.0 assets."""
import argparse, json, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from par_reader import paris
from build_text_candidate import append_par,H

def main():
    p=argparse.ArgumentParser();p.add_argument('--game',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    root=a.game.resolve();out=a.out.resolve();assert not out.is_relative_to(root) and not out.exists()
    audit=json.loads((HERE/'audit.json').read_text(encoding='utf-8'));targets=audit['resources'];effect=(root/'data/effect.par').read_bytes();sub=(root/'data/auth/subtitle.par').read_bytes()
    assert H(effect)==targets['data/effect.par']['before'] and H(sub)==targets['data/auth/subtitle.par']['before']
    changes={k:(HERE/'Approved-DDS'/Path(k).name).read_bytes() for k in audit['title_members']}
    assert len(changes)==5 and all(H(d)==audit['title_members'][k] for k,d in changes.items())
    revised=append_par(effect,changes)
    q=json.loads((HERE/'subtitle-correction.json').read_text(encoding='utf-8'));e=next(x for x in paris(sub) if x.name==q['entry']);d=e.decoded(sub);s=d.decode('utf-16');assert s.count(q['old'])==1
    updated=append_par(sub,{e.name:s.replace(q['old'],q['new'],1).encode('utf-16')})
    for key,data in [('data/effect.par',revised),('data/auth/subtitle.par',updated)]:
        assert H(data)==targets[key]['after'] and len(data)==targets[key]['size'];f=out/key;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(data);print('PASS',key,H(data))
if __name__=='__main__':main()
