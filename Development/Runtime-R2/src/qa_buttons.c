#include "yui_common.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
int yui_buttons_guard(const unsigned char *);
static unsigned failures,checks,calls,fail_at;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line %u: %s\n",(unsigned)__LINE__,#x);}}while(0)
static const unsigned offsets[]={0xc4dcc8,0xc4dec0,0xc4ded8,0xc4df68,0xc4e1f0};
static const uint32_t orig[][6]={{52,52,52,62,128,25680},{48,48,48,50,128,23632},{72,72,72,93,128,23120},{72,72,72,115,128,26192},{58,58,58,53,128,30288}};
static const uint32_t widths[]={56,114,94,82,77};
static const unsigned char gap[]={0xc5,0xea,0x5c,0x35,0x9e,0x03,0xa5,0x00},newgap[]={0xc5,0xea,0x5c,0x35,0x2e,0x2d,0xa4,0x00};
static const unsigned char code[]={0x40,0x53,0x48,0x83,0xec,0x20,0x0f,0xb6,0xda},lang[]={0x8b,0x05,0x8a,0xb2,0x80,0,0xc3},f10[]={0,0,0x20,0x41},f4[]={0,0,0x80,0x40};
BOOL (WINAPI *yui_VirtualProtect)(LPVOID,SIZE_T,DWORD,PDWORD)=VirtualProtect;
BOOL (WINAPI *yui_FlushInstructionCache)(HANDLE,LPCVOID,SIZE_T)=FlushInstructionCache;
HANDLE (WINAPI *yui_GetCurrentProcess)(void)=GetCurrentProcess;
void yui_log(const char *s){puts(s);}
static BOOL WINAPI fault(LPVOID p,SIZE_T n,DWORD protection,PDWORD old){if(++calls==fail_at)return FALSE;return VirtualProtect(p,n,protection,old);}
static unsigned char *make(void){
 unsigned char *b=VirtualAlloc(NULL,0xd00000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);if(!b)exit(2);
 for(unsigned i=0;i<5;i++){memcpy(b+offsets[i],orig[i],24);}
 memcpy(b+0x1fcad2,gap,8);memcpy(b+0x1fcf50,code,sizeof code);memcpy(b+0x7b4560,lang,sizeof lang);memcpy(b+0xc4ce78,f10,4);memcpy(b+0xc3f808,f4,4);
 DWORD old;CHECK(VirtualProtect(b+0xc4d000,0x2000,PAGE_READONLY,&old));CHECK(VirtualProtect(b+0x1fc000,0x1000,PAGE_EXECUTE_READ,&old));
 return b;
}
static void protections(unsigned char *b){MEMORY_BASIC_INFORMATION m;CHECK(VirtualQuery(b+0xc4d000,&m,sizeof m)&&m.Protect==PAGE_READONLY);CHECK(VirtualQuery(b+0xc4e000,&m,sizeof m)&&m.Protect==PAGE_READONLY);CHECK(VirtualQuery(b+0x1fc000,&m,sizeof m)&&m.Protect==PAGE_EXECUTE_READ);}
int main(void){
 unsigned char *b=make();CHECK(yui_buttons_guard(b));CHECK(yui_buttons_init(b));CHECK(!yui_buttons_guard(b));CHECK(memcmp(b+0x1fcad2,newgap,8)==0);
 for(unsigned i=0;i<5;i++){uint32_t expected[6];memcpy(expected,orig[i],24);expected[3]=widths[i];CHECK(memcmp(b+offsets[i],expected,24)==0);}
 protections(b);CHECK(!yui_buttons_init(b));VirtualFree(b,0,MEM_RELEASE);
 // Fail before writes (all three stages) and fail on original protection restoration (rollback).
 for(fail_at=1;fail_at<=6;fail_at++){
  b=make();calls=0;yui_VirtualProtect=fault;CHECK(!yui_buttons_init(b));yui_VirtualProtect=VirtualProtect;
  CHECK(yui_buttons_guard(b));protections(b);VirtualFree(b,0,MEM_RELEASE);
 }
 b=make();b[0x7b4560]^=1;CHECK(!yui_buttons_guard(b));CHECK(!yui_buttons_init(b));protections(b);VirtualFree(b,0,MEM_RELEASE);
 printf("Buttons QA: %u checks, %u failures\n",checks,failures);return failures?1:0;
}
