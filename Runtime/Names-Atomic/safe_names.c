#include <stdint.h>
#include <stddef.h>
#include "yui_name_model.h"
#define API __attribute__((ms_abi))
#define EXPORT __attribute__((visibility("hidden"),noinline,used))
#define AT(p,o,t) (*(t *)((uint8_t*)(p)+(o)))
#define Q(p,o) AT(p,o,uintptr_t)
#define D(p,o) AT(p,o,uint32_t)
#define W(p,o) AT(p,o,uint16_t)
#define B(p,o) AT(p,o,uint8_t)
#define LOAD(p) __atomic_load_n((p),__ATOMIC_ACQUIRE)
#define STORE(p,v) __atomic_store_n((p),(v),__ATOMIC_RELEASE)
extern __attribute__((visibility("hidden"))) uintptr_t API (*imp_module)(const uint16_t*);
extern __attribute__((visibility("hidden"))) uintptr_t API (*imp_proc)(uintptr_t,const char*);
extern __attribute__((visibility("hidden"))) int API (*imp_protect)(void*,size_t,uint32_t,uint32_t*);
extern __attribute__((visibility("hidden"))) int API (*imp_peekw)(void*,uintptr_t,unsigned,unsigned,unsigned);
extern __attribute__((visibility("hidden"))) uintptr_t API (*imp_dispatchw)(const void*);
extern __attribute__((visibility("hidden"))) void API oldlog(const char*);
typedef int (API *Peek)(void*,uintptr_t,unsigned,unsigned,unsigned);
typedef uintptr_t (API *Disp)(const void*);
typedef uintptr_t (API *Update)(void*,uintptr_t,uintptr_t,uintptr_t);
typedef uintptr_t (API *Foreground)(void);
typedef int (API *KeyboardState)(uint8_t*);
typedef int (API *ToUnicode)(unsigned,unsigned,const uint8_t*,uint16_t*,int,unsigned,uintptr_t);
typedef uintptr_t (API *Layout)(unsigned);
typedef uint32_t (API *ThreadId)(void);
typedef uint32_t (API *WindowThread)(uintptr_t,void*);
typedef struct {uintptr_t hwnd; uint32_t message,pad;uintptr_t wp,lp;uint32_t time,x,y,extra;} MSG;
typedef struct {uint64_t gen;unsigned ch;} Cell;
static uintptr_t game, orig_peek,orig_disp,orig_update,fg,keyboard,unicode_api,layout_api,thread_api,window_thread;
static unsigned enabled;
static uint32_t producer_tid,consumer_tid;
static uint64_t generation;
static uintptr_t scope_popup,scope_editor,scope_dest,scope_hwnd;
static uint32_t head,tail;
static Cell queue[64];
/* Single verified producer is native pump; only popup update consumes. */
static uintptr_t msg_identity;
static uint64_t msg_gen;
static unsigned msg_synthetic;
static uint32_t overflow;
static uint64_t nextgen(uint64_t old,int active){
 uint64_t n=(old|1u)+1;return n+(active?1u:0u);
}
static void deactivate(void){
 uint64_t g=LOAD(&generation);if(g&1)STORE(&generation,nextgen(g,0));
}
static int is_scope_top(uintptr_t p){
 uintptr_t mgr=Q(game,0x1198218),stack=Q(game,0x1196c10);
 if(!p||!mgr||!stack||Q(mgr,0x8b8)!=p)return 0;
 uint32_t n=D(stack,0xa0);
 return n>=1&&n<=10&&Q(stack,(n-1)*16)==p;
}
/* Only called on native popup thread, never dereference object on WndProc thread. */
static int classify(uintptr_t p,uintptr_t* edout,uintptr_t* dstout){
 if(!is_scope_top(p)||Q(p,0)!=game+0xc53840||D(p,0x1c8)!=0x14||B(p,0x210)!=0||B(p,0x218)==0)return 0;
 uintptr_t e=Q(p,0x1f8),d=Q(p,0x440);
 if(!e||!d||D(e,0xc10)!=12||D(e,0xc08)!=1)return 0;
 if(D(game,0x11c64d0)!=0xacf8)return 0;
 uintptr_t darts=game+0x11c6510+0xc000;
 uintptr_t hbase=game+0x11c6510+0xb670;
 uint32_t idx=D(hbase,0x540);
 if(d!=darts&&(idx>=5||d!=hbase+0x200+idx*0xc0))return 0;
 *edout=e;*dstout=d;return 1;
}
static uint64_t activate(uintptr_t p,uintptr_t e,uintptr_t d){
 uint64_t g=LOAD(&generation);
 uintptr_t hwnd=Q(game,0x11c6338);
 if(!hwnd){deactivate();return 0;}
 uint32_t wt=((WindowThread)window_thread)(hwnd,0);
 if(!wt){deactivate();return 0;}
 uint32_t empty=0;__atomic_compare_exchange_n(&producer_tid,&empty,wt,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
 if(LOAD(&producer_tid)!=wt){deactivate();return 0;}
 if((g&1)&&scope_popup==p&&scope_editor==e&&scope_dest==d&&LOAD(&scope_hwnd)==hwnd)return g;
 if(g&1)deactivate();
 scope_popup=p;scope_editor=e;scope_dest=d;STORE(&scope_hwnd,hwnd);
 g=nextgen(LOAD(&generation),1);STORE(&generation,g);return g;
}
static int push(uint64_t g,unsigned ch){
 uint32_t t=LOAD(&tail),h=LOAD(&head);
 if(t-h>=64){STORE(&overflow,1);return 0;}
 queue[t&63].gen=g;queue[t&63].ch=ch;STORE(&tail,t+1);return 1;
}
static int buffer_valid(const uint8_t *e,unsigned n){
 if(n>12||e[n])return 0;
 for(size_t i=0;i<n;){unsigned c=read_utf8(e,n,&i);if(!ascii_ok(c)&&!unmap_ru(c))return 0;}
 return 1;
}
static int edit_char(uintptr_t ed,unsigned ch){
 uint8_t *e=(uint8_t*)ed;unsigned n=D(ed,0xc00);
 if(ch==8){
   if(B(ed,0xc0c)){for(unsigned i=0;i<0x400;i++)e[i]=0;D(ed,0xc00)=0;B(ed,0xc0c)=0;return 1;}
   if(!n||!buffer_valid(e,n))return 0;
   unsigned prev=n-1;while(prev&&(e[prev]&0xc0)==0x80)prev--;
   for(unsigned i=prev;i<n;i++)e[i]=0;D(ed,0xc00)=prev;return 1;
 }
 uint8_t tmp[2];unsigned m=encode_glyph(ch,tmp);if(!m)return 0;
 if(B(ed,0xc0c)){for(unsigned i=0;i<0x400;i++)e[i]=0;D(ed,0xc00)=n=0;B(ed,0xc0c)=0;}
 if(!buffer_valid(e,n)||n+m>11)return 0;
 e[n]=tmp[0];if(m==2)e[n+1]=tmp[1];e[n+m]=0;D(ed,0xc00)=n+m;return 1;
}
/* Consume queued letters before original popup update; original editor owns Enter/Esc,
   render, cursor and native copies. Only write editor's in-memory buffer. */
static void drain(uint64_t g,uintptr_t ed){
 uint32_t h=LOAD(&head),t=LOAD(&tail);unsigned k=0;
 while(h!=t&&k++<64){
  Cell c=queue[h&63];
  if(c.gen==g)edit_char(ed,c.ch);
  STORE(&head,++h);
 }
}
EXPORT uintptr_t API popup_update(void *p,uintptr_t a,uintptr_t b,uintptr_t c){
 Update orig=(Update)orig_update;
 if(!LOAD(&enabled))return orig(p,a,b,c);
 uint32_t tid=((ThreadId)thread_api)(),owner=LOAD(&consumer_tid);
 if(owner&&owner!=tid)return orig(p,a,b,c);
 uintptr_t ed=0,dst=0;
 if(!owner){
  if(!tid||!classify((uintptr_t)p,&ed,&dst))return orig(p,a,b,c);
  uint32_t empty=0;__atomic_compare_exchange_n(&consumer_tid,&empty,tid,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
  if(LOAD(&consumer_tid)!=tid)return orig(p,a,b,c);
 }

 if(classify((uintptr_t)p,&ed,&dst)){
  uint64_t g=activate((uintptr_t)p,ed,dst);if(g)drain(g,ed);
 }else if(scope_popup==(uintptr_t)p||!is_scope_top(scope_popup))deactivate();
 uintptr_t r=orig(p,a,b,c);
 uintptr_t nexted=0,nextdst=0;
 if(!classify((uintptr_t)p,&nexted,&nextdst)){
  if(scope_popup==(uintptr_t)p||!is_scope_top(scope_popup))deactivate();
 }else activate((uintptr_t)p,nexted,nextdst);
 if(__atomic_exchange_n(&overflow,0,__ATOMIC_ACQ_REL))oldlog("Name atomic: input queue overflow; excess symbols ignored");
 return r;
}
static int current_scope(uint64_t g,uintptr_t hwnd){
 return LOAD(&enabled)&&(g&1)&&g==LOAD(&generation)&&hwnd&&hwnd==LOAD(&scope_hwnd);
}
static int physical_char(MSG*m){
 uint8_t keys[256];uint16_t out[4]={0};
 if(m->message!=0x100||((Foreground)fg)()!=m->hwnd)return 0;
 if(!((KeyboardState)keyboard)(keys)||keys[0x11]&0x80||keys[0x12]&0x80)return 0;
 int n=((ToUnicode)unicode_api)((unsigned)m->wp,((unsigned)m->lp>>16)&255,keys,out,4,4,((Layout)layout_api)(0));
 return n==1&&map_ru(out[0])?out[0]:0;
}
EXPORT int API peek_hook(void *p,uintptr_t h,unsigned lo,unsigned hi,unsigned flags){
 Peek orig=(Peek)orig_peek;
 uintptr_t ret=(uintptr_t)__builtin_return_address(0);
 if(!LOAD(&enabled)||ret!=game+0x4cf4f9||!(flags&1)||LOAD(&producer_tid)!=((ThreadId)thread_api)())return orig(p,h,lo,hi,flags);
 uint64_t gen=LOAD(&generation);
 msg_identity=0;
 if(!(gen&1))return orig(p,h,lo,hi,flags);
 int r=imp_peekw(p,h,lo,hi,flags);
 if(!r)return r;
 MSG*m=(MSG*)p;
 msg_identity=(uintptr_t)p;msg_gen=gen;msg_synthetic=0;
 if(current_scope(gen,m->hwnd)){
  int ch=physical_char(m);
  if(ch){m->message=0x102;m->wp=(uintptr_t)ch;msg_synthetic=1;}
 }
 return r;
}
EXPORT uintptr_t API dispatch_hook(const void*p){
 Disp orig=(Disp)orig_disp;
 uintptr_t ret=(uintptr_t)__builtin_return_address(0);
 if(!LOAD(&enabled)||ret!=game+0x4cf513||LOAD(&producer_tid)!=((ThreadId)thread_api)()||msg_identity!=(uintptr_t)p)return orig(p);
 msg_identity=0; const MSG*m=(const MSG*)p;uint64_t g=msg_gen;
 if(m->message==0x102&&current_scope(g,m->hwnd)){
  unsigned ch=(unsigned)m->wp;
  if(m->wp<=0xffff&&(map_ru(ch)||ascii_ok(ch)||ch==8)){
   push(g,ch);
   return 0;
  }
 }
 if(msg_synthetic)return 0; /* never inject synthetic character into new scope */
 return imp_dispatchw(p);
}
static const uint8_t pbytes[]={0xff,0x15,0x07,0xb5,0x75,0x00};
static const uint8_t dbytes[]={0xff,0x15,0xf5,0xb4,0x75,0x00};
static const uint8_t vbytes[]={0x40,0x53,0x48,0x81,0xec,0x90,0x00,0x00,0x00,0x48,0x8b,0xd9};
static const uint16_t user32[]={0x75,0x73,0x65,0x72,0x33,0x32,0x2e,0x64,0x6c,0x6c,0};
static const uint16_t kernel32[]={0x6b,0x65,0x72,0x6e,0x65,0x6c,0x33,0x32,0x2e,0x64,0x6c,0x6c,0};
static int eq(uintptr_t at,const uint8_t* expected,unsigned n){
 for(unsigned i=0;i<n;i++)if(B(at,i)!=expected[i])return 0;return 1;
}
static int cas(uintptr_t *p,uintptr_t old,uintptr_t replacement){
 return __atomic_compare_exchange_n(p,&old,replacement,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
}
EXPORT int API safe_init(void *base){
 if(!base||game)return 0;
 uintptr_t addr=(uintptr_t)base;
 uintptr_t m=imp_module(user32);if(!m)return 0;
 uintptr_t a=imp_proc(m,"PeekMessageA"),d=imp_proc(m,"DispatchMessageA");
 fg=imp_proc(m,"GetForegroundWindow");keyboard=imp_proc(m,"GetKeyboardState");unicode_api=imp_proc(m,"ToUnicodeEx");layout_api=imp_proc(m,"GetKeyboardLayout");window_thread=imp_proc(m,"GetWindowThreadProcessId");
 uintptr_t km=imp_module(kernel32);if(!km)return 0;thread_api=imp_proc(km,"GetCurrentThreadId");
 if(!a||!d||!fg||!keyboard||!unicode_api||!layout_api||!window_thread||!thread_api)return 0;
 uintptr_t *pa=(uintptr_t*)(addr+0xc2aa00),*pd=(uintptr_t*)(addr+0xc2aa08),*pu=(uintptr_t*)(addr+0xc53858);
 uintptr_t u=addr+0x232800;
 if(((uintptr_t)pa|(uintptr_t)pd|(uintptr_t)pu)&7)return 0;
 if(LOAD(pa)!=a||LOAD(pd)!=d||LOAD(pu)!=u||!eq(addr+0x4cf4f3,pbytes,sizeof pbytes)||!eq(addr+0x4cf50d,dbytes,sizeof dbytes)||!eq(u,vbytes,sizeof vbytes))return 0;
 uintptr_t pagea=addr+0xc2a000,pageu=addr+0xc53000;
 uint32_t oa=0,ou=0,tmp=0;
 if(!imp_protect((void*)pagea,4096,4,&oa))return 0;
 if(!(oa==2||oa==4)){imp_protect((void*)pagea,4096,oa,&tmp);return 0;}
 if(!imp_protect((void*)pageu,4096,4,&ou)){imp_protect((void*)pagea,4096,oa,&tmp);return 0;}
 if(!(ou==2||ou==4)){imp_protect((void*)pageu,4096,ou,&tmp);imp_protect((void*)pagea,4096,oa,&tmp);return 0;}
 game=addr;orig_peek=a;orig_disp=d;orig_update=u;
 /* Publish pass-through wrapper pointers. On CAS failure never remove a wrapper
    already observed by another running thread; proxy DLL remains EXE-imported. */
 int ok=cas(pd,d,(uintptr_t)&dispatch_hook)&&cas(pa,a,(uintptr_t)&peek_hook)&&cas(pu,u,(uintptr_t)&popup_update);
 int r1=imp_protect((void*)pageu,4096,ou,&tmp),r2=imp_protect((void*)pagea,4096,oa,&tmp);
 if(!ok||!r1||!r2){oldlog("Name atomic: publication blocked; installed wrappers pass through");return 0;}
 STORE(&enabled,1);oldlog("Name atomic: physical keyboard scopes ready; Steam Unicode not supported");return 1;
}
