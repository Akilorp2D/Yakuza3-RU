#include <windows.h>
#include <stdio.h>
static UINT seen;
static LRESULT CALLBACK wndproc(HWND h,UINT m,WPARAM w,LPARAM l){
 if(m==WM_CHAR)seen=(UINT)w;
 return DefWindowProcA(h,m,w,l);
}
int main(void){
 WNDCLASSA wc={0}; wc.lpfnWndProc=wndproc;wc.hInstance=GetModuleHandleA(NULL);wc.lpszClassName="YuiQAANSI";
 if(!RegisterClassA(&wc)){printf("FAIL register %lu\n", GetLastError());return 2;}
 HWND hwnd=CreateWindowExA(0,wc.lpszClassName,"",0,0,0,0,0,HWND_MESSAGE,0,wc.hInstance,0);
 if(!hwnd){printf("FAIL create %lu\n",GetLastError());return 3;}
 if(IsWindowUnicode(hwnd)){puts("FAIL wrong window class");return 4;}
 MSG msg;
 if(!PostMessageW(hwnd,WM_CHAR,0x042F,0)||!PeekMessageW(&msg,hwnd,WM_CHAR,WM_CHAR,PM_REMOVE)){puts("FAIL post/peek");return 5;}
 printf("ANSI HWND: Unicode WM_CHAR via PeekMessageW=%04lx\n", (unsigned long)msg.wParam);
 if(msg.wParam!=0x042f)return 6;
 DispatchMessageW(&msg); printf("ANSI dispatch converted WM_CHAR=%04x\n",seen);
 if(!PostMessageW(hwnd,WM_CHAR,'A',0)||!PeekMessageW(&msg,hwnd,WM_CHAR,WM_CHAR,PM_REMOVE)){puts("FAIL Latin post");return 7;}
 DispatchMessageW(&msg);printf("Latin dispatch=%04x\n",seen);
 if(seen!='A')return 8;
 DestroyWindow(hwnd); puts("PASS");return 0;
}
