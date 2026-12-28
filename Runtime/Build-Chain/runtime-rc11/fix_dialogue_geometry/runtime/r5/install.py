from pathlib import Path
import os,sys,stat,subprocess,tempfile,argparse,hashlib
from windows_keyboard_qa import run as keyboard_qa
ROOT=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
OLD='483459b03e0cc8f808a3696d974f07ed0dd16c8f848034f98ab05782760b6c65'
NEW='21cdcfb02633ac00ff7d907ba495b2421c18e896cce083e7afc464252d216d47'
EXE='8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'
def need(x,msg):
 if not x:raise RuntimeError(msg)
def safe(p):
 for a in (p,*p.parents):
  s=a.lstat();need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'Недопустимая ссылка '+str(a))
def closed():
 if os.name=='nt':
  p=subprocess.run(['tasklist','/FI','IMAGENAME eq Yakuza3.exe','/FO','CSV','/NH'],capture_output=True,check=True)
  need(b'yakuza3.exe' not in p.stdout.lower(),'Закройте игру')
def run(game,mode):
 p=game/'dinput8.dll';exe=game/'Yakuza3.exe'
 for a in (p,exe):safe(a)
 need(H(exe.read_bytes())==EXE,'Неизвестный EXE')
 old=(ROOT/'dinput8.before.dll').read_bytes();new=(ROOT/'dinput8.after.dll').read_bytes()
 need(H(old)==OLD and H(new)==NEW,'Повреждена DLL в архиве')
 before=p.read_bytes();need(H(before) in (OLD,NEW),'Неизвестный Runtime, изменений нет')
 goal=old if mode=='restore' else new
 if mode=='test':need(before==goal,'Исправление не установлено')
 else:
  closed()
  if os.name=='nt':
   pay=ROOT/('dinput8.before.dll' if mode=='restore' else 'dinput8.after.dll')
   rc=subprocess.run([sys.executable,'-X','utf8','-c','import ctypes,sys; d=ctypes.WinDLL(sys.argv[1]); assert d.DirectInput8Create; print("Windows loader PASS")',str(pay)],capture_output=True,encoding='utf8')
   need(rc.returncode==0,'Windows не загрузил DLL: '+rc.stderr);print(rc.stdout.strip())
  if before!=goal:
   fd,tmp=tempfile.mkstemp(prefix='.Yui-Hostess-Input-',dir=p.parent)
   try:
    with os.fdopen(fd,'wb') as f:f.write(goal);f.flush();os.fsync(f.fileno())
    need(Path(tmp).read_bytes()==goal,'Ошибка временной записи')
    closed();need(p.read_bytes()==before,'Файл изменился во время проверки')
    os.replace(tmp,p)
   finally:
    if os.path.exists(tmp):os.unlink(tmp)
 need(p.read_bytes()==goal,'Итоговый файл не совпал')
 if mode!='restore':
  print(keyboard_qa());print('PASS: Runtime R5. Геометрия Камиямы, HUD и кнопки R4 сохранены.')
  print('Ввод: физическая клавиша преобразуется в Unicode до ANSI. Лимит имени = 11 байт.')
 else:print('PASS: точный откат к Runtime R4')
 print('SHA256 DLL:',H(goal));print('EXE, ресурсы, INI и сохранения не изменены. Реальная игра: NOT TESTED.')
 if mode=='test':
  log=game/'YuiRuntime.log'
  if log.exists():
   safe(log);lines=[x for x in log.read_text(encoding='utf8',errors='replace').splitlines() if 'Name:' in x or 'YuiRuntime R' in x]
   if lines:print('Последние события (могут относиться к старому запуску):\n'+'\n'.join(lines[-20:]))
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--game',type=Path,required=True);a.add_argument('--mode',choices=('install','test','restore'),required=True);q=a.parse_args()
 try:run(q.game.absolute(),q.mode)
 except Exception as x:print('ОШИБКА:',x,file=sys.stderr);sys.exit(1)
