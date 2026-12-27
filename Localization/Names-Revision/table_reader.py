import struct
def fields(d):
 n=struct.unpack_from('>I',d,4)[0];assert 0<n<100 and 16+64*n<=len(d)
 p=16+64*n
 for i in range(n):
  at=16+64*i;c=d[at:at+48].split(b'\0')[0].decode('ascii');t,count,size,_=struct.unpack_from('>4I',d,at+48);s=d[p:p+size];p+=size
  vals=[]
  if t in (0,2):
   off=0
   for j in range(count):
    prefix=s[off:off+2] if t==2 else b''
    off+=len(prefix);end=s.index(0,off);vals.append((prefix,s[off:end].decode('utf8')));off=end+1
   tail=s[off:]
  else:tail=s
  yield at,c,t,count,vals,tail
 assert p==len(d)
