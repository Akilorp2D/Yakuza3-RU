#include <stdint.h>
#include <stddef.h>
typedef void (*Draw)(void *,const unsigned char*,const unsigned char*,uintptr_t);
typedef int (*Width)(void*,const unsigned char*,int,int,void*);
extern unsigned char *game_base;
extern int yui_hook_call(unsigned char*,const unsigned char*,const unsigned char*,unsigned,void*);
extern void yui_log(const char*);
extern void footer_relay(void) __attribute__((visibility("hidden")));
#define I(p,o) (*(int*)((unsigned char*)(p)+(o)))
#define Q(p,o) (*(uintptr_t*)((unsigned char*)(p)+(o)))
#define F(p,o) (*(float*)((unsigned char*)(p)+(o)))
#define DRAW ((Draw)(game_base+0x471ff0))
#define WIDTH ((Width)(game_base+0x471380))
/* Exact native CActionAddress display call 2cdb99; RBX is the address
 * object, +1b8 toggles the pause-menu CSB vs world address CSB.
 * The current inventory screenshot yields the earliest observed key
 * at x=609 logical. Keep 23 logical pixels including shadow margin.
 * Alignment flag 4=right, 2=center, otherwise left.
 * Never mutate the source text, vertical scale, or other draw calls. */
static inline float cap_for(int x,int flags){
 const float left=282.0f,right=586.0f;
 if(flags&4)return x<=right?x-left:0.0f;
 if(flags&2){float a=x-left,b=right-x;return 2.0f*(a<b?a:b);}
 return right-x;
}
#ifdef FOOTER_TEST
extern Draw mock_draw;
extern Width mock_width;
#undef DRAW
#undef WIDTH
#define DRAW mock_draw
#define WIDTH mock_width
#endif
void footer_draw(void *font,const unsigned char*fmt,const unsigned char*text,void *address){
 /* The original call always uses %s and a native 112-byte address buffer. */
 float old=F(font,0xd9c);
 int x=I(font,0xd78),y=I(font,0xd7c),flags=I(font,0xd80);
 if(address && Q(address,0)==(uintptr_t)(game_base+0xc65c00) && I(address,0x1b8)!=0 &&
    fmt==game_base+0xc4dc5c && text==(unsigned char*)address+0x230 &&
    x>=240 && x<=586 && y>=620 && y<=680 && old>=0.4f && old<=2.0f &&
    !(flags&0x40) && *text){
    float cap=cap_for(x,flags);
    if(cap>=100.0f){
       int w=WIDTH(font,text,0,0,(void*)0);
       if(w>0 && w<4096 && (float)w*old>cap)
          F(font,0xd9c)=cap/(float)w;
    }
 }
 DRAW(font,fmt,text,0);
 F(font,0xd9c)=old;
}
#ifndef FOOTER_TEST
int footer_init(unsigned char *base){
 static const unsigned char expected[]={0xe8,0x52,0x44,0x1a,0x00};
 for(unsigned i=0;i<5;i++)if(base[0x2cdb99+i]!=expected[i]){
   yui_log("Pause address: call mismatch; unchanged");return 0;
 }
 if(base[0x471380]!=0x48||base[0x471381]!=0x83||base[0x471ff0]!=0x4c||base[0x471ff1]!=0x8b||
    base[0xc4dc5c]!=0x25||base[0xc4dc5d]!=0x73||base[0xc4dc5e]!=0){
   yui_log("Pause address: renderer mismatch; unchanged");return 0;
 }
 if(!yui_hook_call(base+0x2cdb99,expected,0,0,(void*)footer_relay)){
   yui_log("Pause address: hook blocked; unchanged");return 0;
 }
 yui_log("Pause address: guarded adaptive footer width installed; render NOT TESTED");return 1;
}
#endif
