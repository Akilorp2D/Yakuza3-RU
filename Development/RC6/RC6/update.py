"""RC6 two-resource transaction. No save, Steam config, executable or network operations."""
from pathlib import Path
from contextlib import contextmanager
import argparse,csv,hashlib,json,os,re,shutil,subprocess,sys,uuid
ROOT=Path(__file__).absolute().parent
CHANGED={'data/auth/subtitle.par':'subtitle.par','dinput8.dll':'dinput8.dll'}
class Blocked(RuntimeError):pass
def req(c,msg):
 if not c:raise Blocked(msg)
def safe(p):
 p=Path(os.path.abspath(p))
 for x in (p,*p.parents):
  if x.exists() or x.is_symlink():
   s=x.lstat();req(not x.is_symlink() and not getattr(s,'st_file_attributes',0)&0x400,'Unsafe link/reparse path: '+str(x))
 return p
def H(p):
 p=safe(p);req(p.is_file(),'Missing or non-file: '+str(p));req(p.stat().st_nlink==1,'Hard-linked file: '+str(p))
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def manifest(p):
 m=json.loads(safe(p).read_text(encoding='utf8'));b=m['before'];a=m['after']
 req(m['version']=='RC6' and len(a)==len(b)==82 and a.keys()==b.keys(),'Bad manifest')
 req(m['changed']==CHANGED and {k for k in b if a[k]!=b[k]}==set(CHANGED),'Bad changes')
 for k in a:
  req(not k.startswith('/') and '\\' not in k and all(re.fullmatch(r'[A-Za-z0-9_.-]+',part) and part not in ('.','..') for part in k.split('/')),'Unsafe manifest path')
  req(all(re.fullmatch('[a-f0-9]{64}',v[k]) for v in (a,b)),'Bad digest')
 req('Yakuza3.exe' in a,'Missing executable guard')
 return m
def verified(game,expected):
 for k,h in expected.items():req(H(game/k)==h,'SHA-256 mismatch: '+k)
def current(game,m,allow_mixed=False):
 vals={k:H(game/k) for k in m['before']};b,a=m['before'],m['after']
 for k,v in vals.items():req(v in (b[k],a[k]),'Unrecognized hash: '+k)
 if vals==a:return 'RC6'
 if vals==b:return 'RC5'
 req(allow_mixed,'Interrupted transaction or mixed version. Use restore with the original backup.');return 'MIXED'
def closed():
 req(os.name=='nt','Windows only. Use selftest for cloud fixtures.')
 # System tasklist returns CSV; failure is a block, not proof game is closed.
 tasklist=Path(os.environ['SystemRoot'])/'System32/tasklist.exe'
 p=subprocess.run([str(tasklist),'/FO','CSV','/NH'],capture_output=True,timeout=20,check=True)
 rows=list(csv.reader(p.stdout.decode('oem',errors='replace').splitlines()));req(any(len(x)>=5 and x[1].isdigit() for x in rows),'Could not enumerate processes')
 req(not any(x and x[0].casefold()=='yakuza3.exe' for x in rows),'Закройте Yakuza 3. Steam можно оставить открытым.')
def atomic(p,b):
 p=safe(p);p.parent.mkdir(parents=True,exist_ok=True);tmp=p.with_name(p.name+'.rc6-tmp-'+uuid.uuid4().hex)
 try:
  with tmp.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  os.replace(tmp,p)
 finally:
  if tmp.exists():tmp.unlink()
def copy(src,dst,h):
 req(H(src)==h,'Source hash mismatch: '+str(src));atomic(dst,src.read_bytes());req(H(dst)==h,'Target hash mismatch: '+str(dst))
@contextmanager
def lock(backup):
 p=safe(backup/'operation.lock');backup.mkdir(parents=True,exist_ok=True)
 with p.open('a+b') as f:
  if p.stat().st_size==0:f.write(b'0');f.flush()
  f.seek(0)
  if os.name=='nt':
   import msvcrt
   msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
  else:
   import fcntl
   fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  yield
class Transaction:
 def __init__(self,game,backup,root=ROOT,guard=closed):
  self.game=safe(game);self.backup=safe(backup);self.root=safe(root);self.guard=guard;self.m=manifest(self.root/'Manifest.json');self.j=self.backup/'journal.json'
  req(self.game.is_dir() and self.game not in self.backup.parents and self.backup not in self.game.parents and self.game!=self.backup,'Backup must be separate from game')
  req(self.root not in self.game.parents and self.game not in self.root.parents and self.root!=self.game,'Package must be outside game')
  self.b,self.a=self.m['before'],self.m['after'];self.ident={'game':str(self.game),'manifest':H(self.root/'Manifest.json')}
 def guarded(self):
  self.guard();req(not (self.game/'Yui-AB-asset-switch.lock').exists(),'A/B transaction active: restore first')
 def journal(self,status):atomic(self.j,json.dumps({**self.ident,'status':status},indent=2).encode())
 def readjournal(self):
  j=json.loads(safe(self.j).read_text());req(all(j.get(k)==v for k,v in self.ident.items()),'Backup journal belongs to another game/package');req(j['status'] in ('PREPARED','COMMITTED','RESTORING','RESTORED'),'Invalid journal');return j['status']
 def backupcheck(self):
  for k in CHANGED:req(H(self.backup/'RC5'/k)==self.b[k],'Invalid backup '+k)
 def payloadcheck(self):
  for k,n in CHANGED.items():req(H(self.root/n)==self.a[k],'Invalid payload '+n)
 def recover(self):
  self.guarded();self.readjournal();self.backupcheck();current(self.game,self.m,True);self.journal('RESTORING')
  for k in CHANGED:
   self.guarded();req(H(self.game/k) in (self.b[k],self.a[k]),'Concurrent modification '+k)
   if H(self.game/k)!=self.b[k]:copy(self.backup/'RC5'/k,self.game/k,self.b[k])
  verified(self.game,self.b);self.journal('RESTORED');return 'RESTORED: exact RC5 / 82 files'
 def install(self,inject=lambda k:None):
  self.guarded();self.payloadcheck();state=current(self.game,self.m,True)
  if self.j.exists():
   j=self.readjournal();self.backupcheck()
   if j not in ('COMMITTED','RESTORED') or state=='MIXED':raise Blocked('Interrupted transaction. Run restore first.')
   if j=='COMMITTED' and state=='RC6':return 'PASS: RC6 already installed'
   req(j=='RESTORED' and state=='RC5','Backup state does not match installed files')
  else:
   req(state=='RC5','Exact RC5 required; unknown or mixed backup')
   for k in CHANGED:
    dest=self.backup/'RC5'/k
    if dest.exists():req(H(dest)==self.b[k],'Incomplete backup mismatches '+k)
    else:copy(self.game/k,dest,self.b[k])
  self.backupcheck();verified(self.game,self.b);self.journal('PREPARED')
  try:
   for k,n in CHANGED.items():
    self.guarded();req(H(self.game/k)==self.b[k],'Concurrent modification '+k);copy(self.root/n,self.game/k,self.a[k]);inject(k)
   verified(self.game,self.a);self.journal('COMMITTED');return 'STATIC PASS: RC6 / 82 files, 2 replaced'
  except Exception as e:
   try:self.recover()
   except Exception as r:raise Blocked('RESTORE BLOCKED: '+str(r)+'; original error '+str(e)+'; retry restore using same backup') from e
   raise Blocked('Installation failed; exact RC5 restored: '+str(e)) from e
 def run(self,mode):
  if mode=='check':self.payloadcheck();return 'STATIC PASS: '+current(self.game,self.m)+' / 82 files'
  if mode=='test':self.payloadcheck();verified(self.game,self.a);return 'STATIC PASS: RC6 / 82 files; runtime NOT TESTED'
  self.guarded()
  with lock(self.backup):
   return self.install() if mode=='install' else self.recover()
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=('check','install','test','restore'),required=True);p.add_argument('--game',default=r'E:\SteamLibrary\steamapps\common\Yakuza 3');p.add_argument('--backup',default=r'E:\SteamLibrary\Yui-Yakuza3-Test\Release-RC6-Backup');a=p.parse_args()
 try:
  req(H(ROOT/'Manifest.json')=='16e6ab56ad98033dc951a6cb226cc415cc7653b31f7213c60e21cec079b8747b','Manifest SHA-256 mismatch');print(Transaction(a.game,a.backup).run(a.mode));return 0
 except Exception as e:print('BLOCKED:',e,file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
