import os,sys,stat,subprocess,tempfile,argparse,json,hashlib
from pathlib import Path
from menu import rows
ROOT=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
M=json.loads((ROOT/'glyphmap.json').read_text(encoding='utf8'));ENC=str.maketrans(M);DEC=str.maketrans({v:k for k,v in M.items()})
OLD='1dd82904dfe50818630820a4443905a7c1aadbd37accd26df31dde9fda5917b3'
NEW='483459b03e0cc8f808a3696d974f07ed0dd16c8f848034f98ab05782760b6c65'
EXE='8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'
COMMON='ef8e17ec44218dd67bbda1d4709bd36c662dab403acac5f5600fff2c8a1d8122'
FULL='cb8edfc842dab42e0dcf46c9a725de6e3d5db8ef1c6fb1c1496cbcae1639f01f'
SHORT='a290baefebcd85f8a9a34f2b6963f65a1156a33b5c03540c4635099e4b4eb654'
def need(x,msg):
 if not x:raise ValueError(msg)
def safe(p):
 for a in (p,*p.parents):
  s=a.lstat();need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'Недопустимая ссылка '+str(a))
def closed():
 if os.name=='nt':
  p=subprocess.run(['tasklist','/FI','IMAGENAME eq Yakuza3.exe','/FO','CSV','/NH'],capture_output=True,check=True)
  need(b'yakuza3.exe' not in p.stdout.lower(),'Закройте игру')
def atomic(p,b):
 fd,tmp=tempfile.mkstemp(prefix='.Yui-Kamiyama-',dir=p.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  need(H(Path(tmp).read_bytes())==H(b),'Ошибка временной записи')
  os.replace(tmp,p)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def restore_labels(b):
 need(H(b) in (FULL,SHORT),'Неизвестный msg.bin. Сначала установите Inventory & Kamiyama R1.')
 m=json.loads((ROOT/'plan.json').read_text(encoding='utf8'))
 if H(b)==FULL:return b
 a=bytearray(b)
 for r in m['categories']:
  x,y=(r[k].translate(ENC).encode() for k in ('before','after'))
  y+=b'\0'*(len(x)-len(y));off=r['ptr']
  need(a[off:off+len(y)]==y,'Не совпала подпись')
  a[off:off+len(x)]=x
 need(H(a)==FULL,'Не совпадает результат восстановления')
 return bytes(a)
def load_check(p):
 if os.name!='nt':return
 # Load in a fresh Python process, do not call the game entrypoint/export.
 # This checks that the Windows loader resolves the imports and the export.
 r=subprocess.run([sys.executable,'-X','utf8','-c','import ctypes,sys; d=ctypes.WinDLL(sys.argv[1]); assert d.DirectInput8Create; print("Windows loader PASS")',str(p)],capture_output=True,encoding='utf8')
 need(r.returncode==0,'Windows не загрузил DLL: '+r.stderr)
 print(r.stdout.strip())
def run(game,mode):
 if mode!='test':closed()
 paths=[game/'dinput8.dll',game/'data/db.ogre3/en/msg.bin']
 exe=game/'Yakuza3.exe';common=game/'data/wdr_par_en/common.par'
 for p in paths+[exe,common]:safe(p)
 need(H(exe.read_bytes())==EXE,'Неизвестный EXE')
 need(H(common.read_bytes())==COMMON,'Не установлена корректировка категорий Kamiyama Tabs R1')
 before=[p.read_bytes() for p in paths]
 need(H(before[0]) in (OLD,NEW),'Неизвестная версия Runtime. Файлы не изменены.')
 goal=OLD if mode=='restore' else NEW
 dllpath=ROOT/('dinput8.before.dll' if mode=='restore' else 'dinput8.after.dll')
 dll=dllpath.read_bytes();need(H(dll)==goal,'Повреждён DLL в архиве')
 full=restore_labels(before[1]);out=[dll,full]
 if mode=='test':need([H(x) for x in before]==[goal,FULL],'Исправление не установлено полностью')
 else:
  load_check(dllpath)
  done=[]
  try:
   for i,p in enumerate(paths):
    if out[i]==before[i]:continue
    closed();need(p.read_bytes()==before[i],'Файл изменился в процессе')
    atomic(p,out[i]);done.append(i)
    need(p.read_bytes()==out[i],'Ошибка записи')
   need([p.read_bytes() for p in paths]==out,'Итоговые файлы не совпали')
  except BaseException:
   for i in reversed(done):
    if paths[i].read_bytes()==out[i]:atomic(paths[i],before[i])
   raise
 need([H(p.read_bytes()) for p in paths]==[goal,FULL],'Итоговые хеши не совпали')
 v={(n,i):s.decode('utf8','replace').translate(DEC) for n,i,p,ptr,s in rows(full)}
 for i,s in [(13,'Прочность'),(17,'Материалы:'),(18,'Материал 1:'),(19,'Материал 2:'),(20,'Материал 3:'),(10,'Другие улучшения')]:
  need(v['shop',i]==s,'Полная подпись не совпала: '+s)
 print('PASS: полные подписи восстановлены; 12 категорий сохранены.')
 print('DLL SHA256:',goal)
 print('msg.bin SHA256:',FULL)
 print('ИТОГ: STATIC PASS; реальные экраны NOT TESTED. EXE, сценарии, рецепты и сохранения не менялись.')
 if mode=='test':
  log=game/'YuiRuntime.log'
  if log.exists():
   safe(log);lines=[s for s in log.read_text(encoding='utf8',errors='replace').splitlines() if 'YuiRuntime R4:' in s or 'Kamiyama:' in s]
   if lines:print('Последние события (могут относиться к предыдущему запуску):\n'+'\n'.join(lines[-5:]))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--game',type=Path,required=True);a.add_argument('--mode',choices=('install','test','restore'),required=True);q=a.parse_args()
 try:run(q.game.absolute(),q.mode)
 except Exception as x:print('ОШИБКА:',x,file=sys.stderr);sys.exit(1)
