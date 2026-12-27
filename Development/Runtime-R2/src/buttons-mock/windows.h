#ifndef YUI_FAKE_WINDOWS_H
#define YUI_FAKE_WINDOWS_H
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
typedef void *LPVOID,*HANDLE,*HMODULE,*LPMSG,*HWND;
typedef const void *LPCVOID;
typedef const wchar_t *LPCWSTR;
typedef unsigned int UINT;
typedef uintptr_t SIZE_T;
typedef intptr_t LRESULT;
typedef unsigned long DWORD;
typedef DWORD *PDWORD;
typedef int BOOL;
typedef struct {int x;} MSG;
#define WINAPI
#define PAGE_READWRITE 4
#define PAGE_EXECUTE_READWRITE 0x40
#define PAGE_EXECUTE_READ 0x20
#define PAGE_READONLY 2
#define MEM_RESERVE 0x2000
#define MEM_COMMIT 0x1000
#define MEM_RELEASE 0x8000
#define FALSE 0
#define TRUE 1
typedef struct {DWORD Protect;} MEMORY_BASIC_INFORMATION;
BOOL VirtualProtect(LPVOID,SIZE_T,DWORD,PDWORD);
BOOL FlushInstructionCache(HANDLE,LPCVOID,SIZE_T);
HANDLE GetCurrentProcess(void);
LPVOID VirtualAlloc(LPVOID,SIZE_T,DWORD,DWORD);
BOOL VirtualFree(LPVOID,SIZE_T,DWORD);
SIZE_T VirtualQuery(LPCVOID,MEMORY_BASIC_INFORMATION*,SIZE_T);
void TerminateProcess(HANDLE,DWORD);
#endif
