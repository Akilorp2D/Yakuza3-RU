#include <stdint.h>
#include <stddef.h>
typedef void (*Draw)(void *,const unsigned char *,uintptr_t,uintptr_t);
typedef int (*Width)(void *,const unsigned char *,int,int,void*);
extern unsigned char *game_base;
extern unsigned hook_count;
extern int yui_hook_call(unsigned char*,const unsigned char*,const unsigned char*,unsigned,void*);
extern void rollback_to(unsigned);
extern void yui_log(const char*);
#define I(p,o) (*(int*)((unsigned char*)(p)+(o)))
#define F(p,o) (*(float*)((unsigned char*)(p)+(o)))
#define DRAW ((Draw)(game_base+0x471ff0))
#define WIDTH ((Width)(game_base+0x471380))
static const unsigned char warning[]={40,195,137,195,141,32,194,161,195,173,195,174,195,146,195,174,195,141,195,146,32,195,185,195,174,195,146,195,141,194,162,195,134,195,174,195,177,195,190,195,173,41,0};
static int same(const unsigned char *x,const unsigned char *y){
 if(!x||!y)return 0;
 while(*x==*y){if(!*x)return 1;++x;++y;}
 return 0;
}
static void moved(void *font,const unsigned char *s,uintptr_t a,uintptr_t b,int dx,int dy){
 int x=I(font,0xd78),y=I(font,0xd7c);
 I(font,0xd78)=x+dx; I(font,0xd7c)=y+dy;
 DRAW(font,s,a,b);
 I(font,0xd78)=x;I(font,0xd7c)=y;
}
void stat_draw(void *font,const unsigned char *s,uintptr_t a,uintptr_t b){
 // The original format is UTF8 triangle + %3d. Keep the same leading ideographic
 // space used by the unmodified equal-value path; place the triangle after digits.
 if(s && s[0]==0xe2 && s[1]==0x96 && (s[2]==0xb2 || s[2]==0xbc)){
  unsigned n=3,digits=0;while(n<15 && s[n] && (s[n]==' '||(s[n]>='0'&&s[n]<='9')||s[n]=='-')){if(s[n]>='0'&&s[n]<='9')++digits;++n;}
  if(n<15 && s[n]==0 && digits){
   unsigned char out[32]={0xe3,0x80,0x80};unsigned i;
   for(i=3;i<n;++i)out[i]=s[i];
   out[i++]=' ';out[i++]=s[0];out[i++]=s[1];out[i++]=s[2];out[i]=0;
   DRAW(font,out,a,b);return;
  }
 }
 DRAW(font,s,a,b);
}
void mark_draw(void *font,const unsigned char *s,uintptr_t a,uintptr_t b){
 // 32 logical px = 48 px at 1920x1080.
 static const unsigned char yes[]={0xe2,0x97,0x8b,0},no[]={0xc3,0x97,0};
 if(same(s,yes)||same(s,no)){moved(font,s,a,b,32,0);return;}
 DRAW(font,s,a,b);
}
void material_draw(void *font,const unsigned char *s,uintptr_t a,uintptr_t b){
 // Pop-up name column starts about 777 logical px; right inner edge 1172.
 // Keep font height. Condense horizontally only if exact native text width
 // would exceed remaining space after the repositioning.
 int x=I(font,0xd78);float sx=F(font,0xd9c);int dx=36;
 float cap=1170.0f-(float)(x+dx);
 if(s&&x>=700&&x<=850&&sx>0.4f&&sx<=2.0f&&cap>200){
  int w=WIDTH(font,s,0,0,(void*)0);
  if(w>0&&w<1500&&(float)w*sx>cap)F(font,0xd9c)=cap/(float)w;
 }
 moved(font,s,a,b,dx,0);
 F(font,0xd9c)=sx;
}
void warning_draw(void *font,const unsigned char *s,uintptr_t a,uintptr_t b){
 if(same(s,warning)){moved(font,s,a,b,0,25);return;}
 DRAW(font,s,a,b);
}
void page_label(void *font,const unsigned char *s,uintptr_t a,uintptr_t b){moved(font,s,a,b,-31,0);}
void page_number(void *font,const unsigned char *s,uintptr_t a,uintptr_t b){moved(font,s,a,b,15,0);}
struct Patch {unsigned rva;unsigned char orig[5];Draw target;};
// Avoid static absolute function pointer relocation in the appended section:
static const unsigned sites[]={0x7b7b0c,0x7b7c14,0x7b7d72,0x7b7ec5,0x7b8007,0x7b8909,0x7b89e7,0x7d42d0,0x7b79da,0x7b7a1d};
static const unsigned char original[][5]={{0xe8,0xdf,0xa4,0xcb,0xff},{0xe8,0xd7,0xa3,0xcb,0xff},{0xe8,0x79,0xa2,0xcb,0xff},{0xe8,0x26,0xa1,0xcb,0xff},{0xe8,0xe4,0x9f,0xcb,0xff},{0xe8,0xe2,0x96,0xcb,0xff},{0xe8,0x04,0x96,0xcb,0xff},{0xe8,0x1b,0xdd,0xc9,0xff},{0xe8,0x11,0xa6,0xcb,0xff},{0xe8,0xce,0xa5,0xcb,0xff}};
static Draw select_target(unsigned i){if(i<3)return stat_draw;if(i<5)return mark_draw;if(i<7)return material_draw;if(i==7)return warning_draw;if(i==8)return page_label;return page_number;}
int geometry_init(unsigned char *base){
 unsigned i;for(i=0;i<sizeof(sites)/sizeof(sites[0]);++i)for(unsigned j=0;j<5;++j)if(base[sites[i]+j]!=original[i][j]){yui_log("Kamiyama: call site mismatch; geometry unchanged");return 0;}
 if(base[0x471ff0]!=0x4c||base[0x471ff1]!=0x8b||base[0x471380]!=0x48||base[0x471381]!=0x83){yui_log("Kamiyama: renderer mismatch; geometry unchanged");return 0;}
 unsigned start=hook_count;game_base=base;
 for(i=0;i<sizeof(sites)/sizeof(sites[0]);++i)if(!yui_hook_call(base+sites[i],original[i],0,0,(void*)select_target(i))){rollback_to(start);yui_log("Kamiyama: hook blocked; restored all new sites");return 0;}
 yui_log("Kamiyama: 10 geometry sites installed; game screen NOT TESTED");return 1;
}
