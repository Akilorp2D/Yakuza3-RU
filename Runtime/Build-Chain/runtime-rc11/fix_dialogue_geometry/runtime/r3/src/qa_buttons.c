#include "yui_common.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
int yui_buttons_guard(const unsigned char *);
static unsigned failures,checks,calls,fail_at;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line %u: %s\n",(unsigned)__LINE__,#x);}}while(0)
static const uint32_t full_table[76][6]={
 {0,0,0,0,128,0},
 {0,0,0,0,128,17468},
 {0,0,0,0,128,17212},
 {52,52,52,62,128,25680},
 {0,0,0,0,128,18492},
 {0,0,0,0,128,16956},
 {0,0,0,0,128,21258},
 {2,2,2,0,128,19210},
 {48,48,48,45,128,23888},
 {0,0,0,0,128,21780},
 {0,0,0,0,128,17930},
 {0,0,0,0,128,17674},
 {0,0,0,0,128,10},
 {0,0,0,0,128,19722},
 {0,0,0,0,128,22026},
 {0,0,0,0,128,19978},
 {0,0,0,0,128,20234},
 {0,0,0,0,128,18708},
 {72,72,72,43,128,23376},
 {0,0,0,0,128,80},
 {58,58,58,39,128,25424},
 {72,72,72,71,128,24400},
 {58,58,58,100,128,24656},
 {54,54,54,122,128,22864},
 {48,48,48,50,128,23632},
 {72,72,72,93,128,23120},
 {72,72,72,0,128,18954},
 {72,72,72,0,128,18954},
 {60,60,60,94,128,24912},
 {0,0,0,0,128,19466},
 {52,52,52,62,128,25936},
 {72,72,72,115,128,26192},
 {72,72,72,0,128,26448},
 {0,0,0,0,128,20},
 {0,0,0,0,128,20},
 {54,54,54,47,128,26900},
 {54,54,54,98,128,27156},
 {0,0,0,0,128,20500},
 {0,0,0,0,128,20756},
 {0,0,0,0,128,21012},
 {48,48,48,49,128,25168},
 {58,58,58,77,128,27728},
 {0,0,0,0,128,20},
 {72,72,72,62,128,22608},
 {54,54,54,68,128,24144},
 {72,72,72,0,128,27472},
 {0,0,0,0,128,18256},
 {96,96,96,0,128,27984},
 {96,96,96,82,128,28496},
 {96,96,96,53,128,28752},
 {96,96,96,0,128,29008},
 {96,96,96,0,128,29520},
 {96,96,96,0,128,29264},
 {72,72,72,0,128,28240},
 {0,0,0,0,128,80},
 {72,72,72,84,128,26704},
 {96,96,96,0,128,29776},
 {58,58,58,70,128,30032},
 {58,58,58,53,128,30288},
 {58,58,58,77,128,30544},
 {0,0,0,0,128,21524},
 {54,54,54,84,128,30800},
 {96,96,96,95,128,31056},
 {96,96,96,103,128,31312},
 {96,96,96,67,128,31568},
 {120,120,120,58,128,31824},
 {96,96,96,110,128,32080},
 {0,0,0,0,128,22292},
 {72,72,72,90,128,32336},
 {54,54,54,82,128,32592},
 {84,67,51,88,128,32848},
 {248,214,195,316,512,33104},
 {259,214,195,270,512,33360},
 {48,45,49,69,128,33616},
 {120,165,123,196,256,33872},
 {50,44,51,79,128,34128},
};
static const uint32_t expected_table[76][6]={
 {0,0,0,0,128,0},
 {0,0,0,0,128,17468},
 {0,0,0,0,128,17212},
 {52,52,52,56,128,25680},
 {0,0,0,0,128,18492},
 {0,0,0,0,128,16956},
 {0,0,0,0,128,21258},
 {2,2,2,0,128,19210},
 {48,48,48,73,128,23888},
 {0,0,0,0,128,21780},
 {0,0,0,0,128,17930},
 {0,0,0,0,128,17674},
 {0,0,0,0,128,10},
 {0,0,0,0,128,19722},
 {0,0,0,0,128,22026},
 {0,0,0,0,128,19978},
 {0,0,0,0,128,20234},
 {0,0,0,0,128,18708},
 {72,72,72,58,128,23376},
 {0,0,0,0,128,80},
 {58,58,58,30,128,25424},
 {72,72,72,61,128,24400},
 {58,58,58,102,128,24656},
 {54,54,54,78,128,22864},
 {48,48,48,114,128,23632},
 {72,72,72,94,128,23120},
 {72,72,72,0,128,18954},
 {72,72,72,0,128,18954},
 {60,60,60,74,128,24912},
 {0,0,0,0,128,19466},
 {52,52,52,78,128,25936},
 {72,72,72,82,128,26192},
 {72,72,72,0,128,26448},
 {0,0,0,0,128,20},
 {0,0,0,0,128,20},
 {54,54,54,62,128,26900},
 {54,54,54,52,128,27156},
 {0,0,0,0,128,20500},
 {0,0,0,0,128,20756},
 {0,0,0,0,128,21012},
 {48,48,48,60,128,25168},
 {58,58,58,94,128,27728},
 {0,0,0,0,128,20},
 {72,72,72,89,128,22608},
 {54,54,54,77,128,24144},
 {72,72,72,0,128,27472},
 {0,0,0,0,128,18256},
 {96,96,96,0,128,27984},
 {96,96,96,74,128,28496},
 {96,96,96,105,128,28752},
 {96,96,96,0,128,29008},
 {96,96,96,0,128,29520},
 {96,96,96,0,128,29264},
 {72,72,72,0,128,28240},
 {0,0,0,0,128,80},
 {72,72,72,82,128,26704},
 {96,96,96,0,128,29776},
 {58,58,58,62,128,30032},
 {58,58,58,77,128,30288},
 {58,58,58,74,128,30544},
 {0,0,0,0,128,21524},
 {54,54,54,97,128,30800},
 {96,96,96,66,128,31056},
 {96,96,96,78,128,31312},
 {96,96,96,86,128,31568},
 {120,120,120,49,128,31824},
 {96,96,96,97,128,32080},
 {0,0,0,0,128,22292},
 {72,72,72,89,128,32336},
 {54,54,54,89,128,32592},
 {84,67,51,54,128,32848},
 {248,214,195,170,512,33104},
 {259,214,195,178,512,33360},
 {48,45,49,97,128,33616},
 {120,165,123,150,256,33872},
 {50,44,51,65,128,34128},
};
static const unsigned char gap[]={0xc5,0xea,0x5c,0x35,0x9e,0x03,0xa5,0x00},newgap[]={0xc5,0xea,0x5c,0x35,0x2e,0x2d,0xa4,0x00};
static const unsigned char code[]={0x40,0x53,0x48,0x83,0xec,0x20,0x0f,0xb6,0xda},lang[]={0x8b,0x05,0x8a,0xb2,0x80,0,0xc3},f10[]={0,0,0x20,0x41},f4[]={0,0,0x80,0x40};
BOOL (WINAPI *yui_VirtualProtect)(LPVOID,SIZE_T,DWORD,PDWORD)=VirtualProtect;
BOOL (WINAPI *yui_FlushInstructionCache)(HANDLE,LPCVOID,SIZE_T)=FlushInstructionCache;
HANDLE (WINAPI *yui_GetCurrentProcess)(void)=GetCurrentProcess;
void yui_log(const char *s){puts(s);}
static BOOL WINAPI fault(LPVOID p,SIZE_T n,DWORD protection,PDWORD old){if(++calls==fail_at)return FALSE;return VirtualProtect(p,n,protection,old);}
static unsigned char *make(void){
 unsigned char *b=VirtualAlloc(NULL,0xd00000,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);if(!b)exit(2);
 memcpy(b+0xc4dc80,full_table,sizeof full_table);
 memcpy(b+0x1fcad2,gap,8);memcpy(b+0x1fcf50,code,sizeof code);memcpy(b+0x7b4560,lang,sizeof lang);memcpy(b+0xc4ce78,f10,4);memcpy(b+0xc3f808,f4,4);
 DWORD old;CHECK(VirtualProtect(b+0xc4d000,0x2000,PAGE_READONLY,&old));CHECK(VirtualProtect(b+0x1fc000,0x1000,PAGE_EXECUTE_READ,&old));
 return b;
}
static void protections(unsigned char *b){MEMORY_BASIC_INFORMATION m;CHECK(VirtualQuery(b+0xc4d000,&m,sizeof m)&&m.Protect==PAGE_READONLY);CHECK(VirtualQuery(b+0xc4e000,&m,sizeof m)&&m.Protect==PAGE_READONLY);CHECK(VirtualQuery(b+0x1fc000,&m,sizeof m)&&m.Protect==PAGE_EXECUTE_READ);}
int main(void){
 unsigned char *b=make();CHECK(yui_buttons_guard(b));CHECK(yui_buttons_init(b));CHECK(!yui_buttons_guard(b));CHECK(memcmp(b+0x1fcad2,newgap,8)==0);
 for(unsigned i=0;i<76;i++){CHECK(memcmp(b+0xc4dc80+i*24,expected_table[i],24)==0);}
 protections(b);CHECK(!yui_buttons_init(b));VirtualFree(b,0,MEM_RELEASE);
 // Fail before writes (all three stages) and fail on original protection restoration (rollback).
 for(fail_at=1;fail_at<=6;fail_at++){
  b=make();calls=0;yui_VirtualProtect=fault;CHECK(!yui_buttons_init(b));yui_VirtualProtect=VirtualProtect;
  CHECK(yui_buttons_guard(b));protections(b);VirtualFree(b,0,MEM_RELEASE);
 }
 b=make();b[0x7b4560]^=1;CHECK(!yui_buttons_guard(b));CHECK(!yui_buttons_init(b));protections(b);VirtualFree(b,0,MEM_RELEASE);
 printf("Buttons QA: %u checks, %u failures\n",checks,failures);return failures?1:0;
}
