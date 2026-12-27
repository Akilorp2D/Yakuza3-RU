"""Install exact R7 or Chart R1 -> complete chart correction."""
from pathlib import Path
import argparse,hashlib,json,os,struct,subprocess,sys,uuid
from par_reader import paris
ROOT=Path(__file__).resolve().parent
PLAN_SHA='cf14e15ee99cb73211f5098916c0c3445eb992ed1bf5738eda8a53b98d8fb935'
def sha(x):return hashlib.sha256(x).hexdigest()
def fail(s):raise ValueError(s)
def safe(p):
 p=Path(p).absolute()
 for a in (p,*p.parents):
  if a.is_symlink() or getattr(a,'is_junction',lambda:False)():fail('Путь содержит ссылку или junction: '+str(a))
 return p
def closed():
 if os.name=='nt':
  p=subprocess.run(['tasklist','/FI','IMAGENAME eq Yakuza3.exe','/FO','CSV','/NH'],capture_output=True,check=True)
  if b'yakuza3.exe' in p.stdout.lower():fail('Закрой игру.')
def write_atomic(p,b):
 tmp=p.with_name(p.name+'.yui-'+uuid.uuid4().hex)
 try:
  with tmp.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
  if sha(tmp.read_bytes())!=sha(b):fail('Подготовленный файл повреждён.')
  os.replace(tmp,p)
 finally:
  if tmp.exists():tmp.unlink()
def read_plan():
 data=(ROOT/'chart-plan.json').read_bytes()
 if sha(data)!=PLAN_SHA:fail('План исправления повреждён.')
 p=json.loads(data);payload={}
 for r in p['members']:
  m=(ROOT/r['payload']).read_bytes()
  if sha(m)!=r['after_sha'] or len(m)!=r['after_size']:fail('Ресурс исправления повреждён.')
  payload[r['name']]=m
 return p,payload
def build(b,p,payload):
 h=sha(b)
 if h not in p['accepted']:fail('Неизвестный pause_en.par.')
 es={e.name:e for e in paris(b)};q=bytearray(b)
 for r in p['members']:
  e=es[r['name']];m=payload[r['name']]
  if e.record!=r['record'] or e.offset!=r['offset'] or e.flags!=0 or e.length!=r['old_sizes'][h] or sha(e.decoded(b))!=r['old_hashes'][h]:fail('Не совпадает структура ресурса.')
  q[e.offset:e.offset+r['capacity']]=m+bytes(r['capacity']-len(m));struct.pack_into('>II',q,e.record+4,len(m),len(m))
 q=bytes(q)
 if sha(q)!=p['after']:fail('Не совпадает конечный SHA256.')
 return q
def run(game,work,mode,guard=True):
 p,m=read_plan();game=safe(game);work=safe(work)
 if game==work or game in work.parents or work in game.parents:fail('Резервная папка должна быть отдельной от игры.')
 if guard:
  closed();h=json.loads((ROOT/'baseline-exe.json').read_text())['exe'];exe=safe(game/'Yakuza3.exe')
  if not exe.is_file() or sha(exe.read_bytes())!=h:fail('Неизвестная версия EXE.')
 dst=safe(game/p['file']);bak=safe(work/'pause-before-chart-r2.par')
 b=dst.read_bytes();cur=sha(b)
 if cur not in (*p['accepted'],p['after']):fail('Неизвестная версия pause_en.par. Ничего не изменено.')
 prior=sha(bak.read_bytes()) if bak.exists() else None
 if prior and prior not in p['accepted']:fail('Повреждена резервная копия.')
 if mode=='check':
  print('PASS: '+('исправление R2 установлено.' if cur==p['after'] else 'Совместимый R7/Chart R1, можно установить.'));return
 if mode=='restore' and cur in p['accepted'] and not prior:print('PASS: изменений нет.');return
 want=prior if mode=='restore' else p['after']
 if cur==want:print('PASS: нужная версия уже установлена.');return
 if mode=='restore':
  if not bak.is_file():fail('Нет резервной копии.')
  q=bak.read_bytes()
 else:
  if prior and cur!=prior:fail('Резервная копия относится к другой исходной версии. Используйте отдельную рабочую папку.')
  q=build(b,p,m)
  if not bak.exists():
   work.mkdir(parents=True,exist_ok=True)
   with bak.open('xb') as f:f.write(b);f.flush();os.fsync(f.fileno())
   if sha(bak.read_bytes())!=cur:fail('Не удалось создать резервную копию.')
 if sha(q)!=want:fail('Подготовленный файл не совпадает с ожидаемым.')
 if guard:closed()
 if sha(dst.read_bytes())!=cur:fail('Файл изменился после проверки.')
 write_atomic(dst,q)
 if sha(dst.read_bytes())!=want:fail('Проверка записи не прошла; резервная копия сохранена.')
 print('PASS: '+('Предыдущая версия восстановлена.' if mode=='restore' else 'Полная корректировка схемы R2 установлена.')+' SHA256: '+want)
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('mode',choices=['check','install','restore']);a.add_argument('--game',type=Path,required=True);a.add_argument('--work',type=Path,required=True);v=a.parse_args()
 try:run(v.game,v.work,v.mode)
 except Exception as e:print('ОШИБКА:',e,file=sys.stderr);sys.exit(2)
