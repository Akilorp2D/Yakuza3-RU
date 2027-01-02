"""Use the packaging fixture to create three synthetic executables with isolated lock."""
import argparse,pathlib,hashlib
a=argparse.ArgumentParser()
for k in ('installer','legacy-installer','r3-installer','fixture','out'):a.add_argument('--'+k,type=pathlib.Path,required=True)
x=a.parse_args();d=x.fixture.resolve();o=x.out.resolve();assert not o.exists();o.mkdir(parents=True)
h=lambda f:hashlib.sha256(f.read_bytes()).hexdigest()
pins={'5a97dd0e7215cd0ffcedd592d848029fc37014081d24b7ec231423d455afd21b':h(d/'legacy.json'),'0a8013064ee77d3827062c25bd8b54507b8061602af136b36c3b03f0d8e60764':h(d/'prior-rec.json'),'db08803e432d7f520796cc3a4327e96925b6cc39d3b581dae70a44723666b9e1':h(d/'prior-pol.json')}
# The old synthetic fixture gives R3 and R4 the same prior data; exact R4
# migration is covered separately using real R4 binaries and manifests.
pins.update({'5866b3b0fb484adac866b5b2b8c1f73e636497833fda2083fe25e21d0a2ff304':h(d/'prior-rec.json'),'9514d148a7f7963b5f3d33f90a7cca13c170ccbd380442817b887eeebf1d2134':h(d/'prior-pol.json')})
lock_suffix=hashlib.sha256(str(o).encode()).hexdigest()[:12]
for root,prefix in ((x.installer,'Final-'),(x.legacy_installer,'Legacy-'),(x.r3_installer,'R3-')):
    for name in ('Installer.cs','Transactions.cs'):
        s=(root/name).read_text('utf-8-sig')
        for real,fake in pins.items():s=s.replace(real,fake)
        s=s.replace(r'Global\Yakuza3RU.Installation.Transaction.v1',r'Global\Yakuza3RU.Installation.Transaction.QA'+lock_suffix)
        (o/(prefix+name)).write_text(s,'utf8')
print('Synthetic source copies only: all historical and current fixture pins, unique operation lock.')
