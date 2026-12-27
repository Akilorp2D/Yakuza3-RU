#ifndef YUI_COMMON_H
#define YUI_COMMON_H
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stddef.h>
extern BOOL (WINAPI *yui_VirtualProtect)(LPVOID,SIZE_T,DWORD,PDWORD);
extern BOOL (WINAPI *yui_FlushInstructionCache)(HANDLE,LPCVOID,SIZE_T);
extern HANDLE (WINAPI *yui_GetCurrentProcess)(void);
extern HMODULE (WINAPI *yui_GetModuleHandleW)(LPCWSTR);
extern LPVOID (WINAPI *yui_VirtualAlloc)(LPVOID,SIZE_T,DWORD,DWORD);
extern BOOL (WINAPI *yui_PeekMessageW)(LPMSG,HWND,UINT,UINT,UINT);
extern LRESULT (WINAPI *yui_DispatchMessageW)(const MSG *);
int yui_hook_branch(unsigned char *site,const unsigned char *expected,unsigned len,int is_jump,const unsigned char *prefix,unsigned prefix_len,void *target);
int yui_hook_call(unsigned char *site,const unsigned char expected[5],const unsigned char *prefix,unsigned prefix_len,void *target);
int yui_unhook_call(unsigned char *site);
void yui_log(const char *line);
int yui_hud_init(unsigned char *base);
int yui_name_init(unsigned char *base);
int yui_buttons_init(unsigned char *base);
#endif
