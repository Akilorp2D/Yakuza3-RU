from pathlib import Path
from par_reader import paris
from table_reader import fields
import struct,json,hashlib,zipfile,shutil,re
P=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
raw=(P/'pause-r7.par').read_bytes()
assert H(raw)=='9600af6d4f8ad2cfb68b777e3c771ae824e64fb41a7a1bb730acc109df916e77'
g=json.loads((P/'glyphmap.json').read_text());enc=str.maketrans(g);dec=str.maketrans({v:k for k,v in g.items()})
es=paris(raw); e=next(e for e in es if e.name=='pause_en/correlation_diagram.bin')
d=e.decoded(raw);ss=list(fields(d));src=dict((n,v) for _,n,_,_,v,_ in fields((P/'correlation_diagram.bin.src').read_bytes()))
a,n,t,c,v,tail=next(x for x in ss if x[1]=='EXPLANATION')
pref=b'\x00\x29';old='Взаимопонимание';new='Понимание'
assert dict(v)[pref].translate(dec)==old and dict(src[n])[pref]=='Mutual Understanding'
assert sum(p==pref for p,x in v)==1
orig=old.translate(enc).encode();replacement=new.translate(enc).encode()
assert len(replacement)<len(orig)
needle=pref+orig+b'\0';sub=pref+replacement+b'\0'
assert d.count(needle)==1 and e.flags==0
q=bytearray(d.replace(needle,sub));diff=len(d)-len(q);struct.pack_into('>I',q,a+56,struct.unpack_from('>I',d,a+56)[0]-diff)
q=bytes(q);rs=list(fields(q));assert len(ss)==len(rs)
for oldfield,newfield in zip(ss,rs):
 assert oldfield[:4]==newfield[:4] and oldfield[5]==newfield[5]
 if oldfield[1]!=n:assert oldfield==newfield
 else:assert newfield[4]==[(p,new.translate(enc) if p==pref else v) for p,v in oldfield[4]]
out=bytearray(raw);out[e.offset:e.offset+len(d)]=q+bytes(diff);struct.pack_into('>II',out,e.record+4,len(q),len(q));out=bytes(out)
assert len(out)==len(raw)
for f,h in zip(es,paris(out)):
 assert f.name==h.name
 if f.name==e.name:assert h.decoded(out)==q
 else:assert f==h and f.raw(raw)==h.raw(out)
(P/'pause-chart-r1.par').write_bytes(out)
plan={'resource':e.name,'file':'data/pausepar/pause_en.par','before':H(raw),'after':H(out),'offset':e.offset,'member_record':e.record,'old_member_size':len(d),'new_member_size':len(q),'old_member_sha':H(d),'new_member_sha':H(q),'row':'EXPLANATION/0x0029','old_text':old,'new_text':new,'source':'Mutual Understanding','same_size':len(raw),'other_members_unchanged':len(es)-1,'font_change':False,'layout':{'source_screenshot_px':{'text_x':860,'portrait_x':1059,'available':199,'old_width_approx':268,'new_width_estimate':162,'margin_estimate':37},'status':'ESTIMATE; runtime NOT TESTED'}}
folder=P/'hotfix';folder.mkdir(exist_ok=True)
(folder/'chart-plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf8')
(folder/'chart-member.bin').write_bytes(q)
print(json.dumps(plan,ensure_ascii=False,indent=2))
# Carry exact R7 QA, replacing ONLY expected pause hash and plan version.
with zipfile.ZipFile(P/'Yakuza3_Yui_RU_Unified_R7.zip') as z:
 for name in z.namelist():
  if '/' not in name and name.endswith(('.py','.json','.ps1')) and name not in ['manifest.json','baseline.json','unified_patch.py','Install-Yui-Yakuza3-RU.ps1']:
   (folder/name).write_bytes(z.read(name))
 base=json.loads(z.read('baseline.json')); (folder/'baseline-exe.json').write_text(json.dumps({'exe':base['exe']}))
p=json.loads((folder/'verification-plan.json').read_text());p['version']='Yui-RU-Unified-R7+Chart-R1';p['exact'][plan['file']]={'package':'Character-Chart-R1','expected':[plan['after']]};(folder/'verification-plan.json').write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf8')
f=folder/'verify_final.py';f.write_text(re.sub("PLAN_SHA='[a-f0-9]+'","PLAN_SHA='"+H((folder/'verification-plan.json').read_bytes())+"'",f.read_text()),encoding='utf8')
# Add all rows of the changed field to the existing deep indexed-table checks.
ref=json.loads((folder/'table-reference.json').read_text());sig=lambda x:H(json.dumps(x,ensure_ascii=True,separators=(',',':')).encode())
rr=next(x for x in rs if x[1]=='EXPLANATION')
ref[e.name+'::EXPLANATION']={'count':rr[3],'type':rr[2],'changed':1,'signature':sig([(p.hex(),v) for p,v in rr[4]]),'index_signature':sig([p.hex() for p,v in rr[4]])}
(folder/'table-reference.json').write_text(json.dumps(ref,ensure_ascii=False,indent=2),encoding='utf8')
refs=json.loads((folder/'qa-reference-sha256.json').read_text());refs['table-reference.json']=H((folder/'table-reference.json').read_bytes());refs['chart-plan.json']=H((folder/'chart-plan.json').read_bytes());(folder/'qa-reference-sha256.json').write_text(json.dumps(refs,ensure_ascii=False,indent=2),encoding='utf8')
f=folder/'Test-Yui-Yakuza3-RU.ps1';f.write_text(f.read_text(encoding='utf-8-sig').replace('Unified-R7-QA','Character-Chart-R1-QA'),encoding='utf-8-sig')
