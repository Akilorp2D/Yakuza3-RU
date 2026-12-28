"""Transactional update: complete button width table and idle hints."""
from pathlib import Path
import argparse,hashlib,json,os,sys,tempfile,subprocess
ROOT=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
EXE='8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'
R2='aa34c5b46494b1e76b62722943e325d23a58b689beeeba5a63d57db82f11e176'
CSE='8516e834ce9945960347c055fb7dc0fbe179888b50f28e7deb184207e70743f0'
FONTS={'2f73b0e0470829404818c33aa4a7751acbf3c4571640b6028f19303576a6b7e1','bf852df869ac4bd466a2464a525eb635e97c71f83d4a775996c825420a33ff4e'}
CONFIGS={('; Yui Runtime R2 (managed)\r\n[Features]\r\nHUD='+str(a)+'\r\nName='+str(b)+'\r\nButtons=1\r\n').encode():(a,b) for a,b in [(0,0),(0,1),(1,0),(1,1)]}
def check(ok,message):
    if not ok:raise ValueError(message)
def safe(p):
    for x in (p,*p.parents):
        if x.is_symlink() or getattr(x,'is_junction',lambda:False)():raise ValueError('Недопустимая ссылка: '+str(x))
def read(p):safe(p);return p.read_bytes()
def closed():
    if os.name=='nt':
        p=subprocess.run(['tasklist','/FI','IMAGENAME eq Yakuza3.exe','/FO','CSV','/NH'],capture_output=True,check=True)
        if b'yakuza3.exe' in p.stdout.lower():raise ValueError('Закройте игру')
def atomic(p,b):
    fd,tmp=tempfile.mkstemp(prefix='.YuiRuntimeR3-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
        check(H(Path(tmp).read_bytes())==H(b),'Ошибка временного файла')
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def manifest():
    m=json.loads(read(ROOT/'Manifest.json'))
    for rel,h in m['files'].items():check(H(read(ROOT/rel))==h,'Пакет повреждён '+rel)
    return m
def upgrade(b,sp):
    if H(b)==sp['after']:return b
    check(H(b)==sp['before'] and len(b)==sp['size'],'Неизвестная версия sprite_en.par')
    out=bytearray(b)
    for o,x,y in sp['ranges']:
        x,y=bytes.fromhex(x),bytes.fromhex(y)
        check(len(x)==len(y) and 0<=o<=len(out)-len(x) and out[o:o+len(x)]==x,'Несовпадение исходных байтов')
        out[o:o+len(y)]=y
    check(H(out)==sp['after'],'Не совпал итоговый хеш')
    return bytes(out)
def qa(sp):
    rows=sp['rows'];table=sp['table']
    check(len(rows)==38 and len(table)==76 and len(sp['ranges'])==33,'Неполная таблица')
    check(len({r['rva'] for r in table})==76 and len({r['rva'] for r in rows})==38,'Дубликаты')
    by={r['rva']:r for r in table}
    for r in rows:
        t=by[r['rva']]
        check(t['new']==r['width'] and t['orig'][4]==r['canvas'] and r['bbox'][2]<=r['width']<=r['canvas'],'Нарушена геометрия '+r['name'])
        check(r['ink'][2]<=r['width'] and r['ink'][1]>=5 and r['ink'][3]<=31,'Нарушены границы надписи '+r['name'])
    print('PASS: 76 записей, 38 текстовых кнопок, 33 дополнительных текстуры, 38 проверок ширины.')
def idle_qa(b,plan):
    from par import paris
    import struct
    check(H(b)==plan['after'] and len(b)==plan['after_size'],'boot не совпал с итоговой версией')
    entries=paris(b);check(len(entries)==25,'Нарушена структура boot')
    ent=next(e for e in entries if e.name=='boot_en/explanation.bin')
    d=ent.decoded(b);check(H(d)==plan['member_after'],'Неверная таблица напоминаний')
    n=struct.unpack_from('>I',d,4)[0];pos=16+64*n
    mapping=json.loads(read(ROOT/'glyphmap.json'));dec=str.maketrans({v:k for k,v in mapping.items()})
    audit=json.loads(read(ROOT/'IdleHintsAudit.json'))
    found=False
    for i in range(n):
        at=16+64*i;name=d[at:at+48].split(b'\0')[0].decode('ascii');t,c,size,_=struct.unpack_from('>4I',d,at+48);part=d[pos:pos+size];pos+=size
        if name=='EXPLANATION':
            check((t,c)==(0,203),'Неверное количество реплик')
            strings=part.split(b'\0',203)
            check(len(strings)==204 and strings[-1]==b'','Неверные границы строк');strings=strings[:-1]
            check(sum(bool(x) for x in strings)==189 and max(map(len,strings))==plan['max_utf8']<=255,'Нарушен лимит текста')
            for j,(raw,row) in enumerate(zip(strings,audit)):
                text=raw.decode('utf8').translate(dec)
                check(row['row']==j and text==row['ru'] and len(raw)==row['utf8_size'] and row['new_step_stop']==len(raw),'Неверная реплика '+str(j))
            check(len(strings)==len(audit)==203,'Не все реплики проверены')
            found=True
    check(found and pos==len(d),'Неверная структура полей')
def upgrade_idle(b,plan):
    if H(b)==plan['after']:idle_qa(b,plan);return b
    check(H(b)==plan['before'] and len(b)==plan['before_size'],'Неизвестная версия boot_en.par')
    from par import paris
    entries=paris(b);old=next(e for e in entries if e.name=='boot_en/explanation.bin')
    check(len(entries)==25 and H(old.decoded(b))==plan['member_before'],'Исходный ресурс напоминаний не совпал')
    out=bytearray(b);o=plan['record'];x,y=bytes.fromhex(plan['record_before']),bytes.fromhex(plan['record_after'])
    check(old.record==o and len(x)==len(y)==16 and out[o:o+len(x)]==x,'Несовпадение исходного boot')
    out[o:o+len(y)]=y;out.extend(bytes.fromhex(plan['append']));out=bytes(out)
    idle_qa(out,plan)
    for a,c in zip(entries,paris(out)):
        check(a.name==c.name and a.record==c.record,'Нарушено оглавление boot')
        if a.name!=old.name:check(a==c and a.raw(b)==c.raw(out) and a.decoded(b)==c.decoded(out),'Изменился посторонний ресурс '+a.name)
    return out

def run(game,backup,mode,check_game=True):
    game=game.absolute();backup=backup.absolute();safe(game);safe(backup)
    check(not(game==backup or game in backup.parents or backup in game.parents),'Резервная папка вне игры')
    closed();m=manifest();sp=json.loads(read(ROOT/'SpritePlan.json'));qa(sp)
    ip=json.loads(read(ROOT/'IdlePlan.json'));check(ip['count']==203 and ip['nonempty']==189 and ip['max_utf8']<=255,'План напоминаний повреждён')
    print('PASS: 203 напоминания, 189 непустых, максимум',ip['max_utf8'],'байт UTF-8.')
    if check_game:check(H(read(game/'Yakuza3.exe'))==EXE,'Неизвестный EXE')
    ini=read(game/'YuiRuntime.ini')
    check(ini in CONFIGS,'Неизвестная конфигурация R2. Установите Combined Fixes R1 перед этим обновлением.')
    flags=CONFIGS[ini]
    if check_game and mode!='restore':
        if flags[0]:check(H(read(game/'data/2d/cse_en.par'))==CSE,'Неизвестный архив HUD')
        if flags[1]:check(H(read(game/'data/fontpar/font_hd_en.par')) in FONTS,'Неизвестный архив шрифта')
    paths=[game/'data/2d/sprite_en.par',game/'dinput8.dll',game/'data/bootpar/boot_en.par']
    before=[read(p) for p in paths];actual=[H(b) for b in before];newdll=read(ROOT/'payload/dinput8.dll')
    goal=[sp['after'],H(newdll),ip['after']];old=[sp['before'],R2,ip['before']];statefile=backup/'state.json'
    if mode=='test':
        check(actual==goal,'Общее обновление не установлено полностью');idle_qa(before[2],ip)
        print('PASS: спрайты, DLL R3 и сюжетные напоминания совпали; HUD/Name='+str(flags)+'; Buttons=1')
        log=game/'YuiRuntime.log';safe(log)
        if log.exists():print('\n'.join(log.read_text(encoding='utf8',errors='replace').splitlines()[-30:]))
        return
    if mode=='restore':
        check(statefile.exists(),'Нет резервной копии новой установки')
        state=json.loads(read(statefile));check(state['game']==str(game) and state['goal']==goal,'Другая установка')
        dest=[read(backup/f'{i}.before') for i in range(3)]
        check([H(b) for b in dest]==state['before'] and all(h in (a,b) for h,a,b in zip(actual,state['before'],goal)),'Неизвестные/повреждённые файлы')
    else:
        if actual==goal:print('PASS: уже установлено');return
        if statefile.exists():
            state=json.loads(read(statefile));check(state['game']==str(game) and state['goal']==goal,'Другая установка')
            check([H(read(backup/f'{i}.before')) for i in range(3)]==state['before'],'Резервная копия повреждена')
            check(all(h in (a,b) for h,a,b in zip(actual,state['before'],goal)),'Неизвестный файл')
        else:
            check(actual[:2] in (old[:2],goal[:2]) and actual[2] in (old[2],goal[2]),'Требуется Combined Fixes R1 (с Runtime R2 или R3). Ничего не изменено.')
        dest=[upgrade(before[0],sp),newdll,upgrade_idle(before[2],ip)]
        check([H(b) for b in dest]==goal,'Ошибка итоговых хешей')
        if not statefile.exists():
            backup.mkdir(parents=True,exist_ok=True)
            for i,b in enumerate(before):
                p=backup/f'{i}.before';safe(p)
                if p.exists():check(H(read(p))==H(b),'Существующая резервная копия отличается')
                else:atomic(p,b)
            atomic(statefile,json.dumps({'game':str(game),'before':actual,'goal':goal}).encode())
    closed();check([H(read(p)) for p in paths]==actual,'Файлы изменились во время проверки')
    done=[]
    try:
        for i,p in enumerate(paths):
            if before[i]==dest[i]:continue
            closed();check(H(read(p))==actual[i],'Файл изменился')
            atomic(p,dest[i]);done.append(i);check(H(read(p))==H(dest[i]),'Ошибка результата')
        check([H(read(p)) for p in paths]==[H(x) for x in dest],'Ошибка результата')
    except BaseException:
        for i in reversed(done):
            if H(read(paths[i]))==H(dest[i]):atomic(paths[i],before[i])
        raise
    if mode=='install':idle_qa(read(paths[2]),ip)
    for p,b in zip(paths,dest):print(p.name,'PASS',H(b))
    print('PASS: '+('установлены все размеры кнопок R3 и сюжетные напоминания' if mode=='install' else 'предыдущая версия восстановлена')+'. INI, EXE, игровые сценарии WDR и сохранения не изменены. Реальный экран NOT TESTED.')
def main():
    a=argparse.ArgumentParser();a.add_argument('--game',type=Path,required=True);a.add_argument('--backup',type=Path,required=True);a.add_argument('--mode',choices=('install','test','restore'),required=True);v=a.parse_args()
    try:run(v.game,v.backup,v.mode)
    except Exception as e:print('ОШИБКА:',e,file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
