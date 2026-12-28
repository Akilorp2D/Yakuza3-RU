import os,ctypes
from ctypes import wintypes as w
def run():
 if os.name!='nt':return 'SKIP (Windows API unavailable)'
 u=ctypes.WinDLL('user32',use_last_error=True)
 u.GetKeyboardLayoutList.argtypes=[ctypes.c_int,ctypes.POINTER(ctypes.c_void_p)]
 u.GetKeyboardLayoutList.restype=ctypes.c_int
 u.MapVirtualKeyExW.argtypes=[w.UINT,w.UINT,ctypes.c_void_p]
 u.MapVirtualKeyExW.restype=w.UINT
 u.ToUnicodeEx.argtypes=[w.UINT,w.UINT,ctypes.POINTER(ctypes.c_ubyte),w.LPWSTR,ctypes.c_int,w.UINT,ctypes.c_void_p]
 u.ToUnicodeEx.restype=ctypes.c_int
 n=u.GetKeyboardLayoutList(0,None)
 if n<=0:return 'BLOCKED: список раскладок недоступен'
 a=(ctypes.c_void_p*n)();n=u.GetKeyboardLayoutList(n,a)
 h=next((x for x in a[:n] if x is not None and x&0xffff==0x419),None)
 if not h:return 'BLOCKED: русская раскладка не найдена'
 vks=list(map(ord,'QWERTYUIOP'))+[0xdb,0xdd]+list(map(ord,'ASDFGHJKL'))+[0xba,0xde]+list(map(ord,'ZXCVBNM'))+[0xbc,0xbe,0xc0]
 want='йцукенгшщзхъфывапролджэячсмитьбюё'
 assert len(vks)==len(want)==33
 seen=[]
 for shift in (0,1):
  for vk,c in zip(vks,want):
   state=(ctypes.c_ubyte*256)()
   state[0x10]=0x80 if shift else 0
   state[vk]=0x80
   buf=ctypes.create_unicode_buffer(4)
   scan=u.MapVirtualKeyExW(vk,0,h)
   count=u.ToUnicodeEx(vk,scan,state,buf,4,4,h)
   if count!=1 or buf.value!=(c.upper() if shift else c):
    return 'BLOCKED: русская раскладка отличается от стандартной ЙЦУКЕН'
   seen.append(buf.value)
 return 'PASS: Windows ToUnicodeEx — 66/66, без переключения раскладки'
if __name__=='__main__':print(run())
