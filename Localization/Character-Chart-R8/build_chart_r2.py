from pathlib import Path
from par_reader import paris
from table_reader import fields
import struct,json,hashlib,zipfile,shutil,re,math
P=Path(__file__).parent
H=lambda b:hashlib.sha256(b).hexdigest()
raw=(P/'pause-r7.par').read_bytes();r1=(P/'pause-chart-r1.par').read_bytes()
assert H(raw)=='9600af6d4f8ad2cfb68b777e3c771ae824e64fb41a7a1bb730acc109df916e77'
assert H(r1)=='ff4e451a517a256f02427095d3c23388b40688a9b176a7dc259962700e33e7f8'
g=json.loads((P/'glyphmap.json').read_text());enc=str.maketrans(g);dec=str.maketrans({v:k for k,v in g.items()})
es=paris(raw);emap={e.name:e for e in es};r1map={e.name:e for e in paris(r1)}
mapping={
 'correlation_diagram.bin':{
  0x29:'Понимание',0x2b:'Выселение',0x2c:'Побратимы',0x2d:'Помогает\nТодзё',0x2e:'Ищет\nразвязки',
  0x30:'Живут\nвместе',0x31:'Живут\nвместе',0x32:'Владеет\nземлёй',0x33:'Владел\nземлёй',
  0x3c:'Нанимает',0x40:'Командует',0x45:'Построил\nбудку',0x48:'Работают\nвместе',0x49:'Разжигает\nвойну',
  0x4a:'Метит\nв главы',0x4b:'Спонсирует',0x4c:'Сыт по\nгорло',0x4d:'Нанимает',0x50:'Метит\nв главы',
  0x51:'Взять\nземлю!',0x52:'Выкуп\nземли',0x53:'Метит\nв главы',0x54:'Предложил\nкурорт',
  0x55:'Союзники',0x56:'Мстит за\nгибель Лау',0x57:'Выкуп\nземли',0x59:'Нанимает',0x5a:'Тревожится',
  0x5c:'Пост\nпремьера',0x5d:'Лучшие\nдрузья',0x5e:'Продаёт\nсведения',0x61:'Заставил\nзамолчать'
 },
 'correlation_mm_diagram.bin':{0x0b:'Видел на\nместе',0x0d:'Брат и\nсестра'}
}
# Source-derived and screenshot-calibrated budget. All other label positions are not runtime verified.
folder=P/'hotfix-r2';shutil.copytree(P/'hotfix',folder,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
def load(n):return json.loads((folder/n).read_text(encoding='utf8'))
def save(n,x):(folder/n).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf8')
sig=lambda x:H(json.dumps(x,ensure_ascii=True,separators=(',',':')).encode())
ref=load('table-reference.json');reports=[];members=[];out=bytearray(raw)
for leaf,ed in mapping.items():
 e=emap['pause_en/'+leaf];d=e.decoded(raw);ss=list(fields(d));src={a:dict(v) for _,a,_,_,v,_ in fields((P/(leaf+'.src')).read_bytes())}
 a,n,t,c,v,tail=next(x for x in ss if x[1]=='EXPLANATION');assert t==2
 oldpayload=b''.join(p+s.encode()+b'\0' for p,s in v)+tail
 newrows=[]
 for pr,t0 in v:
  i=int.from_bytes(pr,'big');t=t0.translate(dec);nt=ed.get(i,t)
  mx=max(map(len,nt.splitlines()))
  available=448 if leaf=='correlation_diagram.bin' and i==0x39 else 199
  width=math.ceil(18.2*mx)
  assert len(nt.splitlines())<=2 and width<=available-10,(leaf,i,nt,width)
  if i in ed:assert nt!=t
  reports.append({'bank':leaf,'id':pr.hex(),'source':src[n][pr],'old':t,'new':nt,'changed':i in ed,'estimated_width_px':width,'comparison_width_px':available,'estimated_margin_px':available-width,'runtime':'MEASURED_ON_SCREEN' if i==0x39 and leaf=='correlation_diagram.bin' else 'NOT TESTED'})
  newrows.append((pr,nt.translate(enc)))
 assert set(ed)<={int.from_bytes(p,'big') for p,s in v}
 newpayload=b''.join(p+s.encode()+b'\0' for p,s in newrows)+tail
 start=16+64*len(ss)+sum(struct.unpack_from('>I',d,x[0]+56)[0] for x in ss if x[0]<a)
 assert d[start:start+len(oldpayload)]==oldpayload and len(newpayload)<=len(oldpayload)
 q=bytearray(d[:start]+newpayload+d[start+len(oldpayload):]);struct.pack_into('>I',q,a+56,len(newpayload));q=bytes(q)
 rs=list(fields(q));assert len(ss)==len(rs)
 for of,nf in zip(ss,rs):
  assert of[:4]==nf[:4] and of[5]==nf[5]
  if of[1]!='EXPLANATION':assert of==nf
  else:assert nf[4]==newrows
 # Preserve all old bytes outside the target member and exact metadata length fields.
 out[e.offset:e.offset+len(d)]=q+bytes(len(d)-len(q));struct.pack_into('>II',out,e.record+4,len(q),len(q))
 f=folder/(leaf+'.payload');f.write_bytes(q)
 er1=r1map[e.name];d1=er1.decoded(r1)
 members.append({'name':e.name,'payload':f.name,'offset':e.offset,'record':e.record,'old_sizes':{H(raw):len(d),H(r1):len(d1)},'old_hashes':{H(raw):H(d),H(r1):H(d1)},'after_size':len(q),'after_sha':H(q),'capacity':len(d)})
 rr=next(x for x in rs if x[1]=='EXPLANATION')
 ref[e.name+'::EXPLANATION']={'count':rr[3],'type':rr[2],'changed':len(ed),'signature':sig([(p.hex(),v) for p,v in rr[4]]),'index_signature':sig([p.hex() for p,v in rr[4]])}
out=bytes(out)
assert len(out)==len(raw)==len(r1)
for a,b in zip(es,paris(out)):
 assert a.name==b.name
 if a.name in {m['name'] for m in members}:
  q=(folder/next(m['payload'] for m in members if m['name']==a.name)).read_bytes();assert b.decoded(out)==q
 else:assert a==b and a.raw(raw)==b.raw(out)
(P/'pause-chart-r2.par').write_bytes(out)
# Inspect all proper short names without modifying identifier-like fields.
name_reports=[];group_reports=[]
for leaf in ['correlation_person.bin','correlation_mm_person.bin']:
 e=emap['pause_en/'+leaf];d=e.decoded(raw);f={n:vals for _,n,_,_,vals,_ in fields(d)}
 for p,v in f['NAME_SHORT']:
  t=v.translate(dec);full=dict(f['NAME']).get(p,'').translate(dec)
  if t=='dummy_DLP':continue
  # The observed nameplate is 171 px, with advance ~20.8 px and last glyph ~14 px.
  width=math.ceil(20.8*len(t)-6)
  status='MEASURED_SAFE' if t in ('Судо','Саяма') else 'ESTIMATED_FIT' if width<=161 else 'RUNTIME_CHECK_REQUIRED'
  name_reports.append({'bank':leaf,'id':p.hex(),'short':t,'full':full,'width_est_px':width,'portrait_width_px':171,'status':status})
for leaf in ['correlation_group.bin','correlation_mm_group.bin']:
 e=emap['pause_en/'+leaf];f={n:vals for _,n,_,_,vals,_ in fields(e.decoded(raw))}
 for p,v in f['DIAGRAM_GROUP']:
  t=v.translate(dec);layout=dict(f['LAYOUT']).get(p,'')
  # The only directly measured group is the police container with two portraits.
  width=math.ceil(20.8*(len(t)+2))
  status='MEASURED_SAFE' if t=='Полиция Токио' else 'ESTIMATE_ONLY'
  group_reports.append({'bank':leaf,'id':p.hex(),'label':t,'layout':layout,'width_est_px':width,'status':status})
audit={'relations':reports,'nameplates':name_reports,'groups':group_reports,'source_screenshot':{'relationship_letter_advance_px':18.2,'name_letter_advance_px':20.8,'narrow_measured_span_px':199,'portrait_width_px':171},'limitations':'Relation labels use conservative horizontal estimate; actual chart node positions, vertical spacing and name autosizing depend on engine. Other than measured screenshot entries, runtime NOT TESTED. Technical identifiers and graph topology unchanged.'}
save('chart-layout-audit.json',audit)
plan={'file':'data/pausepar/pause_en.par','accepted':[H(raw),H(r1)],'after':H(out),'members':members,'same_size':len(out),'other_members_unchanged':len(es)-len(members),'relations_total':len(reports),'corrected':sum(r['changed'] for r in reports),'font_change':False,'runtime':'NOT TESTED'}
save('chart-plan.json',plan)
p=load('verification-plan.json');p['version']='Yui-RU-Unified-R7+Chart-R2';p['exact'][plan['file']]={'package':'Character-Chart-R2','expected':[plan['after']]};save('verification-plan.json',p);save('table-reference.json',ref)
f=folder/'verify_final.py';f.write_text(re.sub("PLAN_SHA='[a-f0-9]+'","PLAN_SHA='"+H((folder/'verification-plan.json').read_bytes())+"'",f.read_text()),encoding='utf8')
refs=load('qa-reference-sha256.json')
for n in ['table-reference.json','chart-plan.json','chart-layout-audit.json']:refs[n]=H((folder/n).read_bytes())
save('qa-reference-sha256.json',refs)
for n in ['chart-member.bin']:
 (folder/n).unlink(missing_ok=True)
print('Relations',len(reports),'changed',plan['corrected'],'max normal width',max(r['estimated_width_px'] for r in reports if r['comparison_width_px']==199))
print('Names',len(name_reports),'risks',[(r['short'],r['width_est_px']) for r in name_reports if r['status']=='RUNTIME_CHECK_REQUIRED'])
print('Groups',len(group_reports),'hash',H(out))
