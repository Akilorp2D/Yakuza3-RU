from pathlib import Path
import argparse,hashlib,json,os,sys,tempfile,subprocess
ROOT=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
EXE='8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'
CSE='8516e834ce9945960347c055fb7dc0fbe179888b50f28e7deb184207e70743f0'
FONTS={'2f73b0e0470829404818c33aa4a7751acbf3c4571640b6028f19303576a6b7e1','bf852df869ac4bd466a2464a525eb635e97c71f83d4a775996c825420a33ff4e'}
R1='50da808007d951a1a44283351f4211071dd9fdf3d6c571d92a8ed69bba1a1dd5'
def cfg(a,b,version):
    return ('; Yui Runtime R'+str(version)+' (managed)\r\n[Features]\r\nHUD='+str(a)+'\r\nName='+str(b)+'\r\n'+('Buttons=1\r\n' if version==2 else '')).encode()
CFG1={cfg(a,b,1):(a,b) for a,b in [(1,1),(1,0),(0,1)]}
CFG2={cfg(a,b,2):(a,b) for a,b in [(1,1),(1,0),(0,1),(0,0)]}
def safe(p):
    for x in (p,*p.parents):
        if x.is_symlink() or getattr(x,'is_junction',lambda:False)():raise ValueError('Недопустимая ссылка: '+str(x))
def read(p):
    safe(p);return p.read_bytes() if p.exists() else None
def digest(b):return H(b) if b is not None else None
def closed():
    if os.name=='nt':
        p=subprocess.run(['tasklist','/FI','IMAGENAME eq Yakuza3.exe','/FO','CSV','/NH'],capture_output=True,check=True)
        if b'yakuza3.exe' in p.stdout.lower():raise ValueError('Закройте игру')
def atomic(p,b):
    if b is None:
        if p.exists():p.unlink()
        return
    fd,tmp=tempfile.mkstemp(prefix='.YuiRuntime-',dir=p.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
        assert H(Path(tmp).read_bytes())==H(b)
        os.replace(tmp,p)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def manifest():
    m=json.loads((ROOT/'Manifest.json').read_text(encoding='utf8'))
    for rel,h in m['files'].items():assert digest(read(ROOT/rel))==h,'Пакет повреждён '+rel
    return m
def upgrade_sprite(b,p):
    if H(b)==p['after']:return b
    assert H(b)==p['before'] and len(b)==p['size'],'Неизвестная версия sprite_en.par'
    out=bytearray(b)
    for o,x,y in p['ranges']:
        x,y=bytes.fromhex(x),bytes.fromhex(y)
        assert len(x)==len(y) and 0<=o<=len(out)-len(x) and out[o:o+len(x)]==x
        out[o:o+len(y)]=y
    assert H(out)==p['after']
    return bytes(out)
def run(game,backup,mode,check_game=True):
    game=game.absolute();backup=backup.absolute();safe(game);safe(backup)
    if game==backup or game in backup.parents or backup in game.parents:raise ValueError('Резервная папка вне игры')
    closed();m=manifest();sp=json.loads((ROOT/'SpritePlan.json').read_text(encoding='utf8'))
    if check_game and digest(read(game/'Yakuza3.exe'))!=EXE:raise ValueError('Неизвестный EXE')
    paths=[game/'data/2d/sprite_en.par',game/'dinput8.dll',game/'YuiRuntime.ini']
    before=[read(p) for p in paths];hs=[digest(x) for x in before];newdll=read(ROOT/'payload/dinput8.dll');newhash=H(newdll)
    if before[0] is None:raise ValueError('Нет игрового спрайта')
    if before[1] is None and before[2] is None:flags=(0,0)
    elif hs[1]==R1 and before[2] in CFG1:flags=CFG1[before[2]]
    elif hs[1]==newhash and before[2] in CFG2:flags=CFG2[before[2]]
    else:raise ValueError('Сторонний или неполный Runtime; ничего не изменено')
    if check_game and mode!='restore':
        if flags[0] and digest(read(game/'data/2d/cse_en.par'))!=CSE:raise ValueError('Неизвестный архив HUD')
        if flags[1] and digest(read(game/'data/fontpar/font_hd_en.par')) not in FONTS:raise ValueError('Неизвестный архив шрифта')
    dest=[upgrade_sprite(before[0],sp),newdll,cfg(*flags,2)] if mode!='restore' else None
    goal=[sp['after'],newhash,digest(cfg(*flags,2))]
    statefile=backup/'state.json'
    if mode=='test':
        assert hs==goal,'R2 не установлен полностью'
        print('PASS: пять кнопок, R2 DLL и параметры HUD/Name:',flags,'; реальный экран NOT TESTED')
        log=game/'YuiRuntime.log';safe(log)
        if log.exists():print('\n'.join(log.read_text(encoding='utf8',errors='replace').splitlines()[-30:]))
        return
    if mode=='install':
        assert [digest(x) for x in dest]==goal
        if hs==goal:print('PASS: уже установлено');return
        if statefile.exists():
            state=json.loads(statefile.read_text(encoding='utf8'));assert state['game']==str(game) and state['goal']==goal
            assert all(h in (old,new) for h,old,new in zip(hs,state['before'],goal))
            for i,h in enumerate(state['before']):
                assert digest(read(backup/f'{i}.before'))==h
        else:
            backup.mkdir(parents=True,exist_ok=True)
            for i,b in enumerate(before):
                p=backup/f'{i}.before'
                if p.exists():assert digest(read(p))==digest(b)
                elif b is not None:atomic(p,b)
            atomic(statefile,json.dumps({'game':str(game),'before':hs,'goal':goal}).encode())
    else:
        if not statefile.exists():raise ValueError('Нет резервной копии Runtime R2')
        state=json.loads(statefile.read_text(encoding='utf8'));assert state['game']==str(game)
        dest=[read(backup/f'{i}.before') for i in range(len(paths))]
        assert [digest(b) for b in dest]==state['before']
        assert all(h in (old,new) for h,old,new in zip(hs,state['before'],state['goal']))
    closed();assert [digest(read(p)) for p in paths]==hs
    done=[]
    try:
        for i,p in enumerate(paths):
            if before[i]==dest[i]:continue
            closed();assert digest(read(p))==hs[i]
            atomic(p,dest[i]);done.append(i);assert digest(read(p))==digest(dest[i])
    except BaseException:
        for i in reversed(done):
            if digest(read(paths[i]))==digest(dest[i]):atomic(paths[i],before[i])
        raise
    print('PASS: '+('полные подписи и Runtime R2 установлены' if mode=='install' else 'предыдущая версия DLL, INI и спрайтов восстановлена'))
    print('HUD/Name:',flags,'; EXE и сохранения не изменены. Реальный экран NOT TESTED.')
def main():
    a=argparse.ArgumentParser();a.add_argument('--game',type=Path,required=True);a.add_argument('--backup',type=Path,required=True);a.add_argument('--mode',choices=('install','test','restore'),required=True);v=a.parse_args()
    try:run(v.game,v.backup,v.mode)
    except Exception as e:print('БЛОКИРОВКА:',e,file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
