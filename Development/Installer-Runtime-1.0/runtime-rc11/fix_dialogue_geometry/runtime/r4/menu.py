import struct
def u(b,o):return struct.unpack_from('<I',b,o)[0]
def raw(b,p):
 assert 0<=p<len(b)
 return b[p:b.index(b'\0',p)]
def parse_menu(b):
 assert b.startswith(b'armp')
 r=u(b,16);n=u(b,r);arr=u(b,r+28)
 return {raw(b,u(b,u(b,r+16)+4*i)).decode('utf8'):u(b,u(b,arr+i*4)) for i in range(1,n)}
def rows(b):
 for nm,tab in parse_menu(b).items():
  for i in range(u(b,tab)):
   p=u(b,tab+36)+4*u(b,u(b,u(b,tab+28)+4*i));ptr=u(b,p);yield nm,i,p,ptr,raw(b,ptr)
