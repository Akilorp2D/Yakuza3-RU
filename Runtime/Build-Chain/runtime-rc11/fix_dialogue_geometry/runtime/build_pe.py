"""Append one exact guarded R6 extension to known R4/R5 runtime variants.
Preserve existing code/exports/imports/relocations/TLS/.yui4/.yui5 except the
R4 bridge CALL rel32 and intentional sprite hash / size guard update. Generate
native Win64 unwind descriptors pinned to assembled function prologues.
"""
from pathlib import Path
import struct as s,hashlib,subprocess,re,json,argparse
ROOT=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
BASE=0x54000
ORIG_SPRITE='e3b46a5ebcb9292ddc22980c511015c050dcf61dc3f14271c94eaabb8fbcb520'
OLD_SIZE=5568512
KNOWN={'r4':'483459b03e0cc8f808a3696d974f07ed0dd16c8f848034f98ab05782760b6c65','r5':'21cdcfb02633ac00ff7d907ba495b2421c18e896cce083e7afc464252d216d47'}
def run(cmd):return subprocess.check_output(cmd,cwd=ROOT,text=True)
def align(a,n):return (a+n-1)//n*n
def build_code(features):
 # features list of dict {name, init, source, unwind:list}. Source can be .c or .s.
 bridge=(ROOT/'bridge.s').read_text();calls=''.join(' mov rcx,rbx\n call '+f['init']+'\n' for f in features)
 bridge=bridge.replace('ifdef_placeholder:',calls)
 (ROOT/'bridge-generated.s').write_text(bridge)
 for n in ('bridge-generated','italic_init','italic-relays'):
  run(['as','--64',n+'.s','-o',n+'.o'])
 objs=['bridge-generated.o','italic_init.o','italic-relays.o']
 for i,f in enumerate(features):
  sources=f['sources'] if 'sources' in f else [f['source']]
  for j,source in enumerate(sources):
   src=str(Path(source).resolve());o=f'feature-{i}-{j}.o'
   if src.endswith('.c'):
    run(['gcc','-c','-O2','-mabi=ms','-ffreestanding','-fno-stack-protector','-fno-asynchronous-unwind-tables','-fno-exceptions','-fno-ident','-mno-red-zone','-fno-jump-tables','-fno-shrink-wrap','-fno-shrink-wrap-separate','-fpie',src,'-o',o])
   elif src.endswith('.s'):run(['as','--64',src,'-o',o])
   else:raise ValueError(src)
   input_relocs=run(['readelf','-r',o])
   types=re.findall(r'R_X86_64_[A-Z0-9_]+',input_relocs)
   assert all(t in ('R_X86_64_PC32','R_X86_64_PLT32') for t in types),types
   objs.append(o)
 # Use -Bsymbolic? ld links fixed module-relative addresses. Verify no relocations.
 run(['ld','-T','link.ld','-o','extension.elf',*objs])
 rel=run(['readelf','-r','extension.elf']);assert 'There are no relocations' in rel,rel
 run(['objcopy','-O','binary','--only-section=.text','extension.elf','extension.bin'])
 sym={}
 for line in run(['nm','-n','-S','extension.elf']).splitlines():
  t=line.split()
  if len(t)==3:sym[t[2]]=(int(t[0],16),0)
  elif len(t)==4:sym[t[3]]=(int(t[0],16),int(t[1],16))
 ext=bytearray((ROOT/'extension.bin').read_bytes())
 # ext starts with bridge, prologue 48 83 ec 28, followed by two+ call sequences.
 assert sym['bridge'][0]==BASE
 assert ext[:4]==bytes.fromhex('4883ec28')
 for name in ('bridge','italic_init'):
  start=sym[name][0];end=sym[name+'_end'][0];sym[name]=(start,end-start)
 # compact UWOP_ALLOC_SMALL: op 2, info (bytes/8)-1.
 unwind=[dict(name='bridge',prologue=4,prefix='4883ec28',codes=[[4,2,4,None]]),
         dict(name='italic_init',prologue=4,prefix='4883ec58',codes=[[4,2,10,None]])]
 for f in features:unwind.extend(f['unwind'])
 pd=[]
 for u in unwind:
  start,size=sym[u['name']];assert start>=BASE and size>0
  tokens=[u['prefix'][i:i+2] for i in range(0,len(u['prefix']),2)]
  actual=ext[start-BASE:start-BASE+len(tokens)]
  assert all(t=='??' or int(t,16)==x for t,x in zip(tokens,actual,strict=True)),(u['name'],actual.hex())
  # Every masked relocation must resolve to the exact expected module-relative target.
  for r in u.get('relocs',[]):
   pos=r['displacement_offset']
   disp=s.unpack_from('<i',actual,pos)[0]
   assert start+pos+4+disp==int(r['target'],16),(u['name'],hex(start+pos+4+disp))
  assert u['prologue']==len(tokens)
  ext.extend(b'\0'*(align(len(ext),4)-len(ext)))
  unrva=BASE+len(ext);slots=bytearray()
  for end,opx,info,extra in sorted(u['codes'],reverse=True):
   slots.extend(bytes([end,(info<<4)|opx]))
   if extra is not None:slots.extend(s.pack('<H',extra))
  ext.extend(bytes([1,u['prologue'],len(slots)//2,0])+slots)
  ext.extend(b'\0'*(align(len(ext),4)-len(ext)))
  pd.append((start,start+size,unrva))
 (ROOT/'extension-disasm.txt').write_text(run(['objdump','-d','-Mintel','extension.elf']))
 return ext,pd,sym
def build_variant(variant,ext,pd,sprite_sha,sprite_size):
 b=bytearray((ROOT/variant/'dinput8.after.dll').read_bytes());assert H(b)==KNOWN[variant]
 U=lambda p:s.unpack_from('<I',b,p)[0]
 W=lambda p,v:s.pack_into('<I',b,p,v)
 p=U(60);n=s.unpack_from('<H',b,p+6)[0];o=p+24;st=o+s.unpack_from('<H',b,p+20)[0]
 secs=[]
 for j in range(n):
  at=st+j*40;vs,va,rs,rp=s.unpack_from('<4I',b,at+8);secs.append((vs,va,rs,rp))
 def off(rva):
  for vs,va,rs,rp in secs:
   if va<=rva<va+rs:return rp+rva-va
  raise ValueError(hex(rva))
 site=0x21e7;pos=off(site)
 assert b[pos:pos+7]==bytes.fromhex('e814fe04009090')
 b[pos:pos+7]=b'\xe8'+s.pack('<i',BASE-site-5)+b'\x90\x90'
 old=f'YuiRuntime R{variant[-1]}: initializing'.encode()
 # R6 labels distinguish source name behavior in a second log line.
 new=f'YuiRuntime R7-{variant[-1]}: initialize'.encode()
 assert len(old)==len(new) and b.count(old)==1
 b[b.index(old):b.index(old)+len(old)]=new
 # Keep exact old SHA check, but pointed at the exact installed new sprite.
 shaoff=off(0x63c0);assert b[shaoff:shaoff+32]==bytes.fromhex(ORIG_SPRITE)
 b[shaoff:shaoff+32]=bytes.fromhex(sprite_sha)
 sizeoff=off(0x22ec);assert b[sizeoff:sizeoff+6]==bytes.fromhex('41b800f85400')
 W(sizeoff+2,sprite_size)
 # Retain exact old EXE hash and source check:
 assert b.count(bytes.fromhex('8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'))==1
 dd=o+112;oldrva,oldlen=s.unpack_from('<II',b,dd+3*8)
 assert oldrva==({'r4':0x528ac,'r5':0x531cc}.get(variant,0)) or oldrva>=0x52000
 assert oldlen%12==0
 oldtable=b[off(oldrva):off(oldrva)+oldlen]
 extra=bytearray(ext);newpd=BASE+len(extra);assert newpd%4==0
 extra.extend(oldtable+b''.join(s.pack('<III',*x) for x in sorted(pd)))
 s.pack_into('<II',b,dd+3*8,newpd,oldlen+12*len(pd))
 raw=align(len(b),512);rs=align(len(extra),512)
 assert st+(n+1)*40<=U(o+60) and U(o+56)<=BASE
 b.extend(b'\0'*(raw-len(b)));b.extend(extra);b.extend(b'\0'*(rs-len(extra)))
 s.pack_into('<8s6I2HI',b,st+n*40,b'.yui6\0\0\0',len(extra),BASE,rs,raw,0,0,0,0,0x60000020)
 s.pack_into('<H',b,p+6,n+1);W(o+4,U(o+4)+rs);W(o+56,align(BASE+len(extra),4096));W(o+64,0)
 total=0
 for k in range(0,len(b),2):
  total+=(b[k]|(b[k+1]<<8 if k+1<len(b) else 0));total=(total&65535)+(total>>16)
 total=(total&65535)+(total>>16);W(o+64,total+len(b))
 from repair_pe_layout import repair,mapped
 prior=bytes(b);b=repair(prior);assert mapped(prior)==mapped(b)
 path=ROOT/f'dinput8-R7-from-{variant}.dll';path.write_bytes(b)
 print('DLL',variant,H(b),len(b),'pd',len(pd))
 return {'before':KNOWN[variant],'after':H(b),'size':len(b),'file':path.name,'sprite_sha':sprite_sha,'sprite_size':sprite_size}
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--sprite-sha',default=ORIG_SPRITE);ap.add_argument('--sprite-size',type=int,default=OLD_SIZE);ap.add_argument('--features',type=Path);a=ap.parse_args()
 features=json.loads(a.features.read_text()) if a.features else []
 assert len(bytes.fromhex(a.sprite_sha))==32 and a.sprite_size>0
 ext,pd,sym=build_code(features)
 variant=[build_variant(v,ext,pd,a.sprite_sha,a.sprite_size) for v in KNOWN]
 (ROOT/'build-report.json').write_text(json.dumps({'variants':variant,'unwind':pd,'symbols':sym,'features':[f['name'] for f in features]},indent=2))
if __name__=='__main__':main()
