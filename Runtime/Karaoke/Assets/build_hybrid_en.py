import hashlib,re,json
from pathlib import Path
from par import paris
ROOT=Path(__file__).parent
import argparse
p=argparse.ArgumentParser();p.add_argument('--stock-en',type=Path,required=True);p.add_argument('--base-ru',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
stock=a.stock_en
ru=a.base_ru
S=stock.read_bytes();R=ru.read_bytes(); H=lambda b:hashlib.sha256(b).hexdigest()
assert H(S)=='a5c40735aaf7d8d13c62aac23d4f990f58a97e3ad1c5a49a939a24a49235210f'
assert H(R)=='a5af2d66db9130aa03ae6de182e85e7131ce8e06204e062687bb8a744f18b828'
s={e.name:e for e in paris(S)};r={e.name:e for e in paris(R)}
assert s.keys()==r.keys()
out=bytearray(R);lyrics=[]
for name,e in r.items():
 if not re.search(r'/2d_yk_ok_[a-z]+\d+\.dds$',name):continue
 raw=s[name].decoded(S)
 assert e.flags==0 and len(raw)==e.length==e.packed
 out[e.offset:e.offset+len(raw)]=raw
 lyrics.append(name)
assert len(lyrics)==129
o={e.name:e for e in paris(out)}
assert [(e.name,e.record,e.flags,e.length,e.packed,e.offset) for e in o.values()]==[(e.name,e.record,e.flags,e.length,e.packed,e.offset) for e in r.values()]
assert all(e.decoded(out)==(s[n].decoded(S) if n in lyrics else r[n].decoded(R)) for n,e in o.items())
assert all(e.raw(out)==r[n].raw(R) for n,e in o.items() if n not in lyrics)
dst=a.out/'data/minigame/karaoke_en_o.par';dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(out)
assert H(dst.read_bytes())==H(out)
(ROOT/'hybrid-en-audit.json').write_text(json.dumps({'status':'STATIC PASS','english_lyric_count':129,'native_english_lyrics_exact_decoded':True,'russian_ui_textures_unchanged':7,'chart_bins_unchanged':12,'size':len(out),'sha256':H(out),'source_native':H(S),'source_ru':H(R)},indent=2),encoding='utf8')
print('STATIC PASS hybrid EN 129 stock English lyric DDS / 7 RU menu DDS / 12 native BIN unchanged',H(out),len(out))


