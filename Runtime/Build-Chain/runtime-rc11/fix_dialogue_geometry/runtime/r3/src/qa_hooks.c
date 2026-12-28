#include "yui_common.h"
#include <stdio.h>
#include <string.h>
static unsigned failures, checks;
#define CHECK(x) do{++checks;if(!(x)){++failures;printf("FAIL line %u: %s\n",(unsigned)__LINE__,#x);}}while(0)
static int hooked(int x,int y){return x+y;}
static int one(int x){return x+100;}
static void pack32(unsigned char *p,int32_t n){memcpy(p,&n,4);}
static void pack64(unsigned char *p,void *v){memcpy(p,&v,8);}
static void noops(void){(void)0;}
int main(void){
  unsigned char *mem=VirtualAlloc(NULL,4096,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);if(!mem){puts("FAIL alloc");return 2;}memset(mem,0xcc,4096);
  unsigned char body[]={0x48,0x83,0xec,0x28,0xb9,7,0,0,0,0xe8,0,0,0,0,0x48,0x83,0xc4,0x28,0xc3};
  unsigned char fn[]={0x8d,0x41,0x01,0xc3};memcpy(mem,body,sizeof(body));memcpy(mem+128,fn,sizeof(fn));pack32(mem+10,128-14);
  unsigned char indirect[]={0x48,0x83,0xec,0x28,0xb9,7,0,0,0,0xff,0x15,0,0,0,0,0x48,0x83,0xc4,0x28,0xc3};memcpy(mem+256,indirect,sizeof(indirect));pack32(mem+267,512-(256+15));pack64(mem+512,mem+128);
  unsigned char tail[]={0xb9,7,0,0,0,0xe9,0,0,0,0};memcpy(mem+768,tail,sizeof tail);pack32(mem+774,128-(768+10));
  unsigned char before[4096];memcpy(before,mem,4096);DWORD old;CHECK(VirtualProtect(mem,4096,PAGE_EXECUTE_READ,&old));FlushInstructionCache(GetCurrentProcess(),mem,4096);
  int(*f)(void)=(void*)mem;int(*fi)(void)=(void*)(mem+256);int(*ft)(void)=(void*)(mem+768);
  CHECK(f()==8);CHECK(fi()==8);CHECK(ft()==8);
  unsigned char incorrect[5]={0}, prefix[]={0xba,42,0,0,0};CHECK(!yui_hook_call(mem+9,incorrect,NULL,0,(void*)one));CHECK(f()==8);
  CHECK(yui_hook_call(mem+9,before+9,prefix,sizeof prefix,(void*)hooked));CHECK(f()==49);CHECK(!yui_hook_call(mem+9,before+9,NULL,0,(void*)one));CHECK(yui_unhook_call(mem+9));CHECK(f()==8);CHECK(!yui_unhook_call(mem+9));
  CHECK(yui_hook_branch(mem+265,before+265,6,0,NULL,0,(void*)one));CHECK(fi()==107);CHECK(yui_unhook_call(mem+265));CHECK(fi()==8);
  CHECK(yui_hook_branch(mem+773,before+773,5,1,NULL,0,(void*)one));CHECK(ft()==107);CHECK(yui_unhook_call(mem+773));CHECK(ft()==8);
  CHECK(memcmp(mem,before,4096)==0);CHECK(!yui_hook_branch(mem+9,before+9,4,0,NULL,0,(void*)one));CHECK(VirtualFree(mem,0,MEM_RELEASE));
  noops();printf("Hook QA: %u checks, %u failures\n",checks,failures);return failures?1:0;
}
