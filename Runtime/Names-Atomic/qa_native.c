#define _GNU_SOURCE
#include <sys/mman.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include "yui_name_model.h"
#define MS __attribute__((ms_abi))
typedef struct {uint64_t hwnd; uint32_t message,pad; uint64_t wp,lp; uint32_t time,x,y,extra;} MSG;
typedef int (MS *Peek)(MSG*,uint64_t,unsigned,unsigned,unsigned);
typedef uint64_t (MS *Disp)(const MSG*);
typedef uint64_t (MS *Update)(void*,uint64_t,uint64_t,uint64_t);
typedef int (MS *Init)(void*);
#define Q(p,o) (*(uint64_t*)((p)+(o)))
#define D(p,o) (*(uint32_t*)((p)+(o)))
#define W(p,o) (*(uint16_t*)((p)+(o)))
#define B(p,o) (*(uint8_t*)((p)+(o)))
static uint8_t *dll,*game,*pop,*ed,*mgr,*stack,*dev,*dest;
static unsigned fg,ch,alt,ctrl,unicode_result,keys_ok,fail_api,protcalls,protect_fail,inject_race,pa,da,pw,dw,updatecalls,logged;
static uint64_t hwnd=0x1234;static MSG queued;static _Thread_local uint32_t tid=2000;
static int MS peeka(MSG*m,uint64_t h,unsigned lo,unsigned hi,unsigned f){pa++;*m=queued;return 1;}
static int MS peekw(MSG*m,uint64_t h,unsigned lo,unsigned hi,unsigned f){pw++;*m=queued;return 1;}
static uint64_t MS dispa(const MSG*m){da++;if(m->message==0x102&&m->hwnd==hwnd)W(dev,0x138)=m->wp;return 7;}
static uint64_t MS dispw(const MSG*m){dw++;if(m->message==0x102&&m->hwnd==hwnd)W(dev,0x138)=m->wp;return 8;}
static uint32_t MS thread_id(void){return tid;}
static uint32_t MS window_thread(uintptr_t h,void *unused){assert(h==hwnd&&!unused);return 1000;}
static uint64_t MS foreground(void){return fg;}
static uint64_t MS layout(unsigned x){assert(x==0);return 0x4190419;}
static int MS keyboard(uint8_t*b){memset(b,0,256);b[0x11]=ctrl?0x80:0;b[0x12]=alt?0x80:0;return keys_ok;}
static int MS unicode_api(unsigned vk,unsigned scan,const uint8_t*b,uint16_t*out,int n,unsigned flags,uint64_t lang){assert(vk==0x5a&&scan==0x2c&&n==4&&flags==4&&lang==0x4190419);assert(!b[0x11]&&!b[0x12]);out[0]=ch;return unicode_result;}
static uint64_t MS module(const uint16_t *s){assert(s[0]=='u'||s[0]=='k');return fail_api?0:123;}
static void* MS proc(uint64_t m,const char*s){assert(m==123);if(!strcmp(s,"PeekMessageA"))return peeka;if(!strcmp(s,"DispatchMessageA"))return dispa;if(!strcmp(s,"GetForegroundWindow"))return foreground;if(!strcmp(s,"GetKeyboardState"))return keyboard;if(!strcmp(s,"ToUnicodeEx"))return unicode_api;if(!strcmp(s,"GetKeyboardLayout"))return layout;if(!strcmp(s,"GetWindowThreadProcessId"))return window_thread;if(!strcmp(s,"GetCurrentThreadId"))return thread_id;abort();}
static int MS protect(void*p,size_t n,unsigned prot,unsigned*out){assert(n==4096&&(p==game+0xc2a000||p==game+0xc53000));protcalls++;if(protect_fail==protcalls)return 0;*out=prot==4?2:4;if(inject_race&&protcalls==2)Q(game,0xc53858)=0x12345678;return 1;}
static void MS ylog(const char*s){assert(s);logged++;}
static uint64_t MS original_update(void*p,uint64_t a,uint64_t b,uint64_t c){assert(p==pop);assert(a==1&&b==2&&c==3);updatecalls++;if(D(ed,0xc08)==1){unsigned v=W(dev,0x138),n=D(ed,0xc00);if(v==13){memcpy(dest,ed,12);D(ed,0xc08)=2;}else if(v==27){D(ed,0xc08)=3;}else if(ascii_ok(v)&&n<11){ed[n]=v;ed[n+1]=0;D(ed,0xc00)=n+1;}else if(v==8&&n)ed[--D(ed,0xc00)]=0;W(dev,0x138)=0;}return 0x55;}
static void absjmp(uint8_t*p,void*dest){p[0]=0xff;p[1]=0x25;D(p,2)=0;Q(p,6)=(uintptr_t)dest;}
static uint8_t *loadpe(const char *path){FILE*f=fopen(path,"rb");assert(f);fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);uint8_t*b=malloc(n);assert(fread(b,1,n,f)==n);fclose(f);unsigned pe=D(b,60),o=pe+24,st=o+W(b,pe+20),sz=D(b,o+56),count=W(b,pe+6);uint8_t*m=mmap(0,sz,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(m!=MAP_FAILED);for(unsigned i=0;i<count;i++){unsigned a=st+i*40,va=D(b,a+12),rs=D(b,a+16),rp=D(b,a+20);if(rs){assert(rp+rs<=n&&va+rs<=sz);memcpy(m+va,b+rp,rs);}}free(b);return m;}
static Peek pump_peek;static Disp pump_disp;static Init init;
static void init_fixture(void){
 dll=loadpe("dinput8-RC5-Names-Atomic.dll");game=mmap(0,0x1600000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(game!=MAP_FAILED);
 pop=calloc(1,0x500);ed=calloc(1,0x1000);mgr=calloc(1,0x1000);stack=calloc(1,0x1000);dev=calloc(1,0x200);
 Q(dll,0x3c300)=(uintptr_t)module;Q(dll,0x3c310)=(uintptr_t)proc;Q(dll,0x3c390)=(uintptr_t)protect;Q(dll,0x3c450)=(uintptr_t)peekw;Q(dll,0x3c448)=(uintptr_t)dispw;
 Q(game,0xc2aa00)=(uintptr_t)peeka;Q(game,0xc2aa08)=(uintptr_t)dispa;Q(game,0xc53858)=(uintptr_t)(game+0x232800);
 Q(game,0x11c6338)=hwnd;Q(game,0x1198218)=(uintptr_t)mgr;Q(game,0x1196c10)=(uintptr_t)stack;Q(game,0x15955c0)=(uintptr_t)dev;D(game,0x11c64d0)=0xacf8;
 Q(pop,0)=(uintptr_t)(game+0xc53840);D(pop,0x1c8)=0x14;Q(pop,0x1f8)=(uintptr_t)ed;B(pop,0x218)=1;
 Q(mgr,0x8b8)=(uintptr_t)pop;D(stack,0xa0)=1;Q(stack,0)=(uintptr_t)pop;absjmp(dll+0x1800,ylog);
 memset(game+0x4cf4e0,0x90,0x40);const uint8_t pre[]={0x8b,0x44,0x24,0x28,0x48,0x83,0xec,0x38,0x89,0x44,0x24,0x20};const uint8_t pc[]={0xff,0x15,0x07,0xb5,0x75,0x00},dc[]={0xff,0x15,0xf5,0xb4,0x75,0x00};
 const uint8_t pend[]={0x48,0x83,0xc4,0x38,0xc3},dpre[]={0x48,0x83,0xec,0x28},dend[]={0x48,0x83,0xc4,0x28,0xc3};
 memcpy(game+0x4cf4e0,pre,sizeof pre);memcpy(game+0x4cf4f3,pc,6);memcpy(game+0x4cf4f9,pend,5);memcpy(game+0x4cf500,dpre,4);memcpy(game+0x4cf50d,dc,6);memcpy(game+0x4cf513,dend,5);pump_peek=(Peek)(game+0x4cf4e0);pump_disp=(Disp)(game+0x4cf500);
 const uint8_t v[]={0x40,0x53,0x48,0x81,0xec,0x90,0x00,0x00,0x00,0x48,0x8b,0xd9,0x48,0x81,0xc4,0x90,0,0,0,0x5b};memcpy(game+0x232800,v,sizeof v);absjmp(game+0x232800+sizeof v,original_update);
 assert(B(dll,0x2352)==0xe8);init=(Init)(dll+0x2357+(int32_t)D(dll,0x2353));alt=ctrl=fail_api=protcalls=protect_fail=inject_race=pa=da=pw=dw=updatecalls=logged=0;fg=hwnd;keys_ok=unicode_result=1;
}
static void frame_tid(uint32_t t){uint32_t old=tid;tid=t;Update upd=(Update)Q(game,0xc53858);assert(upd(pop,1,2,3)==0x55);tid=old;}
static void frame(void){frame_tid(2000);}
static void reset(unsigned idx){memset(ed,0,0x1000);D(ed,0xc08)=1;D(ed,0xc10)=12;B(pop,0x218)=1;B(pop,0x210)=0;D(game,0x11c6510+0xbbb0)=idx;dest=game+0x11c6510+(idx==5?0xc000:0xb870+idx*0xc0);memset(dest,0x55,14);memset(dest,0,12);Q(pop,0x440)=(uintptr_t)dest;W(dev,0x138)=0;queued=(MSG){.hwnd=hwnd,.message=0x100,.wp=0x5a,.lp=0x2c0000};fg=hwnd;ctrl=alt=0;keys_ok=unicode_result=1;frame();}
static uint64_t key_tid(unsigned c,unsigned msg,uint32_t t){uint32_t old=tid;tid=t;ch=c;queued.message=msg;queued.wp=msg==0x100?0x5a:c;MSG m={0};assert(pump_peek(&m,0,0,0,1));uint64_t r=pump_disp(&m);tid=old;return r;}
static uint64_t key(unsigned c,unsigned msg){return key_tid(c,msg,1000);}
static _Atomic int done;
static void *producer_test(void*unused){(void)unused;for(unsigned i=0;i<60;i++)assert(key(0x410+i%10,0x100)==0);atomic_store(&done,1);return 0;}
static void *consumer_test(void*unused){(void)unused;while(!atomic_load(&done))frame();frame();return 0;}
int main(){
 init_fixture();assert(init(game)==1);assert(protcalls==4);assert(Q(game,0xc2aa00)!=(uintptr_t)peeka&&Q(game,0xc2aa08)!=(uintptr_t)dispa&&Q(game,0xc53858)!=(uintptr_t)(game+0x232800));assert(D(dll,0xa028)==0);
 unsigned n=0;for(unsigned idx=0;idx<=5;idx++)for(unsigned c=0x400;c<=0x451;c++)if(map_ru(c)){D(ed,0xc08)=3;frame();reset(idx);assert(key(c,0x100)==0);assert(W(dev,0x138)==0);frame();uint8_t want[2];assert(encode_glyph(c,want)==2);assert(D(ed,0xc00)==2&&!memcmp(ed,want,2)&&ed[2]==0);n++;}assert(n==396);
 D(ed,0xc08)=3;frame();reset(5);assert(key(0x410,0x100)==0);assert(key('B',0x102)==0);assert(key(0x451,0x100)==0);frame();uint8_t want[12]={0};unsigned j=encode_glyph(0x410,want);want[j++]='B';j+=encode_glyph(0x451,want+j);assert(j==5&&!memcmp(ed,want,6));assert(key(8,0x102)==0);frame();assert(D(ed,0xc00)==3);assert(key(0x451,0x100)==0);assert(key(13,0x102)==8);frame();assert(D(ed,0xc08)==2&&!memcmp(dest,want,12)&&dest[12]==0x55&&dest[13]==0x55);
 reset(0);Q(pop,0x440)=(uintptr_t)(dest+1);frame();assert(key(0x410,0x100)==7);reset(0);B(pop,0x210)=1;frame();assert(key(0x410,0x100)==7);reset(0);D(ed,0xc10)=11;frame();assert(key(0x410,0x100)==7);
 reset(0);fg=0x9999;assert(key(0x410,0x100)==8);reset(0);ctrl=1;assert(key(0x410,0x100)==8);reset(0);alt=1;assert(key(0x410,0x100)==8);reset(0);unicode_result=0;assert(key(0x410,0x100)==8);reset(0);queued.hwnd=0x4321;assert(key(0x410,0x100)==8);
 reset(1);for(unsigned i=0;i<6;i++)assert(key(0x410+i,0x100)==0);frame();assert(D(ed,0xc00)==10);assert(key('X',0x102)==0);frame();assert(D(ed,0xc00)==11);assert(key(0x451,0x100)==0);frame();assert(D(ed,0xc00)==11);assert(key(8,0x102)==0);frame();assert(D(ed,0xc00)==10);
 reset(0);assert(key(0x410,0x100)==0);D(ed,0xc08)=3;frame();reset(4);assert(D(ed,0xc00)==0);
 reset(0);assert(key_tid(0x410,0x100,3333)==7);assert(key(0x410,0x100)==0);frame_tid(3333);assert(!D(ed,0xc00));frame();assert(D(ed,0xc00)==2);
 reset(0);atomic_store(&done,0);pthread_t a,b;assert(!pthread_create(&a,0,producer_test,0));assert(!pthread_create(&b,0,consumer_test,0));pthread_join(a,0);pthread_join(b,0);assert(D(ed,0xc00)==10);for(unsigned i=0;i<5;i++){uint8_t pair[2];encode_glyph(0x410+i,pair);assert(!memcmp(ed+2*i,pair,2));}
 init_fixture();game[0x4cf4f3]=0x90;assert(init(game)==0&&protcalls==0&&Q(game,0xc2aa00)==(uintptr_t)peeka);
 init_fixture();protect_fail=2;assert(init(game)==0&&Q(game,0xc2aa00)==(uintptr_t)peeka&&Q(game,0xc2aa08)==(uintptr_t)dispa);
 init_fixture();inject_race=1;assert(init(game)==0);assert(Q(game,0xc53858)==0x12345678);queued=(MSG){.hwnd=hwnd,.message=0x100,.wp=0x5a,.lp=0x2c0000};assert(key(0x410,0x100)==7&&pa==1&&da==1&&pw==0&&dw==0);
 init_fixture();protect_fail=3;assert(init(game)==0);reset(0);assert(key(0x410,0x100)==7&&pa==1&&da==1&&pw==0&&dw==0);
 printf("Actual Atomic DLL native test: 396 Cyrillic glyph routes (66x6), exact 6-byte IAT calls/returns, scoped popup vtable, mixed input, confirm, bounds, stale generation, fallback, CAS failure and protection failure PASS\n");
}
