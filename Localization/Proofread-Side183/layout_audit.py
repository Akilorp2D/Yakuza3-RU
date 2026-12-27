"""Reproducible two-pass reflow: original character model then screenshot-calibrated orphan estimate."""
import json,shutil,subprocess,sys
from pathlib import Path
src=Path('layout-base.par')
shutil.copyfile(src,'layout-original-base.par')
try:
 subprocess.run([sys.executable,'layout_audit_chars.py'],check=True)
 first=json.loads(Path('layout-review.json').read_text())
 shutil.copyfile('candidate.par',src)
 subprocess.run([sys.executable,'layout_audit_pixel.py'],check=True)
 second=json.loads(Path('layout-review.json').read_text())
finally:
 shutil.copyfile('layout-original-base.par',src)
changes={(x['scene'],x['offset']):x for x in first['changes']}
for x in second['changes']:
 key=(x['scene'],x['offset'])
 if key in changes:
  assert changes[key]['after']==x['before']
  x={**x,'before':changes[key]['before'],'reason':changes[key]['reason']+'+'+x['reason']}
 changes[key]=x
second['changes']=list(changes.values());second['baseline']=first['baseline']
second['excluded']=first['excluded']+second['excluded'];second['oversize']=first['oversize']+second['oversize']
second['remaining']=first['remaining']+second['remaining'];second['character_counts']=first['counts']
Path('layout-review.json').write_text(json.dumps(second,ensure_ascii=False,indent=2))
assert not second['remaining']
print('Merged changes',len(changes),'pixel estimate only.')
