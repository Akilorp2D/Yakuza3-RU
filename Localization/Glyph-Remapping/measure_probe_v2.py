"""Measure the temporary Yakuza 3 alphabet dossier from a genuine 1920x1080 PNG.
Only stdlib, no screenshot capture, no side effects on the game.
"""
from pathlib import Path
import argparse, hashlib, json, statistics, struct, sys, zlib, zipfile

ROOT=Path(__file__).resolve().parent
W,H=1920,1080
ROI=(639,305,1655,901)
UP='АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ'
WORDS=('Мацуя','тридцать','операционном')
ALPHA=UP+UP.lower()
REF_NAME='probe_atlas_reference.json'

class Blocked(ValueError): pass
def bail(reason): raise Blocked(reason)
def paeth(a,b,c):
 p=a+b-c; pa,pb,pc=abs(p-a),abs(p-b),abs(p-c)
 return a if pa<=pb and pa<=pc else b if pb<=pc else c

def decode_png(data):
 if len(data)>16*1024*1024 or not data.startswith(b'\x89PNG\r\n\x1a\n'):bail('Нужен PNG, максимум 16 МиБ.')
 blk=[]; p=8; hdr=None; ended=False
 while p+12<=len(data):
  n=struct.unpack_from('>I',data,p)[0];t=data[p+4:p+8];e=p+8+n
  if e+4>len(data):bail('PNG обрезан.')
  x=data[p+8:e]
  if zlib.crc32(t+x)&0xffffffff!=struct.unpack_from('>I',data,e)[0]:bail('PNG CRC не совпал.')
  if t==b'IHDR':
   if p!=8 or n!=13:bail('Неверный заголовок PNG.')
   hdr=struct.unpack('>IIBBBBB',x)
   if hdr[:2]!=(W,H):bail(f'Кадр {hdr[0]}×{hdr[1]}; нужен ровно {W}×{H}.')
   if (hdr[2],hdr[3]) not in ((8,2),(8,6),(8,0)) or any(hdr[4:]):bail('PNG должен быть 8-bit RGB/RGBA/градации серого, без чересстрочности.')
  elif t==b'IDAT':blk.append(x)
  elif t==b'IEND':
   if n or e+4!=len(data):bail('Неверный конец PNG.')
   ended=True;break
  elif t==b'acTL':bail('Анимированный PNG не поддерживается.')
  p=e+4
 if not hdr or not blk or not ended:bail('PNG неполный.')
 c={2:3,6:4,0:1}[hdr[3]]; stride=W*c; expected=(stride+1)*H
 obj=zlib.decompressobj()
 try: b=obj.decompress(b''.join(blk),expected+1)
 except zlib.error as x:bail(f'Не читается поток PNG: {x}')
 if len(b)!=expected or not obj.eof or obj.unused_data or obj.unconsumed_tail:bail('Неверный размер пиксельного потока PNG.')
 rows=[]; prev=bytearray(stride);x0,y0,x1,y1=ROI
 for y in range(H):
  i=y*(stride+1); typ=b[i]; cur=bytearray(b[i+1:i+1+stride])
  if typ>4:bail('Неверный фильтр PNG.')
  if typ:
   for j in range(stride):
    a=cur[j-c] if j>=c else 0; d=prev[j]; e=prev[j-c] if j>=c else 0
    cur[j]=(cur[j]+(a if typ==1 else d if typ==2 else (a+d)//2 if typ==3 else paeth(a,d,e)))&255
  if y0<=y<y1:
   if c==1:rows.append(bytes(cur[x0:x1]))
   else:
    # Min channel rejects colourful background and arrow markup.
    rows.append(bytes(min(cur[j],cur[j+1],cur[j+2]) if c==3 or cur[j+3]==255 else 0 for j in range(x0*c,x1*c,c)))
  prev=cur
 return rows
def runs(on):
 start=None
 for i,v in enumerate(on):
  if v and start is None:start=i
  elif not v and start is not None:yield start,i;start=None
 if start is not None:yield start,len(on)

def canvas(raw,threshold):
 return [bytes(c>=threshold for c in r) for r in raw]

def bands(a):
 groups=list(runs([sum(r)>=2 for r in a]))
 joined=[]
 for y0,y1 in groups:
  if joined and y0-joined[-1][1]<=3:joined[-1][1]=y1
  else:joined.append([y0,y1])
 return [(y0,y1) for y0,y1 in joined if 8<=y1-y0<=55]

def make_strip(a,y0,y1):
 # Horizontal bounds of white ink. Small one-pixel artifacts do not count.
 r=a[y0:y1]
 xmask=[sum(c)>=2 for c in zip(*r)]
 spans=list(runs(xmask))
 return [ink(a,y0,y1,x0,x1) for x0,x1 in spans]
def ink(a,y0,y1,x0,x1):
 ys=[y for y in range(y0,y1) if any(a[y][x0:x1])]
 if not ys:return (x0,y0,x1,y0)
 return (x0,ys[0],x1,ys[-1]+1)
def wid(b):return b[2]-b[0]
def ht(b):return b[3]-b[1]
def med(xs):return float(statistics.median(xs))
def norm(x,y,n):return min(n-1,int((x+.5)*n/y))
def score(a,box,ref):
 fromw,fromh=wid(box),ht(box)
 if not fromw or not fromh:return 0
 size=24
 def mask_a(yy,xx):return a[box[1]+norm(yy,size,fromh)][box[0]+norm(xx,size,fromw)]
 def mask_b(yy,xx):return (ref['rows'][norm(yy,size,ref['h'])]>>norm(xx,size,ref['w']))&1
 joint=obs=exp=0
 for yy in range(size):
  for xx in range(size):
   aa,bb=mask_a(yy,xx),mask_b(yy,xx);joint+=aa&bb;obs+=aa;exp+=bb
 return 2*joint/max(1,obs+exp)
def runs_between(spans,left,right):return [b for b in spans if left<=b[0] and b[2]<=right]
def union(spans):
 if not spans:return None
 return min(b[0] for b in spans),min(b[1] for b in spans),max(b[2] for b in spans),max(b[3] for b in spans)
def dense_markers(a,band):
 y0,y1=band; ht0=y1-y0
 if not 19<=ht0<=55:return []
 # Whole-height bright columns identify the narrow vertical glyph independently
 # of horizontally touching letters/serifs. A typical letter is 21–29 px tall.
 threshold=ht0-2
 xs=list(runs(sum(col)>=threshold for col in zip(*a[y0:y1])))
 return [ink(a,y0,y1,x0,x1) for x0,x1 in xs if 1<=x1-x0<=7]
def match_word(a,atoms,word,ref,scale):
 # A glyph such as « or " can occupy several disjoint horizontal runs.
 current={0:(0.,[])}
 for char in word:
  nxt={}
  for start,(total,path) in current.items():
   for end in range(start+1,min(len(atoms),start+3)+1):
    b=union(atoms[start:end]);rr=ref[char];v=score(a,b,rr)
    wr=wid(b)/max(1,rr['w']*scale); hr=ht(b)/max(1,rr['h']*scale)
    goodness=v-.35*abs(1-wr)-.25*abs(1-hr)
    if .42<=wr<=1.65 and .45<=hr<=1.65 and (end not in nxt or total+goodness>nxt[end][0]):
     nxt[end]=(total+goodness,path+[(b,v)])
  current=nxt
 return current.get(len(atoms),(0.,[]))[1]
def rounded(x):return round(float(x),3)

def measure_threshold(a,ref):
 row_bands=bands(a)
 if len(row_bands)<10:bail(f'Найдено {len(row_bands)} строк вместо десяти; вероятно экран другой, обрезан или тестовая таблица не помещается.')
 # All probe lines are left aligned; find seven consecutive rows of the known structure.
 strips=[make_strip(a,*band) for band in row_bands]
 chosen=None
 for begin in range(len(strips)-9):
  ss=strips[begin:begin+10]
  samp=[dense_markers(a,bb) for bb in row_bands[begin:begin+7]]
  if any(len(mm)!=12 for mm in samp):continue
  if max(mm[0][0] for mm in samp)-min(mm[0][0] for mm in samp)>4:continue
  if samp[0][0][0]>32:continue
  chosen=ss,samp,row_bands[begin:begin+10]
  break
 if not chosen:bail('Не найдено семь полных строк с 12 вертикальными маркерами в каждой.')
 rows,marks,yy=chosen
 steps=[b[0]-a0[0] for a0,b in zip(marks[6],marks[6][1:])]
 # Control: six consecutive pipes, then six pipes each preceded by one space.
 direct,spaced=steps[:5],steps[5:]
 barstep=med(direct);spaced_step=med(spaced);space=spaced_step-barstep
 barwidth=med([wid(k) for k in marks[6]]);barheight=med([ht(k) for k in marks[6]])
 if not 3<=barstep<=40 or max(abs(x-barstep) for x in direct)>1.25:
  bail('Первые шесть маркеров контрольной строки непериодичны.')
 if max(abs(x-spaced_step) for x in spaced)>1.25 or not 1<=space<=40:
  bail('Не подтверждён шаг пробела в последних шести интервалах контрольной строки.')
 if max(abs(ht(b)-barheight) for mm in marks for b in mm)>3:bail('Высота маркеров непостоянна.')
 spacing=[b[0]-a0[0] for a0,b in zip(yy[:7],yy[1:7])]
 if max(spacing)-min(spacing)>7 or not 19<=med(spacing)<=81:bail('Строки алфавита не образуют одну таблицу.')
 advances={}; ink_widths={}; values={}; issues=[]; scale=[]; malformed=0
 for i,rs in enumerate(rows[:6]):
  for j,(left,right) in enumerate(zip(marks[i],marks[i][1:])):
   l=ALPHA[i*11+j]
   glyph_runs=make_strip([rr[left[2]:right[0]] for rr in a],*yy[i])
   # Exclude tiny detached edge slivers caused by subpixel effects from the bar.
   # Compare full and trimmed hypotheses to the actual atlas; never trim attached ink.
   candidates=[]
   for drop_l in (0,1):
    for drop_r in (0,1):
     if len(glyph_runs)<=drop_l+drop_r:continue
     if drop_l and (glyph_runs[0][0]>1 or wid(glyph_runs[0])>2):continue
     if drop_r and (right[0]-left[2]-glyph_runs[-1][2]>1 or wid(glyph_runs[-1])>2):continue
     b=union(glyph_runs[drop_l:len(glyph_runs)-drop_r])
     b=(b[0]+left[2],b[1],b[2]+left[2],b[3])
     sim=score(a,b,ref[l])
     candidates.append((sim-.09*(drop_l+drop_r),sim,b))
   if not candidates:
    malformed+=1;issues.append(f'{l}: не отделяется от маркера или отсутствует.');continue
   _,sim,box=max(candidates)
   w_ratio=wid(box)/ref[l]['w'];h_ratio=ht(box)/ref[l]['h']
   if sim<.67 or not .42<=w_ratio<=1.05 or not .42<=h_ratio<=1.05:
    malformed+=1;issues.append(f'Растр глифа {l} не совпадает с эталоном (сходство {sim:.2f}).');continue
   A=right[0]-left[0]-barstep
   if not 4<=A<=56:
    malformed+=1;issues.append(f'{l}: невозможно измерить advance.');continue
   lg=box[0]-left[2];rg=right[0]-box[2]
   advances[l]=rounded(A);ink_widths[l]=wid(box);scale.append(h_ratio)
   values[l]={'iou_like_dice':rounded(sim),'left_bar_gap_px':lg,'right_bar_gap_px':rg,'ink_width_px':wid(box),'ink_height_px':ht(box)}
   if min(lg,rg)<=1:issues.append(f'{l}: расстояние до маркера ≤1 px.')
 # Verify the explicit control rows against glyph templates to disambiguate from unrelated content.
 if malformed>3 or len(values)<63:bail(f'Не подтверждён алфавит: не совпадают {malformed} знаков.')
 pairs={};punctuation={};point=ell=None
 for idx,words in ((7,('«Поппо»','"Поппо"','«Кирю»')),(8,WORDS),(9,('0123456789','.,:;?!','…'))):
  rs=rows[idx];bars=dense_markers(a,yy[idx])
  # A genuinely matching bar needs the same height and narrowness as the calibration bars.
  bars=[b for b in bars if abs(ht(b)-barheight)<=3 and abs(wid(b)-barwidth)<=2]
  if len(bars)!=2:
   issues.append(f'Строка {idx+1}: не распознаны два разделителя.');continue
  groups=[runs_between(rs,0,bars[0][0]),runs_between(rs,bars[0][2],bars[1][0]),runs_between(rs,bars[1][2],ROI[2]-ROI[0])]
  for word,atoms in zip(words,groups,strict=True):
   if word=='…':
    if len(atoms)!=3:
     issues.append('У многоточия не распознаны три раздельные точки.');continue
    box=union(atoms); sim=score(a,box,ref[word]); ell=box
    punctuation['ellipsis']={'dice':rounded(sim),'dots':len(atoms)}
    if sim<.65:issues.append('Форма многоточия не совпадает с эталоном.')
    continue
   fitted=match_word(a,atoms,word,ref,med(scale))
   if not fitted:
    issues.append(f'В контрольном слове {word!r} обнаружены сцепленные/пропавшие/лишние знаки.');continue
   for j,(l,(b,score0)) in enumerate(zip(word,fitted,strict=True)):
    if score0<.57:issues.append(f'Строка {word!r}: знак {l!r} не сходится с эталоном.')
    if idx==7 and l in ('«','»','"'):
     punctuation[f'{word}:{j}']={'glyph':l,'dice':rounded(score0),'recognized':score0>=.57}
   atoms=[b for b,_ in fitted]
   if word=='.,:;?!':point=atoms[0]
   if idx==8:
    gaps=[v[0]-u[2] for u,v in zip(atoms,atoms[1:])]
    pairs[word]={'pairs':{word[j:j+2]:g for j,g in enumerate(gaps)},'gaps_px':gaps}
    for j,g in enumerate(gaps):
     if g<=1:issues.append(f'{word}: {word[j:j+2]} слишком тесно ({g} px).')
     if g>max(8,med(gaps)*1.75):issues.append(f'{word}: {word[j:j+2]} слишком широко ({g} px).')
 ell_delta=ell[3]-point[3] if ell and point else None
 if ell_delta is not None and abs(ell_delta)>2:issues.append(f'Низ многоточия отличается от точки на {ell_delta} px.')
 confidence=med([v['iou_like_dice'] for v in values.values()])
 if confidence<.80:bail('Совпадение формы алфавита недостаточно устойчивое.')
 advances['|']=rounded(barstep)
 advances[' ']=rounded(space)
 return {'advances':advances,'ink_widths':ink_widths,'glyphs':values,'pair_measurements':pairs,
 'vertical':{'ellipsis_minus_period_bottom_px':ell_delta},'punctuation':punctuation,'marker':{'advance_px':barstep,'spaced_advance_px':spaced_step,'space_advance_px':rounded(space),'ink_width_px':barwidth,'height_px':barheight},
 'confidence':rounded(confidence),'atlas_scale_vertical':rounded(med(scale)),'issues':issues,
 'unknown_advances':['.',',',':',';','?','!','"','«','»','…',*[str(i) for i in range(10)]],
 'contexts':{'dossier':{'validated':True,'advance_scale':1.0,'line_height':rounded(med(spacing)),
   'viewport_height':600,'wrap':'word','wrap_validated':False,'context_source':
    {'geometry':'recognized in-game dossier probe','line_height':'median detected marker row pitch',
     'viewport_height':'nominal 600-pixel dossier rectangle at 1920x1080',
     'wrap':'word wrap assumption, not validated'}}}}
def measure(data,ref=None):
 result={'source':'in-game probe','screen_width':W,'screen_height':H,'frame_sha256':hashlib.sha256(data).hexdigest(),
 'status':'BLOCKED','recognized':False,'advances':{}}
 try:
  if ref is None:ref=json.loads((ROOT/REF_NAME).read_text(encoding='utf-8'))
  raw=decode_png(data)
  ms=[];fail=[]
  for t in (156,186,210):
   try:ms.append((t,measure_threshold(canvas(raw,t),ref)))
   except Blocked as e:fail.append(f'{t}: {e}')
  if len(ms)<2:bail('Нужно два независимых порога яркости. '+ ' / '.join(fail))
  t,r=max(ms,key=lambda z:z[1]['confidence'])
  for _,q in ms:
   if any(abs(q['advances'][k]-r['advances'][k])>1.5 for k in q['advances'].keys() & r['advances'].keys()):bail('Разные пороги дают противоречивые измерения.')
  # Do not silently let the brightest threshold hide a defect detected by another
  # confirmed reading. Preserve the union and flag instability explicitly.
  combined=sorted({issue for _,q in ms for issue in q['issues']})
  if any(set(q['issues'])!=set(r['issues']) for _,q in ms):
   combined.append('Перечень визуальных аномалий зависит от порога яркости; нужен просмотр кадра.')
  r=dict(r,issues=combined)
  result.update(r)
  result['thresholds_passed']=[v for v,_ in ms]
  result['threshold_pair_gaps']={str(v):{k:q['pair_measurements'][k]['gaps_px'] for k in q['pair_measurements']} for v,q in ms}
  result['threshold_used']=t
  result['recognized']=True
  result['status']='FAIL' if r['issues'] else 'PASS'
 except (Blocked,OSError,ValueError,KeyError,struct.error) as e:
  result['reason']=str(e)
 return result

def analyze(path, reference_path=ROOT/REF_NAME):
 path=Path(path); ref=json.loads(Path(reference_path).read_text(encoding='utf-8'))
 if path.suffix.lower()=='.png':return measure(path.read_bytes(),ref)
 if path.suffix.lower()!='.zip':bail('Нужен PNG или ZIP со снимками PNG.')
 with zipfile.ZipFile(path) as z:
  entries=z.infolist()
  if len(entries)>150:bail('В ZIP больше 150 кадров.')
  candidates=[e for e in entries if e.filename.lower().endswith('.png') and not e.is_dir() and e.file_size<=16*1024*1024]
  if not candidates:bail('В ZIP нет PNG допустимого размера.')
  failures=[];good=None
  for e in candidates:
   try:r=measure(z.read(e),ref)
   except (ValueError,RuntimeError,zipfile.BadZipFile) as x:r={'status':'BLOCKED','reason':str(x)}
   r['frame']=e.filename
   if r['status']!='BLOCKED' and (not good or r['confidence']>good['confidence']):good=r
   if r['status']=='BLOCKED':failures.append((e.filename,r.get('reason')))
  if not good:return {'status':'BLOCKED','source':'in-game probe','screen_width':W,'screen_height':H,'recognized':False,'advances':{},'blocked_frames':failures}
  good['blocked_frames']=failures
  return good
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('input',type=Path);p.add_argument('--out',type=Path);a=p.parse_args()
 try:r=analyze(a.input)
 except (Blocked,OSError,zipfile.BadZipFile) as e:r={'status':'BLOCKED','reason':str(e)}
 out=json.dumps(r,ensure_ascii=False,indent=2)
 if a.out:
  try:
   with a.out.open('x',encoding='utf-8') as f:f.write(out+'\n')
  except OSError as e:print(e,file=sys.stderr);return 2
 print(out)
 return 0 if r['status']=='PASS' else 1 if r['status']=='FAIL' else 2
if __name__=='__main__':sys.exit(main())
