"""Private build input: exact previously distributed RC1 ZIP, supplied locally.
No downloading game assets. The game archive payload is not included in this source bundle.
"""
from pathlib import Path
import sys,zipfile,struct,hashlib
D=Path(__file__).parent/'rc2-work'
h=lambda b:hashlib.sha256(b).hexdigest()
if len(sys.argv)!=2:raise SystemExit('Usage: python prepare_rc1.py /path/to/RC1.zip')
with zipfile.ZipFile(sys.argv[1]) as z:
 b=z.read('Yakuza3_Yui_RU_Setup_RC1.exe')
assert h(b)=='4471c59b840c8be5e7cdcb8957931aa2ebba0b997ceec28edebd253afd78fa0e'
assert b[-24:-8]==b'YUI3RUPAYLOAD-V1'
off=struct.unpack('<Q',b[-8:])[0];payload=b[off:-24]
assert h(payload)=='59ac512f420707f2fa1a8693c845c1499e19d28d60d601464f934c6dd4f0cb6f'
D.mkdir(exist_ok=True);(D/'payload.zip').write_bytes(payload)
with zipfile.ZipFile(D/'payload.zip') as z:
 for src,dst,sha in [('payload/06.full','boot_en.par','e754d18f0107d238e279c99c48110ca0b0b542d1421ce0ee6c208634cc31d050'),('payload/08.full','msg.bin','d9ef757e2100f9c2fca3d81bb97d39c2c952846717e1b60bd7709d66ff7c0faa')]:
  data=z.read(src);assert h(data)==sha;(D/dst).write_bytes(data)
print('RC1 input hashes verified')
