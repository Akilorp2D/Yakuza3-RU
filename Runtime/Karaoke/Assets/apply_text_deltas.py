import argparse,hashlib,json
from pathlib import Path
ROOT=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
H=lambda x:hashlib.sha256(x).hexdigest()
for rel,m in json.loads((ROOT/'text-deltas.json').read_text(encoding='utf8')).items():
 raw=(a.baseline/rel).read_bytes();assert H(raw)==m['before'] and len(raw)==m['size'],rel
 b=bytearray(raw)
 for r in m['ranges']:
  old=bytes.fromhex(r['old']);new=bytes.fromhex(r['new']);o=r['offset'];assert len(old)==len(new) and b[o:o+len(old)]==old
  b[o:o+len(new)]=new
 assert H(b)==m['after'];dst=a.out/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b);assert H(dst.read_bytes())==m['after'];print('PASS',rel,H(b))
