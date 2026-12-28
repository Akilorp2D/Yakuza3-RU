#define _GNU_SOURCE
#include <sys/mman.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include "r3/src/yui_name_model.h"
#define MS __attribute__((ms_abi))
typedef struct {uint64_t hwnd; uint32_t message,pad; uint64_t wparam,lparam; uint32_t time,x,y,extra;} MSG;
static unsigned char *dll,*game,*dev,*ed,*pop,*mgr,*stack;
static MSG queued;
static int control,alt,unicode_result=1,keys_ok=1,proc_ok=1,mod_ok=1,logged,dispatch_count,translate_count;
static unsigned ch;
static uint64_t hwnd=0x1234,foreground=0x1234;
static uint64_t layout=0x4190419;
static unsigned expected_vk=0x5a, expected_scan=0x2c;
#define Q(p,o) (*(uint64_t*)((p)+(o)))
#define D(p,o) (*(uint32_t*)((p)+(o)))
#define W(p,o) (*(uint16_t*)((p)+(o)))
static int MS peek(MSG *m,uint64_t h,unsigned lo,unsigned hi,unsigned flags){(void)h;(void)lo;(void)hi;assert(flags==1);*m=queued;return 1;}
static uint64_t MS disp(const MSG *m){dispatch_count++;(void)m;return 7;}
static uint64_t MS module(const uint16_t *s){assert(s[0]=='u'&&s[5]=='2');return mod_ok?0x12345:0;}
static int MS getstate(unsigned char *s){memset(s,0,256);s[0x11]=control?0x80:0;s[0x12]=alt?0x80:0;return keys_ok;}
static int MS trans(unsigned vk,unsigned scan,const unsigned char *state,uint16_t *out,int n,unsigned flags,uint64_t h){assert(vk==expected_vk&&scan==expected_scan&&n==4&&flags==4&&h==layout);assert(!state[0x11]&&!state[0x12]);translate_count++;out[0]=ch;return unicode_result;}
static uint64_t MS fg(){return foreground;}
static void* MS proc(uint64_t h,const char *s){assert(h==0x12345);if(!proc_ok)return 0;if(!strcmp(s,"GetForegroundWindow"))return fg; if(!strcmp(s,"GetKeyboardState"))return getstate;assert(!strcmp(s,"ToUnicodeEx"));return trans;}
static uint64_t MS getlayout(unsigned tid){assert(tid==0);return layout;}
static void MS ylog(const char *s){assert(s);logged++;}
static unsigned char dest[14];
static void MS oldedit(unsigned char *e,void *input){(void)input;unsigned c=W(dev,0x138); unsigned n=D(e,0xc00);
 if(c==8&&n){e[--D(e,0xc00)]=0;}
 else if(c==13){memcpy(dest+1,e,12); D(e,0xc08)=2;}
 else if(c==27){D(e,0xc08)=3;}
 else if(ascii_ok(c)&&n<11){e[n]=c;e[n+1]=0;D(e,0xc00)=n+1;}
 W(dev,0x138)=0;}
static uintptr_t MS oldcap(void *p,void *title){(void)p;(void)title;return 0x55;}
typedef uintptr_t (MS *Capture)(void*,void*,void*);
static Capture runcap;
typedef unsigned char (MS *SteamShow)(void*,int,int,const char*,unsigned,const char*);
typedef unsigned char (MS *SteamGet)(void*,char*,unsigned,unsigned char*);
typedef unsigned char *(MS *SteamFilter)(unsigned char*,unsigned char*,unsigned char*);
static char steam_in[65],steam_shown[65];
static uint32_t MS slen(void *u){(void)u;return (uint32_t)strlen(steam_in)+1;}
static unsigned char MS sget(void*u,char *d,unsigned n){(void)u;if(n<strlen(steam_in)+1)return 0;memcpy(d,steam_in,strlen(steam_in)+1);return 1;}
static unsigned char MS sshow(void*u,int mode,int line,const char*label,unsigned n,const char*d){(void)u;(void)mode;(void)line;(void)label;(void)n;snprintf(steam_shown,sizeof steam_shown,"%s",d);return 1;}
static unsigned char *MS sfilter(unsigned char *a,unsigned char *b){(void)b;return a;}


static void absjmp(unsigned char *p,void *dest){p[0]=0xff;p[1]=0x25;D(p,2)=0;Q(p,6)=(uintptr_t)dest;}
static unsigned char *loadpe(const char *path){FILE*f=fopen(path,"rb");assert(f);fseek(f,0,SEEK_END);size_t n=ftell(f);rewind(f);unsigned char*b=malloc(n);assert(fread(b,1,n,f)==n);fclose(f);unsigned pe=D(b,60),o=pe+24,st=o+W(b,pe+20),sz=D(b,o+56),count=W(b,pe+6);unsigned char*m=mmap(0,sz,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(m!=MAP_FAILED);for(unsigned i=0;i<count;i++){unsigned a=st+i*40,va=D(b,a+12),rs=D(b,a+16),rp=D(b,a+20);if(rs){assert(rp+rs<=n&&va+rs<=sz);memcpy(m+va,b+rp,rs);}}free(b);return m;}
typedef int (MS *Peek)(MSG*,uint64_t,unsigned,unsigned,unsigned);
typedef uint64_t (MS *Dispatch)(const MSG *);
typedef void (MS *Editor)(unsigned char *,void *,unsigned char *);
static Peek runpeek;static Dispatch rundisp;static Editor runedit;
static void capture(){assert(runcap(pop,0,game+0x503edd)==0x55);Q(mgr,0x8b8)=(uintptr_t)pop;D(stack,0xa0)=1;Q(stack,0)=(uintptr_t)pop;}
static void reset(){memset(ed,0,0x1000);D(ed,0xc08)=1;D(ed,0xc10)=12;capture();W(dev,0x138)=0;queued=(MSG){.hwnd=hwnd,.message=0x100,.wparam=expected_vk,.lparam=(uint64_t)expected_scan<<16};control=alt=0;foreground=hwnd;mod_ok=proc_ok=keys_ok=1;unicode_result=1;}
// Need keep original MSG pointer identity: native function checks it before bypass.
static void key(unsigned c,int expected,unsigned want_len){
 ch=c;MSG msg={0};assert(runpeek(&msg,0,0,0,1));assert(Q(dll,0x3a780)==(uintptr_t)&msg);
 if(expected){assert(msg.message==0x102&&msg.wparam==c);assert(rundisp(&msg)==0);assert(W(dev,0x138)==0);runedit(ed,0,pop);assert(D(ed,0xc00)==want_len);}
 else {assert(msg.message==queued.message&&msg.wparam==queued.wparam);assert(rundisp(&msg)==7);}
}
int main(){dll=loadpe("dinput8-RC5-Names-R6.dll");game=mmap(0,0x1600000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(game!=MAP_FAILED);
 dev=calloc(1,0x200);ed=calloc(1,0x1000);pop=calloc(1,0x500);mgr=calloc(1,0x1000);stack=calloc(1,0x1000);
 Q(dll,0x3a7d8)=(uintptr_t)game;Q(dll,0x3c300)=(uintptr_t)module;Q(dll,0x3c310)=(uintptr_t)proc;Q(dll,0x3c450)=(uintptr_t)peek;Q(dll,0x3c448)=(uintptr_t)disp;
 Q(game,0xc2aa00)=(uintptr_t)peek;Q(game,0xc2aa08)=(uintptr_t)disp;Q(game,0xc2aa18)=(uintptr_t)getlayout;Q(game,0x11c6338)=hwnd;Q(game,0x1198218)=(uintptr_t)mgr;Q(game,0x1196c10)=(uintptr_t)stack;Q(game,0x15955c0)=(uintptr_t)dev;
 Q(pop,0)=(uintptr_t)(game+0xc53840);D(pop,0x1c8)=0x14;Q(pop,0x1f8)=(uintptr_t)ed;
 absjmp(dll+0x1800,ylog);absjmp(game+0x1e6cc0,oldedit);absjmp(game+0x233530,oldcap);runcap=(Capture)(dll+0x3350);
 runpeek=(Peek)(dll+0x2df0);rundisp=(Dispatch)(dll+0x2bc0);runedit=(Editor)(dll+0x3400);
 unsigned n=0;
 for(unsigned c=0x400;c<=0x451;c++)if(map_ru(c)){reset();key(c,1,2);unsigned char expect[2];assert(encode_glyph(c,expect)==2);assert(!memcmp(ed,expect,2)&&ed[2]==0);n++;}
 assert(n==66);
 reset();for(unsigned i=0;i<5;i++)key(0x410+i,1,2*(i+1));key(0x451,1,10);assert(D(ed,0xc00)==10&&ed[10]==0);
 W(dev,0x138)=8;runedit(ed,0,pop);assert(D(ed,0xc00)==8&&ed[8]==0);
 reset();key('A',0,0);key(0x3042,0,0);control=1;key(0x42f,0,0);control=0;alt=1;key(0x42f,0,0);
 reset();unicode_result=-1;key(0x42f,0,0);unicode_result=2;key(0x42f,0,0);unicode_result=1;
 reset();proc_ok=0;key(0x42f,0,0);proc_ok=1;mod_ok=0;key(0x42f,0,0);mod_ok=1;keys_ok=0;key(0x42f,0,0);
 reset();foreground=0x5678;key(0x42f,0,0);
 reset();queued.hwnd=0x5678;key(0x42f,0,0);
 reset();queued.message=0x101;key(0x42f,0,0);
 reset();Q(dll,0x3a7d0)=0;MSG q={0};ch=0x42f;assert(runpeek(&q,0,0,0,1)&&q.message==0x100&&Q(dll,0x3a780)==0);assert(rundisp(&q)==7);
 // Every caller accepted independently, unrelated caller denied.
 unsigned callers[]={0x503edd,0x503ff3,0x7da3cd};
 for(unsigned i=0;i<3;i++){reset();assert(runcap(pop,0,game+callers[i])==0x55);assert(Q(dll,0x3a7d0)==(uintptr_t)pop);key(0x42f,1,2);}
 reset();assert(runcap(pop,0,game+0x1234)==0x55);assert(!Q(dll,0x3a7d0));
 // Mixed Cyrillic+ASCII and native Enter in order, even after input sampler clears.
 reset();MSG m;
 const unsigned chars[]={0x410,'B',0x451,13};
 for(unsigned i=0;i<4;i++){queued.message=0x102;queued.wparam=chars[i];assert(runpeek(&m,0,0,0,1));assert(rundisp(&m)==0);}
 memset(dest,0x55,sizeof dest);
 for(unsigned i=0;i<4;i++){W(dev,0x138)=0;runedit(ed,0,pop);}
 unsigned char expected[12]={0};size_t j=0;j+=encode_glyph(0x410,expected+j);expected[j++]='B';j+=encode_glyph(0x451,expected+j);
 assert(!memcmp(expected,dest+1,12)&&dest[0]==0x55&&dest[13]==0x55&&D(ed,0xc08)==2);
 unsigned char decoded[32];assert(decode_name(dest+1,decoded));assert(!strcmp((char*)decoded,"АBё"));
 // Test scope reset clears previous pending messages even on reused popup.
 reset();queued.message=0x102;queued.wparam=0x42f;assert(runpeek(&m,0,0,0,1));assert(rundisp(&m)==0);assert(runcap(pop,0,game+0x7da3cd)==0x55);runedit(ed,0,pop);assert(!D(ed,0xc00));
 reset();queued.message=0x102;queued.wparam=27;assert(runpeek(&m,0,0,0,1));assert(rundisp(&m)==0);runedit(ed,0,pop);assert(D(ed,0xc08)==3);
 // Steam virtual keyboard (actual compiled RC5 methods, API mocked).
 uint64_t table[24]={0},utils=(uintptr_t)table;
 table[0xa0/8]=(uintptr_t)sshow;table[0xa8/8]=(uintptr_t)slen;table[0xb0/8]=(uintptr_t)sget;
 SteamShow show=(SteamShow)(dll+0x2e70);SteamGet get=(SteamGet)(dll+0x3050);SteamFilter filter=(SteamFilter)(dll+0x2d40);
 absjmp(game+0x230aa0,sfilter);
 for(unsigned i=0;i<3;i++){reset();assert(runcap(pop,0,game+callers[i])==0x55);Q(pop,0x440)=(uintptr_t)(dest+1);memset(dest,0x55,sizeof dest);
 strcpy(steam_in,"АБВГДЕ");assert(get(&utils,(char*)dest+1,12,pop));assert(dest[0]==0x55&&dest[13]==0x55&&dest[11]==0&&dest[12]==0);
 assert(decode_name(dest+1,decoded)&&!strcmp((char*)decoded,"АБВГД"));
 memcpy(pop+0x240,dest+1,12);assert(show(&utils,0,0,"Name",12,(char*)pop+0x240));assert(!strcmp(steam_shown,"АБВГД"));
 assert(filter(dest+1,dest+13,pop)==dest+11);}
 // Out-of-scope Steam returns exact original ASCII.
 reset();Q(dll,0x3a7d0)=0;strcpy(steam_in,"Latin");assert(get(&utils,(char*)dest+1,12,pop)&&!strcmp((char*)dest+1,"Latin"));
 printf("Actual RC5 Name R6 DLL: all %u Cyrillic characters through exact compiled Peek -> Dispatch -> editor -> glyph bytes; limit, Backspace, unrelated windows, keyboard modifiers, failed APIs and out-of-scope PASS.\n",n);
}
