"""Conservative Russian rhythm rule: punctuation, never a visual line wrap alone."""
import re
TAG=re.compile(r'<[^<>\r\n]+>')
MARKS=set(',;:!?….'+'⑬—–')
CLOSE=set('»”"\'’)]}')
def anchors(text):
 """Return anchor->valid reveal positions (spaces/newlines after punctuation equivalent).
 Tags are indivisible and punctuation inside them is not sentence punctuation."""
 s=text;L=len(s);mask=[False]*(L+1)
 for m in TAG.finditer(s):
  for i in range(m.start(),m.end()):mask[i]=True
 out={}
 for i in range(1,L):
  if mask[i-1] or s[i-1] not in MARKS|CLOSE:continue
  # Only stop after whole punctuation / quotation cluster.
  if s[i] in MARKS|CLOSE:continue
  if not s[i].isspace():continue
  j=i
  while j>0 and s[j-1] in CLOSE:j-=1
  if j==0 or s[j-1] not in MARKS:continue
  # Avoid splitting initials/abbreviations and common short dotted forms.
  if s[j-1]=='.' and j>=2 and s[j-2]!='.':
   pre=s[:j]
   if re.search(r'(?:^|\s)(?:[А-Яа-яA-Za-z]|г|ул|д|стр|им|тов|т|п|др|руб|коп)\.$',pre,re.I):continue
  k=i
  while k<L and s[k].isspace():k+=1
  out[i]=[p for p in range(i,k+1) if p==L or s[p] not in MARKS|CLOSE]
 out[L]=[L]
 return out
def valid_phrase_wait(s,p):
 return any(p in v for v in anchors(s).values())
