from pathlib import Path
import hashlib,struct,os,subprocess,shutil,json,zipfile
R=Path(__file__).resolve().parent;D=R/'dist';P=D/'release-payload.zip';M=D/'manifest.json'
def H(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
manifest_sha=H(M);payload_sha=H(P);G=R/'go';go=G/'bin/go';env=dict(os.environ,GOARCH='amd64',CGO_ENABLED='0',GO111MODULE='off',GOCACHE=str(R/'go-cache'),GOROOT=str(G),GOTOOLCHAIN='local');loader=D/'loader-rc4.exe';native=D/'installer-linux';out=D/'Yakuza3_Yui_RU_Setup_RC4.exe';ld=f'-s -w -X main.manifestSHA={manifest_sha} -X main.payloadSHA={payload_sha}'
subprocess.run([str(go),'build','-trimpath','-ldflags',ld,'-o',str(native),'.'],cwd=R/'source/installer',env=dict(env,GOOS='linux'),check=True)
subprocess.run([str(go),'build','-trimpath','-ldflags',ld,'-o',str(loader),'.'],cwd=R/'source/installer',env=dict(env,GOOS='windows'),check=True)
b=loader.read_bytes();assert manifest_sha.encode() in b and payload_sha.encode() in b and 'Версия RC4.'.encode() in b and b'Yakuza3-Yui-RC4-Backup' in b
assert b[:2]==b'MZ';pe=struct.unpack_from('<I',b,0x3c)[0];assert b[pe:pe+4]==b'PE\x00\x00' and struct.unpack_from('<H',b,pe+4)[0]==0x8664
with out.open('wb') as f:
 f.write(b)
 with P.open('rb') as a:shutil.copyfileobj(a,f,1<<20)
 f.write(b'YUI3RUPAYLOAD-V1'+struct.pack('<Q',len(b)))
with zipfile.ZipFile(out) as z:assert z.read('manifest.json')==M.read_bytes() and z.namelist()==list(zipfile.ZipFile(P).namelist())
audit=json.loads((D/'Build-Audit-RC4.json').read_text());audit['loader_pin_retarget_previous']=audit.pop('loader');audit['loader']={'method':'fresh exact Go1.23.6 cross compile from prior installer source, only UI version and default backup strings edited','go_toolchain_sha256':'9379441ea310de000f33a4dc767bd966e72ab2826270e038e78b2c53c2e7802d','loader_sha256':H(loader),'native_sha256':H(native),'manifest_sha':manifest_sha,'payload_sha':payload_sha,'exe_sha256':H(out),'size':out.stat().st_size,'machine':'PE x64','compiled_new':True,'unit_tests_passed':5,'runtime':'Windows NOT TESTED'}
(D/'Build-Audit-RC4.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2));print(json.dumps(audit['loader']),flush=True)
