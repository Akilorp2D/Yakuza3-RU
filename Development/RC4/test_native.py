from pathlib import Path
import subprocess,hashlib,json,sys,os
R=Path(__file__).resolve().parent;D=R/'dist';G=R/'test'/'RC3-fixture';B=R/'test'/'RC3-rollback';C=json.loads((D/'AB-Manifest-RC4.json').read_text());native=D/'installer-linux';P=D/'release-payload.zip'
def H(p):
 if not p.exists():return None
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
S=H(G/'savegame.sav')
def state(which):
 assert H(G/'Yakuza3.exe')==C['exe'] and H(G/'savegame.sav')==S
 for t in C['targets']:assert H(G/t['path'])==t[which],(which,t['path'],H(G/t['path']),t[which])
def call(mode,expected=0,backup=B):
 p=subprocess.run([str(native),'-mode',mode,'-game',str(G),'-backup',str(backup),'-payload',str(P)],capture_output=True,encoding='utf-8');print(mode,p.returncode,flush=True); print(p.stdout,p.stderr,flush=True)
 assert p.returncode==expected,(mode,p.returncode,p.stderr);results.append({'mode':mode,'exit':p.returncode,'stdout':p.stdout,'stderr':p.stderr})
results=[];state('rc3');call('check');state('rc3');assert not B.exists();call('install');state('ru');j=json.loads((B/'journal.json').read_text());assert j['State']=='INSTALLED' and len(j['Files'])==4
for f in j['Files']:
 t=next(t for t in C['targets'] if t['path']==f['Path']);assert f['Before']==t['rc3'] and f['After']==t['ru'] and H(B/f['Backup'])==f['Before']
call('test');state('ru');call('install');state('ru')
# Test refusing third-party changes before a restore; restore the deliberate
# fixture corruption ourselves after confirming no other target was changed.
t=next(t for t in C['targets'] if t['path']=='data/db.ogre3/en/middle_file_reactive_obj_name.bin');p=G/t['path'];data=p.read_bytes();p.write_bytes(data+b'fixture-corruption');call('restore',2)
for q in C['targets']:
 if q['path']!=t['path']:assert H(G/q['path'])==q['ru']
assert p.read_bytes()==data+b'fixture-corruption';p.write_bytes(data);call('restore');state('rc3');assert json.loads((B/'journal.json').read_text())['State']=='RESTORED'
# Preflight arbitrary source mismatch: all target files preserved, backup absent.
p.write_bytes(data[:1]+b'unknown-fixture');wrong=p.read_bytes();snapshot={t['path']:H(G/t['path']) for t in C['targets']};badbackup=R/'test'/'RC3-unknown-blocked';call('install',2,badbackup);assert not badbackup.exists() and all(H(G/q)==h for q,h in snapshot.items()) and p.read_bytes()==wrong
f=next(f for f in j['Files'] if f['Path']==t['path']);p.write_bytes((B/f['Backup']).read_bytes());state('rc3')
report={'status':'PASS','baseline':'21 exact RC3 assets reconstructed from previous installer, exact user-uploaded Yakuza3.exe (not executed), synthetic save sentinel','real_go_linux_cli':True,'windows_installer_runtime':'NOT TESTED','checks':['RC3 exact 21 resources before','check no writes/no backup','install exact 4 modified resources and preserve 17','test all 21 dynamic SHA','idempotent install','restore refuses third-party corruption without touching remaining 20','restore exact 21 RC3 assets','unknown-source preflight refuses with no writes','EXE and synthetic save untouched'], 'journal_changes':len(j['Files']),'calls':results}
(D/'Native-Transaction-QA-RC4.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print('ALL NATIVE CLI TESTS PASS',flush=True)
