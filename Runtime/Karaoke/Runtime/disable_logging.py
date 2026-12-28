"""Release finalization: disable only the proven file-logger implementation.
Equivalent to void yui_log(const char *line) {(void)line;}. Preserve existing
native layout, all callsites, control-flow guards, and diagnostic strings.
"""
from pathlib import Path
import argparse,hashlib,struct,json,zipfile
H=lambda b:hashlib.sha256(b).hexdigest()
BASE='61fc6a493e974f7b019afe89fddf63839502c93a4a7bf515506fb5f501b256d4'
def layout(b):
 pe=struct.unpack_from('<I',b,60)[0];assert b[pe:pe+4]==b'PE\0\0';n=struct.unpack_from('<H',b,pe+6)[0];opt=pe+24;st=opt+struct.unpack_from('<H',b,pe+20)[0]
 sec=[struct.unpack_from('<4I',b,st+40*i+8) for i in range(n)]
 def off(rva):
  for vs,va,rs,rp in sec:
   if va<=rva<va+rs:return rp+rva-va
  raise ValueError(hex(rva))
 return opt,off,sec

def patch(original):
 assert H(original)==BASE,'wrong exact input DLL'
 b=bytearray(original);opt,off,sec=layout(b);p=off(0x1750);assert b[p:p+7]==bytes.fromhex('5756534883ec50');assert b[off(0x1800):off(0x1800)+8]==bytes.fromhex('66833d588f010000')
 # This implementation is called directly by optimized code and by yui_log.
 # A void return does not alter return-dependent control flow (there is none).
 b[p]=0xc3;check=opt+64;struct.pack_into('<I',b,check,0);total=0
 for k in range(0,len(b),2):
  total+=b[k]|(b[k+1]<<8 if k+1<len(b) else 0);total=(total&65535)+(total>>16)
 total=(total&65535)+(total>>16);struct.pack_into('<I',b,check,total+len(b))
 diffs=[i for i,(x,y) in enumerate(zip(original,b,strict=True)) if x!=y];assert p in diffs and all(i==p or check<=i<check+4 for i in diffs)
 return bytes(b),{'baseline':H(original),'candidate':H(b),'logger_rva':'0x1750','logger_raw_offset':p,'changed_offsets':diffs,'old_entry_byte':'57','new_entry_byte':'c3','checksum_offset':check,'size':len(b),'scope':'file logging only; existing logs not touched'}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();raw=a.input.read_bytes();out,m=patch(raw);assert not a.output.exists();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_bytes(out);assert H(a.output.read_bytes())==m['candidate'];(a.output.parent/'no-log-audit.json').write_text(json.dumps(m,indent=2),encoding='utf8');print(json.dumps(m))
