import argparse,hashlib
from pathlib import Path
H=lambda b:hashlib.sha256(b).hexdigest()
OLD='b84f806711ca5d89e8717894f70d9d98d83c2541a0908f52a3aadc550baf16fe'
NEW='fc6a6854eb90406ed31f232a5d96557b1c651b359514f7f95a1186f7adf0b011'
def rename(d):
    if H(d)!=OLD:raise ValueError('input is not exact supported previous DLL')
    d=bytearray(d)
    for off,old,new,enc in [(18156,'YuiRuntime.log','Yakuza3RU.log','utf-16le'),(18186,'YuiRuntime.ini','Yakuza3RU.ini','utf-16le'),(18216,'YuiRuntime R7-4: initialize','Yakuza3RU: initialize','ascii')]:
        a=old.encode(enc);v=new.encode(enc);null='\0'.encode(enc)
        if d[off:off+len(a)]!=a or d[off+len(a):off+len(a)+len(null)]!=null:raise ValueError('unexpected literal at '+str(off))
        if len(v)>len(a):raise ValueError('new literal too long')
        d[off:off+len(a)]=v.ljust(len(a),b'\0')
    if H(d)!=NEW:raise ValueError('unexpected final DLL hash')
    return bytes(d)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    d=rename(a.source.read_bytes())
    with a.output.open('xb') as f:f.write(d)
    print('PASS SHA256',H(d))
