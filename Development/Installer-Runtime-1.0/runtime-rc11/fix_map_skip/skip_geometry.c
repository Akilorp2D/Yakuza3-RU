#include <stdint.h>
#include <stddef.h>
extern unsigned char *game_base;
extern unsigned hook_count;
extern int yui_hook_call(unsigned char*,const unsigned char*,const unsigned char*,unsigned,void*);
extern void rollback_to(unsigned);
extern void yui_log(const char*);
typedef void (*Select)(void*,int);
typedef void (*Position)(void*,float,float,uint32_t);
typedef void (*Size)(void*,float,float);
#define FN(type,rva) ((type)(game_base+(rva)))
#define PTR(p,n) (*(unsigned char **)((unsigned char*)(p)+(n)))
#define U16(p,n) (*(uint16_t*)((unsigned char*)(p)+(n)))
#define U32(p,n) (*(uint32_t*)((unsigned char*)(p)+(n)))
#define F(p,n) (*(float*)((unsigned char*)(p)+(n)))
// Original exact geometry: label right edge x1172, texture 128x64, glyphs x68..124;
// key right edge x1108. New texture 256x64, all glyphs end x<=252, start >=98.
// Move key right edge to x1004 to create >=10px logical gap before the label.
static int skip_layout(void*key,void*label,float y){
 if(!key||!label||PTR(key,0)!=game_base+0xc4e4e8||PTR(label,0)!=game_base+0xc4e4e8)return 0;
 if(U32(label,0x64)!=47||U32(label,0x68)!=0||U16(label,0x1c)!=0x2000||U16(key,0x1c)!=0x2000)return 0;
 if(F(label,0x14)!=1172.0f||F(label,0x18)!=y||F(key,0x14)!=1108.0f||F(key,0x18)!=y||F(label,0x30)!=128.0f||F(label,0x34)!=64.0f)return 0;
 FN(Size,0x880310)(label,256.0f,64.0f);
 FN(Position,0x880290)(key,1004.0f,y,0x2000);
 return 1;
}
void skip_camera(void *key,int which,void*owner){
 FN(Select,0x8808f0)(key,which);
 if(which==15&&owner&&PTR(owner,0)==game_base+0xc4f140&&PTR(owner,0x1b8)==key)
  skip_layout(key,PTR(owner,0x1b0),666.0f);
}
void skip_cinematic(void *key,int which,void*owner){
 FN(Select,0x8808f0)(key,which);
 if(which==15&&owner&&PTR(owner,0x600)==key)
  skip_layout(key,PTR(owner,0x5f8),698.0f);
}
int skip_init(unsigned char *base){
 // Caller must hash the exact translated sprite_en.par before enabling these hooks.
 static const unsigned char e1[]={0xe8,0x1c,0x0e,0x68,0x00};
 static const unsigned char e2[]={0xe8,0xe6,0xea,0x3e,0x00};
 static const unsigned char p1[]={0x49,0x89,0xf8}; // mov r8,rdi
 static const unsigned char p2[]={0x49,0x89,0xd8}; // mov r8,rbx
 static const struct {unsigned rva;unsigned char bytes[4];} f[]={
 {0x8808f0,{0x48,0x89,0x5c,0x24}},{0x880290,{0xc5,0xfa,0x11,0x49}},{0x880310,{0x83,0x79,0x74,0x00}}};
 if(!base)return 0;
 for(unsigned i=0;i<5;i++)if(base[0x1ffacf+i]!=e1[i]||base[0x491e05+i]!=e2[i])return 0;
 for(unsigned i=0;i<sizeof(f)/sizeof(f[0]);i++)for(unsigned j=0;j<4;j++)if(base[f[i].rva+j]!=f[i].bytes[j])return 0;
 game_base=base;unsigned st=hook_count;
 if(!yui_hook_call(base+0x1ffacf,e1,p1,sizeof(p1),(void*)skip_camera)||!yui_hook_call(base+0x491e05,e2,p2,sizeof(p2),(void*)skip_cinematic)){
  rollback_to(st);yui_log("Skip: hook blocked, original layout preserved");return 0;
 }
 yui_log("Skip: two native label positions initialized; real screen NOT TESTED");return 1;
}
