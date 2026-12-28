#include "windows.h"
#include <string.h>
static unsigned char *base;static DWORD prot[0xd00];
LPVOID VirtualAlloc(LPVOID a,SIZE_T n,DWORD t,DWORD p){(void)a;(void)t;base=calloc(1,n);for(unsigned i=0;i<0xd00;i++)prot[i]=p;return base;}
BOOL VirtualFree(LPVOID b,SIZE_T n,DWORD t){(void)n;(void)t;free(b);return 1;}
BOOL VirtualProtect(LPVOID p,SIZE_T n,DWORD z,PDWORD old){size_t i=((unsigned char*)p-base)/4096;*old=prot[i];for(size_t j=0;j<n/4096;j++)prot[i+j]=z;return 1;}
SIZE_T VirtualQuery(LPCVOID p,MEMORY_BASIC_INFORMATION *m,SIZE_T n){(void)n;m->Protect=prot[((const unsigned char*)p-base)/4096];return sizeof *m;}
BOOL FlushInstructionCache(HANDLE h,LPCVOID p,SIZE_T n){(void)h;(void)p;(void)n;return 1;}
HANDLE GetCurrentProcess(void){return NULL;}
void TerminateProcess(HANDLE h,DWORD n){(void)h;(void)n;abort();}
