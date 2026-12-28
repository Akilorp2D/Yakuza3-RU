/* Compile Linux only with -Itest-shim. No game code or real process memory. */
#define _GNU_SOURCE
#include <sys/mman.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include "yui_name.c"

static unsigned char popup[0x500],editor[0xc18],manager[0x1000],stack[0xb0],device[0x200],dest[16];
static unsigned char *base;
static int peekA,peekW,dispA,dispW;
void yui_log(const char *line){(void)line;}
static MSG queued;
static int hooks_count,unhooks_count,refuse_at;

int yui_hook_branch(unsigned char *site,const unsigned char *old,unsigned n,int jump,const unsigned char *prefix,unsigned pn,void *target){
 (void)jump;(void)prefix;(void)pn;(void)target;
 assert(memcmp(site,old,n)==0);
 if(hooks_count==refuse_at)return 0;
 hooks_count++;return 1;
}
int yui_unhook_call(unsigned char *site){(void)site;unhooks_count++;return 1;}
BOOL PeekMessageW(MSG *m,HWND h,UINT min,UINT max,UINT f){(void)h;(void)min;(void)max;(void)f;peekW++;*m=queued;return 1;}
static BOOL PeekMessageA_fake(MSG *m,HWND h,UINT min,UINT max,UINT f){(void)h;(void)min;(void)max;(void)f;peekA++;*m=queued;return 1;}
LRESULT DispatchMessageW(const MSG *m){(void)m;dispW++;return 22;}
static LRESULT DispatchMessageA_fake(const MSG *m){(void)m;dispA++;return 11;}
static uintptr_t orig_capture(void *p,void *title){(void)p;(void)title;return 0x1234;}
static unsigned char *orig_filter(unsigned char *p,unsigned char *end){(void)end;return p;}
static void orig_editor(void *p,void *input){
 (void)input;unsigned char *ed=p;
 uint16_t c=WORDAT(device,0x138);WORDAT(device,0x138)=0;
 if(DWORDAT(ed,0xc08)!=1)return;
 uint32_t n=DWORDAT(ed,0xc00);
 if(c==8){ if(n)ed[--n]=0;DWORDAT(ed,0xc00)=n; }
 else if(c==0x1b){memcpy(ed,ed+0x400,0x400);DWORDAT(ed,0xc00)=DWORDAT(ed,0xc04);DWORDAT(ed,0xc08)=3;}
 else if(c==0xd){memcpy(ed+0x400,ed,0x400);DWORDAT(ed,0xc04)=n;DWORDAT(ed,0xc08)=2;}
 else if(ascii_ok(c)&&n<YUI_NAME_MAX){ed[n++]=(unsigned char)c;ed[n]=0;DWORDAT(ed,0xc00)=n;}
 memcpy(ed+0x800,ed,0x400);
}
static void tramp(unsigned char *p,void *fn){p[0]=0x48;p[1]=0xb8;memcpy(p+2,&fn,8);p[10]=0xff;p[11]=0xe0;}
static void setup(void){
 base=mmap(NULL,0x1600000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(base!=MAP_FAILED);
 g_base=base;
 memset(popup,0,sizeof(popup));memset(editor,0,sizeof(editor));memset(dest,0,sizeof(dest));memset(stack,0,sizeof(stack));
 READP(popup,0)=PTR(0xc53840);DWORDAT(popup,0x1c8)=0x14;READP(popup,0x1f8)=editor;READP(popup,0x440)=dest;
 DWORDAT(editor,0xc10)=12;DWORDAT(editor,0xc08)=1;
 READP(base,0x1198218)=manager;READP(manager,0x1e8+0xda*8)=popup;
 READP(base,0x1196c10)=stack;DWORDAT(stack,0xa0)=1;READP(stack,0)=popup;
 READP(base,0x15955c0)=device;
 READP(base,0x11c6338)=(void*)0x123;
 READP(base,0xc2aa00)=(void*)PeekMessageA_fake;READP(base,0xc2aa08)=(void*)DispatchMessageA_fake;
 tramp(PTR(0x233530),(void*)orig_capture);tramp(PTR(0x1e6cc0),(void*)orig_editor);tramp(PTR(0x230aa0),(void*)orig_filter);
 assert(capture_popup(popup,NULL,PTR(0x503edd))==0x1234);
}
static void input(unsigned c){WORDAT(device,0x138)=c;editor_update(editor,0,popup);}
static const char *steam_utf8;
static unsigned char get_text(void *u,char *s,uint32_t cap){(void)u;assert(cap==strlen(steam_utf8)+1);memcpy(s,steam_utf8,cap);return 1;}
static uint32_t get_len(void *u){(void)u;return (uint32_t)strlen(steam_utf8)+1;}
static unsigned char show_text(void *u,int mode,int line,const char *label,uint32_t max,const char *existing){
 (void)u;(void)mode;(void)line;(void)label;assert(max==11);assert(strcmp(existing,"Юля")==0);return 1;
}
int main(void){
 /* Guard all-sites mismatch refuses before patching; mid-failure rolls back. */
 setup();
 g_base=0;clear_scope();for(unsigned i=0;i<sizeof(hooks)/sizeof(hooks[0]);i++)memcpy(base+hooks[i].rva,hooks[i].old,hooks[i].n);
 refuse_at=3;assert(!yui_name_init(base));assert(hooks_count==3&&unhooks_count==3&&!g_base);
 hooks_count=0;unhooks_count=0;refuse_at=100;
 base[hooks[6].rva]^=1;assert(!yui_name_init(base)&&hooks_count==0);base[hooks[6].rva]^=1;
 assert(yui_name_init(base)&&hooks_count==7);
 assert(capture_popup(popup,NULL,PTR(0x503edd))==0x1234);
 /* Mock original editor state machine. */
 memcpy(editor,"OLD",4);memcpy(editor+0x400,"OLD",4);DWORDAT(editor,0xc00)=3;DWORDAT(editor,0xc04)=3;editor[0xc0c]=1;
 input(0x042e);assert(DWORDAT(editor,0xc00)==2);input(0x043b);input(0x044f);assert(DWORDAT(editor,0xc00)==6);
 unsigned char d[32];assert(decode_name(editor,d)&&!strcmp((char*)d,"Юля"));
 input(8);assert(DWORDAT(editor,0xc00)==4);input(0x044f);input('A');input(0x0411);input(0x0426);
 assert(DWORDAT(editor,0xc00)==11);input(0x0410);assert(DWORDAT(editor,0xc00)==11);
 assert(decode_name(editor,d)&&!strcmp((char*)d,"ЮляAБЦ"));
 input(0x1b);assert(!strcmp((char*)editor,"OLD")&&DWORDAT(editor,0xc08)==3&&!captured_popup());
 /* Unrelated scope must leave original filters/writes unchanged. */
 DWORDAT(editor,0xc08)=1;capture_popup(popup,NULL,PTR(0x7da3cd));input(0x042e);assert(!strcmp((char*)editor,"OLD"));
 capture_popup(popup,NULL,PTR(0x503ff3));
 queued.hwnd=(HWND)0x123;queued.message=WM_CHAR;queued.wParam=0x042f;MSG m;
 assert(name_peek(&m,0,0,0,1)&&peekW==1);assert(name_dispatch(&m)==0&&WORDAT(device,0x138)==0x042f&&dispW==0&&dispA==0);
 /* Non-character and non-game-window messages are forwarded. */
 queued.message=WM_KEYDOWN;assert(name_peek(&m,0,0,0,1));assert(name_dispatch(&m)==22&&dispW==1);
 queued.message=WM_CHAR;queued.hwnd=(HWND)0x456;assert(name_peek(&m,0,0,0,1));assert(name_dispatch(&m)==22&&dispW==2);
 DWORDAT(stack,0xa0)=2;READP(stack,16)=(void*)0x1234;
 assert(name_peek(&m,0,0,0,1)&&peekA==1);assert(name_dispatch(&m)==11&&dispA==1);
 DWORDAT(stack,0xa0)=1;
 /* Steam mocked API validates buffer-size, aliases, byte-safe truncation. */
 void *vt[24]={0};vt[0xa0/8]=(void*)show_text;vt[0xa8/8]=(void*)get_len;vt[0xb0/8]=(void*)get_text;void *utils=vt;
 encode_name((const unsigned char*)"Юля",strlen("Юля"),popup+0x240);
 assert(steam_show(&utils,0,0,"title",11,(const char*)popup+0x240));
 memset(dest,0xaa,sizeof(dest));steam_utf8="Анастасия";
 assert(steam_get(&utils,(char*)dest,12,popup));assert(dest[12]==0xaa&&dest[15]==0xaa);
 assert(steam_filter(dest,dest+12,popup)==dest+10);assert(decode_name(dest,d)&&!strcmp((char*)d,"Анаст"));
 assert(!captured_popup());
 puts("PASS: mock call-entry/byte guards/rollback, exact scoped activation, Cyrillic append and cancel, bounds, Backspace, unrelated message forwarding, Steam UTF8 input and existing name display");
 return 0;
}
