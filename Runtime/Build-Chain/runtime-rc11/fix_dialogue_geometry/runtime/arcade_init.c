/* Boxcelios dedicated glyph atlas: exact member SHA gate, original EXE SHA gate
   precedes this init. All format writes are memory-only and transactional. */
#include <stdint.h>
#include <stddef.h>
#include "arcade_quad_original.h"
extern unsigned char *game_base;
extern unsigned hook_count;
extern int verify_par_member(const char*,const char*,const unsigned char*,unsigned);
extern int yui_hook_branch(unsigned char*,const unsigned char*,unsigned,int,const unsigned char*,unsigned,void*);
extern int yui_hook_call(unsigned char*,const unsigned char*,const unsigned char*,unsigned,void*);
extern void rollback_to(unsigned);
extern void yui_log(const char*);
extern int (*yui_VirtualProtect)(void*,size_t,unsigned,unsigned*);
extern void *GetCurrentProcess(void);
extern int TerminateProcess(void*,unsigned);
extern void arcade_dispatch(void) __attribute__((visibility("hidden")));
static const unsigned char atlas_sha[32]={0xf4,0x73,0xc0,0x6e,0x5e,0xaa,0xb1,0x71,0x87,0x78,0xb6,0x12,0xc5,0x7c,0x8c,0x71,0x55,0x1e,0x25,0xe8,0x01,0x34,0x49,0xa5,0x3a,0x1d,0x44,0x2b,0x25,0x92,0xc9,0x23};
static const unsigned char expected[]={0x44,0x8d,0x40,0xd0,0x41,0x83,0xf8,0x09,0x0f,0x87,0xa7,0x00,0x00,0x00};
static const struct {unsigned rva,n;unsigned char before[24],after[24];} format[]={
 {0xd35788,24,{0x54,0x49,0x4d,0x45,0x3a,0x25,0x64,0x78,0x4c,0x45,0x56,0x45,0x4c,0x3a,0x25,0x64,0x20,0x3a,0x25,0x64,0,0,0,0},{0x80,0x81,0x82,0x83,0x84,0x3a,0x25,0x64,0x78,0x85,0x81,0x86,0x80,0x82,0x87,0x88,0x3a,0x25,0x64,0x20,0x3a,0x25,0x64,0}},
 {0xd35dc8,12,{0x4c,0x65,0x76,0x65,0x6c,0x20,0x25,0x64,0,0,0,0},{0x85,0x81,0x86,0x80,0x82,0x87,0x88,0x20,0x25,0x64,0,0}},
 {0xd360c0,8,{0x52,0x45,0x53,0x55,0x4c,0x54,0,0},{0x89,0x8a,0x86,0x8b,0x89,0,0,0}}
};
static const unsigned pages[]={0xd35000,0xd36000};
static int same(const unsigned char*a,const unsigned char*b,unsigned n){for(unsigned i=0;i<n;++i)if(a[i]!=b[i])return 0;return 1;}
/* Original row lookup returns a pointer to a caller-owned pointer cell. At
   exactly six Boxcelios sites substitute only the expected localized row's
   native-atlas byte stream. The ordinary UTF-8 menu remains untouched. The
   game's own strlen-based timer and result layouts now see glyph counts. */
static const unsigned calls[]={0x7505fa,0x750ab0,0x75b00e,0x75b0c7,0x75a1e2,0x75a23b,0x75afd0};
static const unsigned char call_before[][5]={{0xe8,0x01,0x42,0x06,0x00},{0xe8,0x4b,0x3d,0x06,0x00},{0xe8,0xed,0x97,0x05,0x00},{0xe8,0x34,0x97,0x05,0x00},{0xe8,0x19,0xa6,0x05,0x00},{0xe8,0xc0,0xa5,0x05,0x00},{0xe8,0xcb,0x21,0xff,0xff}};
static const unsigned char fn_before[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57};
static const unsigned char rank_key[8]="rank";
static const unsigned char level_before[]={0xc3,0xa8,0xc2,0xa2,0xc3,0xbe,0xc3,0xad,0xc3,0x8d,0xc3,0x85,0xc3,0x83,0},level_after[]={0x85,0x81,0x86,0x80,0x82,0x87,0x88,0};
static const unsigned char score_before[]={0xc3,0xa0,0xc3,0x84,0xc3,0xbc,0xc3,0x92,0},score_after[]={0x8d,0x8e,0x8f,0x8a,0};
static const unsigned char time_before[]={0xc3,0xaa,0xc3,0xbd,0xc3,0x92,0xc3,0xae,0xc3,0xb1,0xc3,0xbe,0xc3,0xbd,0xc3,0x83,0x20,0xc3,0xad,0xc2,0xa2,0xc3,0x8d,0xc3,0xb9,0xc3,0x8d,0xc3,0x85,0xc3,0x86,0},time_after[]={0x86,0x8d,0x8a,0x8c,0x90,0x86,0x8d,0x88,0x20,0x80,0x81,0x82,0x83,0x82,0x87,0x89,0};
typedef const unsigned char **(*Lookup)(const unsigned char **,unsigned,unsigned);
typedef int (*Draw)(const unsigned char *,const void *,unsigned,float,float);
const unsigned char **arcade_lookup(const unsigned char **out,unsigned tab,unsigned row){
 Lookup lookup=(Lookup)(game_base+0x7b4800);
 const unsigned char **ret=lookup(out,tab,row);
 if(out&&ret==out&&tab==2&&*out){
  if(row==410&&same(*out,level_before,sizeof(level_before)))*out=level_after;
  else if(row==411&&same(*out,score_before,sizeof(score_before)))*out=score_after;
  else if(row==412&&same(*out,time_before,sizeof(time_before)))*out=time_after;
 }
 return ret;
}
int arcade_rank_draw(const unsigned char *str,const void *pos,unsigned color,float advance,float height){
 Draw draw=(Draw)(game_base+0x74d1a0);unsigned char out[16];unsigned i=0;
 if(str){
  while(i<10&&str[i]>='0'&&str[i]<='9'){out[i]=str[i];++i;}
  if(i&&str[i]=='-'&&str[i+1]==0xc3&&str[i+2]==0x8d&&str[i+3]==0){
   out[i++]=0x91;out[i++]='e';out[i]=0;return draw(out,pos,color,advance,height);
  }
 }
 return draw(str,pos,color,advance,height);
}
static void fatal(void){yui_log("Boxcelios: rollback incomplete; refusing to run inconsistent runtime");TerminateProcess(GetCurrentProcess(),0x59414916);__builtin_trap();}
static void put_formats(unsigned char*base,int after){
 for(unsigned i=0;i<sizeof(format)/sizeof(format[0]);++i)for(unsigned j=0;j<format[i].n;++j)
  base[format[i].rva+j]=after?format[i].after[j]:format[i].before[j];
}
int arcade_init(unsigned char*base){
 if(!base||!same(base+0x74d2c9,expected,sizeof(expected))||!same(base+0x74d4f6,quad_original,sizeof(quad_original))){yui_log("Boxcelios: renderer mismatch; unchanged");return 0;}
 for(unsigned i=0;i<sizeof(format)/sizeof(format[0]);++i)if(!same(base+format[i].rva,format[i].before,format[i].n)){yui_log("Boxcelios: format mismatch; unchanged");return 0;}
 if(!same(base+0xd360c8,rank_key,sizeof(rank_key))||!same(base+0x74d1a0,fn_before,sizeof(fn_before))||!same(base+0x7b4800,fn_before,sizeof(fn_before))){yui_log("Boxcelios: result formatter mismatch; unchanged");return 0;}
 for(unsigned i=0;i<sizeof(calls)/sizeof(calls[0]);++i)if(!same(base+calls[i],call_before[i],5)){yui_log("Boxcelios: result call mismatch; unchanged");return 0;}
 if(!verify_par_member("data\\2d\\picture_en.par","2d_yk_mg_shoot_text.dds",atlas_sha,131200)){
  yui_log("Boxcelios: exact Cyrillic atlas SHA mismatch; blocked");return 0;
 }
 game_base=base;unsigned st=hook_count;
 if(!yui_hook_branch(base+0x74d2c9,expected,sizeof(expected),1,0,0,(void*)arcade_dispatch)){
  rollback_to(st);yui_log("Boxcelios: glyph hook blocked; untouched");return 0;
 }
 for(unsigned i=0;i<sizeof(calls)/sizeof(calls[0]);++i){
  void *fn=i<6?(void*)arcade_lookup:(void*)arcade_rank_draw;
  if(!yui_hook_call(base+calls[i],call_before[i],0,0,fn)){rollback_to(st);yui_log("Boxcelios: result call hook blocked; restored");return 0;}
 }
 unsigned old[2],tmp=0,i=0;
 for(;i<2;++i)if(!yui_VirtualProtect(base+pages[i],4096,4,&old[i]))break;
 if(i!=2){
  while(i){--i;if(!yui_VirtualProtect(base+pages[i],4096,old[i],&tmp))fatal();}
  rollback_to(st);yui_log("Boxcelios: data protection blocked; restored");return 0;
 }
 put_formats(base,1);
 int ok=1;
 for(i=0;i<2;++i)if(!yui_VirtualProtect(base+pages[i],4096,old[i],&tmp))ok=0;
 if(!ok){
  for(i=0;i<2;++i)if(!yui_VirtualProtect(base+pages[i],4096,4,&tmp))fatal();
  put_formats(base,0);
  for(i=0;i<2;++i)if(!yui_VirtualProtect(base+pages[i],4096,old[i],&tmp))fatal();
  rollback_to(st);yui_log("Boxcelios: format protection failed; reverted");return 0;
 }
 yui_log("Boxcelios: native atlas glyphs, three HUD formats, rank and six label lookups initialized; game display NOT TESTED");return 1;
}
