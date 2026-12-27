#ifndef YUI_FAKE_WINDOWS_H
#define YUI_FAKE_WINDOWS_H
#include <stdint.h>
typedef void *PVOID;
typedef void *HWND;
typedef uint32_t UINT;
typedef uintptr_t WPARAM;
typedef intptr_t LPARAM;
typedef intptr_t LRESULT;
typedef int BOOL;
typedef struct { HWND hwnd; UINT message; WPARAM wParam; LPARAM lParam; unsigned long time; } MSG;
#define WINAPI
#define WM_CHAR 0x102
#define WM_KEYDOWN 0x100
static inline PVOID InterlockedCompareExchangePointer(PVOID volatile *p,PVOID x,PVOID c){__atomic_compare_exchange_n(p,&c,x,0,__ATOMIC_SEQ_CST,__ATOMIC_SEQ_CST);return c;}
static inline PVOID InterlockedExchangePointer(PVOID volatile *p,PVOID x){return __atomic_exchange_n(p,x,__ATOMIC_SEQ_CST);}
BOOL PeekMessageW(MSG*,HWND,UINT,UINT,UINT);
LRESULT DispatchMessageW(const MSG*);
#endif
