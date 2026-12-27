from pathlib import Path
import struct,hashlib,sys
D=Path(__file__).parent/'rc2-work'
if len(sys.argv)!=3:raise SystemExit('Usage: python append_payload.py loader.exe installer.exe')
loader=Path(sys.argv[1]).read_bytes();payload=(D/'release-payload.zip').read_bytes();manifest=(D/'manifest.json').read_bytes()
for x in (payload,manifest):assert hashlib.sha256(x).hexdigest().encode() in loader, 'Missing pinned hash in loader'
p=Path(sys.argv[2]);p.write_bytes(loader+payload+b'YUI3RUPAYLOAD-V1'+struct.pack('<Q',len(loader)))
print(hashlib.sha256(p.read_bytes()).hexdigest())
