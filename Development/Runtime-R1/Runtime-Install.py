from pathlib import Path
import argparse, hashlib, json, os, sys, tempfile

HERE=Path(__file__).resolve().parent
EXE_SHA='8d0ff71602c497dbb07b007c136a2c3ac69e34d3f4bb6e9dbffd451e146bc00b'
CSE_SHA='8516e834ce9945960347c055fb7dc0fbe179888b50f28e7deb184207e70743f0'
FONT_SHA='2f73b0e0470829404818c33aa4a7751acbf3c4571640b6028f19303576a6b7e1'

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def verify(p, expected):
    if not p.is_file() or p.is_symlink() or sha(p)!=expected:raise RuntimeError('Несовместимый или отсутствующий файл: '+str(p))

def cfg(feature):
    return ('; Yui Runtime R1 (managed)\r\n[Features]\r\nHUD='+str(int(feature in ('both','hud')))+'\r\nName='+str(int(feature in ('both','name')))+'\r\n').encode('ascii')

CONFIGS={cfg(f):f for f in ('both','hud','name')}

def atomic_new(path, data):
    # Write a temporary file in same directory then publish only if name is free.
    fd,tmp=tempfile.mkstemp(prefix='.YuiRuntime-',dir=path.parent)
    t=Path(tmp)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        if os.name=='nt':os.rename(t,path) # Windows rename refuses existing target
        else:os.link(t,path);t.unlink()
    finally:
        if t.exists():t.unlink()

def atomic_replace(path, data):
    fd,tmp=tempfile.mkstemp(prefix='.YuiRuntime-',dir=path.parent)
    t=Path(tmp)
    try:
        with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
        os.replace(t,path)
    finally:
        if t.exists():t.unlink()

def verify_package():
    manifest=json.loads((HERE/'Manifest.json').read_text(encoding='utf-8'))
    for rel,h in manifest['files'].items():verify(HERE/rel,h)
    return manifest['files']['payload/dinput8.dll']

def run(game, mode, feature, hashes=(EXE_SHA,CSE_SHA,FONT_SHA)):
    dll_sha=verify_package();game=game.resolve();ex=game/'Yakuza3.exe';dll=game/'dinput8.dll';ini=game/'YuiRuntime.ini'
    # Do not silently overwrite an existing ASI loader or user config.
    if dll.exists():verify(dll,dll_sha)
    if ini.exists() and (ini.is_symlink() or ini.read_bytes() not in CONFIGS):raise RuntimeError('Чужой или изменённый YuiRuntime.ini; ничего не перезаписываю.')
    if mode=='restore':
        # Only exact files owned by this package. EXE and saves are never touched.
        if dll.exists():dll.unlink()
        if ini.exists():ini.unlink()
        print('PASS: мод удалён. Сохранения и EXE не изменены. Журнал оставлен.');return
    verify(ex,hashes[0]);active=feature
    if mode=='test':
        verify(dll,dll_sha)
        if not ini.is_file():raise RuntimeError('Нет конфигурации мода')
        active=CONFIGS[ini.read_bytes()]
    if active in ('both','hud'):verify(game/'data/2d/cse_en.par',hashes[1])
    if active in ('both','name'):verify(game/'data/fontpar/font_hd_en.par',hashes[2])
    if mode=='install':
        prior=ini.read_bytes() if ini.exists() else None
        if prior is None:atomic_new(ini,cfg(active))
        elif prior!=cfg(active):atomic_replace(ini,cfg(active))
        try:
            if not dll.exists():atomic_new(dll,(HERE/'payload/dinput8.dll').read_bytes())
            verify(dll,dll_sha)
        except BaseException:
            if prior is None and ini.exists() and ini.read_bytes()==cfg(active):ini.unlink()
            elif prior is not None and ini.exists() and ini.read_bytes()==cfg(active):atomic_replace(ini,prior)
            raise
    print('PASS: файлы и конфигурация проверены; режим:',active)
    print('SHA256 DLL:',dll_sha)
    print('EXE и сохранения не менялись. Реальная игра: NOT TESTED.')
    log=game/'YuiRuntime.log'
    if mode=='test' and log.exists() and not log.is_symlink():
        print('Последние события:',log)
        for line in log.read_text(encoding='utf-8',errors='replace').splitlines()[-30:]:print(line)

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--game',type=Path,required=True);ap.add_argument('--mode',choices=['install','test','restore'],required=True);ap.add_argument('--feature',choices=['both','hud','name'],default='both');a=ap.parse_args()
    try:run(a.game,a.mode,a.feature)
    except (OSError,ValueError,RuntimeError) as e:print('БЛОКИРОВКА:',e,file=sys.stderr);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
