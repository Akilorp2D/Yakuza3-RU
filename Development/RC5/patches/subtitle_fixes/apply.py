"""Transactional exact RC4 pause four-line subtitle patch. Windows CLI; pure patch functions testable offline."""
import argparse,hashlib,json,os,re,subprocess,sys,uuid
from pathlib import Path
ROOT=Path(__file__).parent
EXE_SHA='8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'
CSE_SHA='798691fec18ad16724f65c8e63e8fc8cbc0fb1b9441b038b8b5cad61eabe577b'
MANIFEST_SHA_FILE='Package-SHA256.json'
H=lambda b:hashlib.sha256(b).hexdigest()
class Blocked(RuntimeError):pass
def safe(p):
 for x in (p,*p.parents):
  if x.exists() or x.is_symlink():
   if x.is_symlink() or getattr(x.lstat(),'st_file_attributes',0)&0x400:raise Blocked('Unsafe path '+str(x))
 return p
def filehash(p):
 safe(p)
 if not p.is_file():raise Blocked('File missing '+str(p))
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def patch_bytes(b,m,payload):
 if H(b)!=m['source_sha256'] or H(payload)!=m['payload_sha256']:raise Blocked('Source/payload SHA mismatch')
 out=bytearray(b);prev=-1;cursor=0
 for r in m['ranges']:
  p,n,q=r['offset'],r['length'],r['payload_offset']
  if not (isinstance(p,int) and isinstance(n,int) and p>=0 and n>0 and p>=prev and q==cursor and p+n<=len(b) and q+n<=len(payload)):raise Blocked('Invalid patch range')
  if H(b[p:p+n])!=r['before_sha256'] or H(payload[q:q+n])!=r['after_sha256']:raise Blocked('Range SHA mismatch')
  out[p:p+n]=payload[q:q+n];prev=p+n;cursor=q+n
 if cursor!=len(payload) or H(out)!=m['target_sha256']:raise Blocked('Final SHA mismatch')
 return bytes(out)
def barrier():
 if os.name!='nt':raise Blocked('Windows runtime only')
 t=subprocess.check_output(['tasklist','/FO','CSV','/NH'],encoding='utf8',errors='replace').lower()
 if any('"'+n+'"' in t for n in ('steam.exe','steamwebhelper.exe','yakuza3.exe')):raise Blocked('Close game and Steam; do not interrupt active A/B run')
def verify_guard(root):
 actual=json.loads((root/MANIFEST_SHA_FILE).read_text(encoding='utf8'))
 if actual.get('format')!=1:raise Blocked('Bad package manifest')
 for row in actual['files']:
  n=row['path']
  if not re.fullmatch(r'[A-Za-z0-9_.\-]+',n):raise Blocked('Unsafe file name in package')
  p=root/n
  if p.stat().st_size!=row['bytes'] or filehash(p)!=row['sha256']:raise Blocked('Package SHA mismatch: '+n)
 return len(actual['files'])
def replace_atomic(dst,data,expected_current,expected_new,closed):
 safe(dst);tmp=dst.with_name(dst.name+'.yui-tmp-'+uuid.uuid4().hex)
 try:
  with tmp.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  if filehash(tmp)!=expected_new:raise Blocked('Staging SHA mismatch')
  closed()
  if filehash(dst)!=expected_current:raise Blocked('Game asset changed before replace')
  os.replace(tmp,dst)
  if filehash(dst)!=expected_new:raise Blocked('Final asset SHA mismatch')
 finally:
  if tmp.exists():tmp.unlink()
def transaction(mode,game,backup,m,payload,closed=barrier,exe_sha=EXE_SHA,cse_sha=CSE_SHA):
 game=safe(game.absolute());backup=safe(backup.absolute());game=safe(game.resolve(strict=True));backup=safe(backup.resolve(strict=False))
 if not game.is_dir() or game==backup or game in backup.parents or backup in game.parents:raise Blocked('Backup must be a separate folder')
 closed()
 if (game/'Yui-AB-asset-switch.lock').exists():raise Blocked('Active or unfinished A/B asset transaction')
 if filehash(game/'Yakuza3.exe')!=exe_sha or filehash(game/'data/2d/cse_en.par')!=cse_sha:raise Blocked('Exact RC4 EXE/layout required')
 p=safe(game/m['asset']);b=filehash(p);bp=backup/'subtitle.par.rc4-before'
 old=m['source_sha256'];new=m['target_sha256']
 if mode=='test':
  if b!=new:raise Blocked('Candidate not installed or asset differs')
  print('STATIC PASS: four-line subtitle exact candidate, EXE and CSE unchanged; runtime NOT TESTED')
  return
 if mode=='preflight':
  if b not in (old,new):raise Blocked('Unexpected live asset SHA')
  print('STATIC COMPATIBLE',b);return
 if mode=='install':
  if b==new:
   if filehash(bp)!=old:raise Blocked('Existing candidate without original backup')
   print('Already installed; exact original backup verified');return
  if b!=old:raise Blocked('Exact RC4 source required')
  data=p.read_bytes();result=patch_bytes(data,m,payload);backup.mkdir(parents=True,exist_ok=True)
  safe(bp)
  if bp.exists():
   if filehash(bp)!=old:raise Blocked('Conflicting backup file')
  else:
   with bp.open('xb') as f:f.write(data);f.flush();os.fsync(f.fileno())
   if filehash(bp)!=old:raise Blocked('Original backup SHA mismatch')
  replace_atomic(p,result,old,new,closed)
  print('STATIC PASS: candidate installed; original backup verified. Runtime NOT TESTED');return
 if mode=='restore':
  if b==old:print('Already restored exact RC4');return
  if b!=new or filehash(bp)!=old:raise Blocked('Unknown target/backup, do not overwrite')
  replace_atomic(p,bp.read_bytes(),new,old,closed)
  print('RESTORED: exact prior RC4 asset verified');return
 raise ValueError(mode)
def main():
 a=argparse.ArgumentParser();a.add_argument('--mode',choices=('preflight','install','test','restore'),default='preflight')
 a.add_argument('--game',type=Path,default=Path(r'E:\SteamLibrary\steamapps\common\Yakuza 3'));a.add_argument('--backup',type=Path,default=Path(r'E:\SteamLibrary\Yui-Yakuza3-Test\Subtitle-Fixes-R1-Backup'))
 q=a.parse_args();n=verify_guard(ROOT);print('Проверено файлов пакета:',n)
 m=json.loads((ROOT/'Patch-Manifest.json').read_text(encoding='utf8'));p=(ROOT/'RC4-Subtitle-Fixes.patch').read_bytes()
 if H(p)!=m['payload_sha256']:raise Blocked('Payload mismatch')
 transaction(q.mode,q.game,q.backup,m,p)
if __name__=='__main__':
 try:main()
 except Exception as e:print('BLOCKED:',e);sys.exit(2)
