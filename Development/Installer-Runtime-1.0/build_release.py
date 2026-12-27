from pathlib import Path
import hashlib,struct,os,subprocess
R=Path(__file__).parent.resolve()
D=R/'dist'
D.mkdir(exist_ok=True)
P=D/'release-payload.zip';M=D/'manifest.json'
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
env=dict(os.environ,GOOS='windows',GOARCH='amd64',CGO_ENABLED='0',GO111MODULE='off')
loader=D/'loader.exe';out=D/'Yakuza3_Yui_RU_Setup_1.0.exe'
subprocess.run(['go','build','-trimpath','-ldflags',f'-s -w -X main.manifestSHA={H(M)} -X main.payloadSHA={H(P)}','-o',str(loader),'.'],cwd=R/'installer',env=env,check=True)
b=loader.read_bytes();assert H(M).encode() in b and H(P).encode() in b
out.write_bytes(b+P.read_bytes()+b'YUI3RUPAYLOAD-V1'+struct.pack('<Q',len(b)))
print(H(out),out.name)
