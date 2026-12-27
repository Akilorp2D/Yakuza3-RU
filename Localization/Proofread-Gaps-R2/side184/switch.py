import argparse,hashlib,json,sys
from pathlib import Path
from safe import checked_path,closed,write_atomic
from par_reader import paris
from dialogue_timing_qa import audit as timing_audit
from flow_qa import audit as flow_audit
from layout_verify import verify_layout
if (Path(__file__).parent/'color-repair-report.json').exists():
 from color_repair import verify as color_verify
ROOT=Path(__file__).parent
sha=lambda b:hashlib.sha256(b).hexdigest()
PLAN_SHA='1c564a2bb3dbdd81dabea41787f2c6643ee7bf238b5ca52c50147c2a0b203b0b'
def verify(t,b,game):
 assert sha(b)==t['sha']['fixed']
 es={e.name:e for e in paris(b)}
 if t['path'].endswith('wdr.par'):
  assert {k:sha(e.raw(b)) for k,e in es.items()}==t['members']
  c=checked_path(game/'data/wdr_par_en/common.par').read_bytes()
  timing=json.loads((ROOT/'timing-reference.json').read_text(encoding='utf-8'));flow=json.loads((ROOT/'flow-reference.json').read_text(encoding='utf-8'))
  assert sha(c)==timing['common_sha']
  a=timing_audit(b,c,timing);f=flow_audit(b,c,flow,timing)
  assert a['status']=='PASS' and f['status']=='MODEL_PASS',(a,f)
  assert a['counts']['text_rows']==57402 and a['counts']['commands']==313972 and a['counts']['mandatory_commands']==137054
  if (ROOT/'color-repair-report.json').exists():
   cr=json.loads((ROOT/'color-repair-report.json').read_text(encoding='utf-8'));print('Цветовые позиции:',color_verify(b,cr),'PASS; экран NOT TESTED',flush=True)
  v=verify_layout(b);assert v['status']=='MODEL_PASS',v
  print('Переносы: MODEL_PASS;',v['counts'],flush=True)
  dr=json.loads((ROOT/'dense-layout-report.json').read_text(encoding='utf-8'));assert sha(b)==dr['fixed']
  print('Плотность строк: MODEL_PASS;',dr['counts']['fixed'],'изменений; фактическое отображение NOT TESTED.',flush=True)
  print('Диалоги: PASS; 57402 записей, 313972 команды и 137054 обязательные команды.',flush=True)
 else:
  assert {k:sha(e.decoded(b)) for k,e in es.items()}==t['members']
  count=0
  for k,e in es.items():
   rs=[l.split('\t',2) for l in e.decoded(b).decode('utf-16').splitlines()]
   assert all(len(l)==3 for l in rs) and sha(repr([l[:2] for l in rs]).encode())==t['timing'][k]
   count+=len(rs)
  assert count==3190
  print('Субтитры: PASS; 149 сцен, 3190 интервалов показа.',flush=True)
def run(mode,game,work):
 game=checked_path(game);work=checked_path(work)
 assert game!=work and game not in work.parents and work not in game.parents
 raw=(ROOT/'plan.json').read_bytes();assert sha(raw)==PLAN_SHA;p=json.loads(raw)
 assert sha(checked_path(game/'Yakuza3.exe').read_bytes())==p['exe'],'Неизвестный EXE'
 for n,h in p['refs'].items():assert sha((ROOT/n).read_bytes())==h,'Повреждён отчёт/эталон'
 current=[]
 for t in p['targets']:
  dest=checked_path(game/t['path']);cur=dest.read_bytes();h=sha(cur)
  assert h in t['sha'].values(),'Несовместимый ресурс '+t['path']
  variant=next(k for k in reversed(t['sha']) if t['sha'][k]==h)
  print(t['path'],variant,flush=True)
  current.append((t,dest,cur,variant))
 if mode=='status':return
 if mode=='test':
  for t,dest,cur,variant in current:verify(t,cur,game)
  print('ИТОГ: STATIC/MODEL PASS; реальный экран: NOT TESTED')
  return
 closed();work.mkdir(parents=True,exist_ok=True)
 changes=[];backs=[]
 for t,dest,cur,variant in current:
  back=checked_path(work/(dest.name+'.before'))
  if mode=='restore':
   assert back.exists(),'Нет резервной копии '+dest.name
   b=back.read_bytes();assert sha(b) in t['sha'].values()
  else:
   if variant=='fixed':b=cur
   elif 'patches' in t:
    b=bytearray(cur)
    for q in t['patches']:
     o=q['offset'];n=q['size'];a=q['variants'][variant];z=q['variants']['fixed'];x=(ROOT/a['file']).read_bytes();y=(ROOT/z['file']).read_bytes()
     assert len(x)==len(y)==n and sha(x)==a['sha'] and sha(y)==z['sha'] and cur[o:o+n]==x
     b[o:o+n]=y
    b=bytes(b)
   else:b=(ROOT/t['payload']).read_bytes()
   verify(t,b,game)
   backs.append((t,back,cur))
  if cur!=b:changes.append((dest,cur,b))
 for t,back,cur in backs:
  if not back.exists():write_atomic(back,cur)
  assert sha(back.read_bytes()) in t['sha'].values(),'Несовместимая резервная копия'
 committed=[]
 try:
  for dest,a,b in changes:
   try:write_atomic(dest,b,sha(a))
   except Exception:
    if sha(dest.read_bytes())==sha(b):committed.append((dest,a,b))
    raise
   committed.append((dest,a,b))
 except BaseException:
  for dest,a,b in reversed(committed):write_atomic(dest,a,sha(b))
  raise
 print(f'PASS: {"установлена вычитка побочных историй" if mode=="install" else "восстановлена предыдущая версия"}; изменено файлов: {len(committed)}. EXE и сохранения не менялись.')
def main():
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['install','restore','test','status']);p.add_argument('--game',type=Path,required=True);p.add_argument('--work',type=Path,required=True);a=p.parse_args()
 try:run(a.mode,a.game,a.work)
 except Exception as e:print('ОШИБКА:',e,file=sys.stderr);return 1
 return 0
if __name__=='__main__':sys.exit(main())
