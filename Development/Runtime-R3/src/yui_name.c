/*
 * Yakuza 3 Remastered Cyrillic hostess-name input.
 * Exact Steam exe SHA256 8d0ff716...e146bc00b. No disk code/save modifications.
 * Model tests are independent; live Windows execution remains NOT TESTED.
 */
#include <windows.h>
extern void yui_log(const char *line);
#include <stdint.h>
#include <stddef.h>
#include "yui_name_model.h"
extern int yui_hook_branch(unsigned char *, const unsigned char *, unsigned, int,
                           const unsigned char *, unsigned, void *);
extern int yui_unhook_call(unsigned char *);
static unsigned char *g_base;
static PVOID volatile g_popup;
static unsigned char *g_editor;
static unsigned char *g_steam_written;
static unsigned char g_steam_existing[32];
static MSG *g_wide_msg;

/* All game pointers are RVAs, not hardcoded load addresses. */
#define PTR(addr) (g_base + (addr))
#define READP(p,off) (*(unsigned char **)((p)+(off)))
#define WORDAT(p,off) (*(volatile uint16_t *)((p)+(off)))
#define DWORDAT(p,off) (*(uint32_t *)((p)+(off)))

static unsigned char *captured_popup(void) {
    return (unsigned char *)InterlockedCompareExchangePointer(&g_popup, 0, 0);
}
static void clear_scope(void) {
    InterlockedExchangePointer(&g_popup,0);
    g_editor=0;g_steam_written=0;
}
static int popup_matches(unsigned char *p) {
    if(!p||captured_popup()!=p)return 0;
    /* This predicate is called by game popup hooks on the popup's own thread. */
    return READP(p,0)==PTR(0xc53840) &&
           DWORDAT(p,0x1c8)==0x14 &&
           READP(p,0x1f8)==g_editor &&
           g_editor && DWORDAT(g_editor,0xc10)==YUI_NAME_CAP;
}
/* Window message thread: compare pointer identity only; do not dereference the
 * captured popup/editor, so destructor/reuse cannot expose stale object fields.
 * 0x231120 looks up action 0xda as manager+0x1e8+0xda*8. */
static int current_hostess_action(void) {
    unsigned char *p=captured_popup();
    unsigned char *mgr=READP(g_base,0x1198218);
    if(!p)return 0;
    if(!mgr||READP(mgr,0x1e8+0xda*8)!=p){InterlockedCompareExchangePointer(&g_popup,0,p);return 0;}
    /* 0x211600 verifies the top of the popup stack, not merely existence.
     * Bound count to the ten entries reserved by 0x211630 so malformed
     * stack metadata cannot trigger an out-of-range lookup. */
    unsigned char *stack=READP(g_base,0x1196c10);
    if(!stack)return 0;
    uint32_t count=*(volatile uint32_t *)(stack+0xa0);
    return count>0&&count<=10&&READP(stack,(count-1u)*16u)==p;
}
static uintptr_t capture_popup(unsigned char *popup, void *title, void *outer_return) {
    typedef uintptr_t (*Orig)(void *,void *);
    uintptr_t r=((Orig)PTR(0x233530))(popup,title);
    clear_scope();
    if((outer_return==PTR(0x503edd)||outer_return==PTR(0x503ff3)) &&
       popup && READP(popup,0)==PTR(0xc53840) &&
       DWORDAT(popup,0x1c8)==0x14) {
        g_editor=READP(popup,0x1f8);
        if(g_editor){InterlockedExchangePointer(&g_popup,popup);yui_log("Name: hostess popup captured");}
    }
    return r;
}
static void editor_update(unsigned char *ed,void *input,unsigned char *popup) {
    typedef void (*Orig)(void *,void *);
    Orig original=(Orig)PTR(0x1e6cc0);
    if(!popup_matches(popup)||ed!=g_editor||DWORDAT(ed,0xc08)!=1) {
        original(ed,input); return;
    }
    unsigned char *device=READP(g_base,0x15955c0);
    if(!device){original(ed,input);return;}
    uint16_t ch=WORDAT(device,0x138);
    unsigned int n=DWORDAT(ed,0xc00);
    unsigned char b[2];
    if(map_ru(ch)){
        /* Same reset behavior as native editor for a first typed symbol. */
        if(ed[0xc0c]){
            for(unsigned j=0;j<0x400;j++)ed[j]=0;
            DWORDAT(ed,0xc00)=0; ed[0xc0c]=0;n=0;
        }
        if(valid_name(ed,n)&&n+2<=YUI_NAME_MAX&&encode_glyph(ch,b)==2){
            ed[n]=b[0];ed[n+1]=b[1];ed[n+2]=0;
            DWORDAT(ed,0xc00)=n+2;
            yui_log("Name: keyboard Cyrillic glyph accepted");
        }else yui_log("Name: Cyrillic glyph rejected by safe byte limit/state");
        /* Original render/cursor, control handling, and result copies. */
        WORDAT(device,0x138)=0;
    }else if(ch==8&&!ed[0xc0c]&&n&&valid_name(ed,n)){
        size_t prev=previous_glyph(ed,n);
        if(n-prev==2){
            ed[n-1]=0;DWORDAT(ed,0xc00)=n-1;
        }
    }
    original(ed,input);
    if(DWORDAT(ed,0xc08)!=1)clear_scope();
}

/* The game's main window is actually ANSI. During this precise popup only,
 * retrieve queued messages with W APIs. Dispatch all other messages normally
 * with the same API family used for retrieval. Only Cyrillic WM_CHAR to the
 * exact game HWND bypasses lossy ANSI conversion and supplies the same word
 * that the verified original WM_CHAR path (0x4cca07) writes.
 * This preserves input on non-Russian Windows code pages, subject to runtime
 * confirmation that TranslateMessage supplies Unicode via PeekMessageW. */
static BOOL WINAPI name_peek(MSG *msg,HWND wnd,UINT min,UINT max,UINT flags){
    typedef BOOL (WINAPI *Orig)(MSG *,HWND,UINT,UINT,UINT);
    Orig prev=*(Orig*)PTR(0xc2aa00); g_wide_msg=0;
    if(current_hostess_action()){
        BOOL ok=PeekMessageW(msg,wnd,min,max,flags);
        if(ok)g_wide_msg=msg;
        return ok;
    }
    return prev(msg,wnd,min,max,flags);
}
static LRESULT WINAPI name_dispatch(const MSG *msg) {
    typedef LRESULT (WINAPI *Orig)(const MSG *);
    Orig prev=*(Orig*)PTR(0xc2aa08);
    if(msg!=g_wide_msg)return prev(msg);
    g_wide_msg=0;
    HWND game_wnd=*(HWND*)PTR(0x11c6338);
    if(current_hostess_action()&&game_wnd&&msg->hwnd==game_wnd&&msg->message==WM_CHAR&&msg->wParam>=0x80) {
        if(map_ru((unsigned)msg->wParam)){
            unsigned char *device=READP(g_base,0x15955c0);
            if(device){ WORDAT(device,0x138)=(uint16_t)msg->wParam; return 0; }
        }
        /* Reject unsupported Unicode rather than creating question marks. */
        return 0;
    }
    return DispatchMessageW(msg);
}

/* SteamUtils virtual methods, call-site verified. Keep non-hostess flow intact.
 * Steam keyboard retrieves actual UTF-8 before conversion to game's glyph map.
 * Existing mapped names are decoded for display inside the native Steam UI. */
typedef unsigned char (*SteamShow)(void *,int,int,const char *,uint32_t,const char *);
typedef unsigned char (*SteamGet)(void *,char *,uint32_t);
typedef uint32_t (*SteamLen)(void *);
static unsigned char steam_show(void *utils,int mode,int line,const char *label,uint32_t max,const char *existing) {
    SteamShow original=*(SteamShow*)((unsigned char*)*(void**)utils+0xa0);
    unsigned char *p=captured_popup();
    if(p&&existing==(const char*)(p+0x240)&&popup_matches(p)){
        if(decode_name((const unsigned char*)existing,g_steam_existing))
            existing=(const char*)g_steam_existing;
    }
    return original(utils,mode,line,label,max,existing);
}
static unsigned char steam_get(void *utils,char *dest,uint32_t cap,unsigned char *popup) {
    SteamGet original=*(SteamGet*)((unsigned char*)*(void**)utils+0xb0);
    SteamLen length=*(SteamLen*)((unsigned char*)*(void**)utils+0xa8);
    if(!popup_matches(popup)||dest!=(char*)READP(popup,0x440)||cap!=YUI_NAME_CAP)
        return original(utils,dest,cap);
    unsigned char utf8[65]={0},mapped[12]={0};
    uint32_t n=length(utils);
    /* Preserve prior name on unexpected API failure. No writes past field. */
    g_steam_written=(unsigned char*)dest;
    if(n==0||n>64||!original(utils,(char*)utf8,n))return 0;
    size_t m=read_z(utf8,65);
    if(m>64)return 0;
    encode_name(utf8,m,mapped);
    yui_log("Name: Steam input converted and bounded");
    for(unsigned i=0;i<YUI_NAME_CAP;i++)dest[i]=(char)mapped[i];
    return 1;
}
static unsigned char *steam_filter(unsigned char *start,unsigned char *end,unsigned char *popup){
    typedef unsigned char *(*Original)(unsigned char *,unsigned char *);
    if(popup_matches(popup)&&start==g_steam_written&&start==READP(popup,0x440)){
        g_steam_written=0;
        size_t n=read_z(start,YUI_NAME_CAP);
        if(valid_name(start,n)){clear_scope();return start+n;}
        /* A malformed previously stored value cannot be handed back untreated. */
    }
    return ((Original)PTR(0x230aa0))(start,end);
}

typedef struct {
    unsigned rva;
    unsigned n;
    unsigned char old[7];
    unsigned pn;
    unsigned char prefix[5];
    void *handler;
} Hook;
static const Hook hooks[]={
    /* Call within name-prompt creation, forward outer caller return addr from
     * stack: function pushes RDI and reserves 0x20, CALL adds 8 => +0x30. */
    {0x91dbcc,5,{0xe8,0x5f,0x59,0x91,0xff},5,{0x4c,0x8b,0x44,0x24,0x30},(void*)capture_popup},
    /* RBX is the active popup at both call sites; forward it in spare register. */
    {0x232db8,5,{0xe8,0x03,0x3f,0xfb,0xff},3,{0x49,0x89,0xd8},(void*)editor_update},
    {0x4cf4f3,6,{0xff,0x15,0x07,0xb5,0x75,0x00},0,{0},(void*)name_peek},
    {0x4cf50d,6,{0xff,0x15,0xf5,0xb4,0x75,0x00},0,{0},(void*)name_dispatch},
    {0x23299b,7,{0x41,0xff,0x92,0xa0,0x00,0x00,0x00},0,{0},(void*)steam_show},
    {0x23344a,7,{0x41,0xff,0x91,0xb0,0x00,0x00,0x00},3,{0x49,0x89,0xd9},(void*)steam_get},
    {0x23348e,5,{0xe8,0x0d,0xd6,0xff,0xff},3,{0x49,0x89,0xd8},(void*)steam_filter}
};
int yui_name_init(unsigned char *base){
    if(!base||g_base)return 0;
    /* Independent all-sites byte fingerprints. Parent guards exact EXE file. */
    const unsigned count=sizeof(hooks)/sizeof(hooks[0]);
    for(unsigned i=0;i<count;i++)
        for(unsigned j=0;j<hooks[i].n;j++)
            if(base[hooks[i].rva+j]!=hooks[i].old[j])return 0;
    g_base=base;clear_scope();
    unsigned done=0;
    for(;done<count;done++){
        const Hook *h=&hooks[done];
        if(!yui_hook_branch(base+h->rva,h->old,h->n,0,h->prefix,h->pn,h->handler))break;
    }
    if(done==count)return 1;
    int restored=1;
    while(done){--done;if(!yui_unhook_call(base+hooks[done].rva))restored=0;}
    /* Keep relocations valid if parent must finish rollback/fatal handling. */
    if(restored)g_base=0;
    return 0;
}
