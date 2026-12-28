#include <stdint.h>
#include <stddef.h>
extern unsigned char *game_base;
extern int yui_hook_call(unsigned char*,const unsigned char*,const unsigned char*,unsigned,void*);
extern void yui_log(const char*);
typedef void (*Setup)(void*,uint32_t,int);
typedef int (*Width)(void*,const char*,int,int,void*);
typedef void* (*Node)(void*,uint32_t);
typedef void (*Vec)(void*,uint32_t,float,float);
typedef void (*Eval)(void*);
#define FN(type,rva) ((type)(game_base+(rva)))
#define PTR(p,n) (*(unsigned char **)((unsigned char*)(p)+(n)))
#define U16(p,n) (*(uint16_t*)((unsigned char*)(p)+(n)))
#define U32(p,n) (*(uint32_t*)((unsigned char*)(p)+(n)))
#define F(p,n) (*(float*)((unsigned char*)(p)+(n)))
float map_delta(int width,float sx){
 // The backdrop center is 300 logical px, text begins one px left of
 // its leading edge; hold a 14px padding before the 90px fade cap.
 if(width<0||width>980||!(sx>0.25f&&sx<=2.0f))return 0;
 float scaled=(float)width*sx;
 if(scaled>880)return 0; // keep the right cap inside 1280 logical display
 return scaled>286.0f ? scaled-286.0f : 0.0f;
}
static int node_ok(void*scene,uint32_t id,uint16_t w,uint16_t h){
 unsigned char *node=FN(Node,0x344c70)(scene,id),*d;
 if(!node||!(d=PTR(node,0x10)))return 0;
 return U16(d,8)==id && U16(d,0x14)==w && U16(d,0x16)==h;
}
void map_hook(void *wrapper,uint32_t id,int option,void*owner){
 Setup setup=FN(Setup,0x340880);
 setup(wrapper,id,option); // original call; same exact native state
 if(!wrapper||!owner||id!=7||option||PTR(owner,0)!=game_base+0xc65c00)return;
 unsigned char *scene=PTR(wrapper,0x10),*font=PTR(game_base,0x11b5f40);
 if(!scene||!font) return;
 if(!node_ok(scene,5,300,44)||!node_ok(scene,6,90,44)||!node_ok(scene,7,208,16))return;
 const char *name=(const char*)owner+0x230;
 char copy[112]={0}; unsigned i=0;
 for(;i<96&&name[i];++i)copy[i]=name[i];
 if(i==96)return;
 // Draw path sets the same limit after the setup before submitting text.
 U32(font,0xd84)=0x46800000u;
 int width=i?FN(Width,0x471380)(font,copy,0,0,0):0;
 float delta=map_delta(width,F(font,0xd9c));
 FN(Vec,0x345ec0)(scene,5,1.0f+delta/300.0f,1.0f);
 FN(Vec,0x345fe0)(scene,6,delta,0.0f);
 FN(Eval,0x3454f0)(scene);
 setup(wrapper,id,option); // restore font state for original draw
}
int map_init(unsigned char *base){
 static const unsigned char expected[]={0xe8,0x27,0x2d,0x07,0x00};
 static const unsigned char prefix[]={0x49,0x89,0xd9}; // mov r9,rbx; owner from exact call site
 static const struct {unsigned rva;unsigned char bytes[4];} f[]={
 {0x340880,{0x4c,0x8b,0xdc,0x49}}, {0x471380,{0x48,0x83,0xec,0x38}},
 {0x344c70,{0x48,0x8b,0x41,0x30}}, {0x345ec0,{0x4c,0x8b,0x41,0x30}},
 {0x345fe0,{0x4c,0x8b,0x41,0x30}}, {0x3454f0,{0x48,0x8b,0xc4,0x53}}};
 if(!base)return 0;
 for(unsigned i=0;i<5;i++)if(base[0x2cdb54+i]!=expected[i])return 0;
 for(unsigned i=0;i<sizeof(f)/sizeof(f[0]);i++)for(unsigned j=0;j<4;j++)if(base[f[i].rva+j]!=f[i].bytes[j])return 0;
 game_base=base;
 if(!yui_hook_call(base+0x2cdb54,expected,prefix,sizeof(prefix),(void*)map_hook)){yui_log("Map: hook blocked; original layout unchanged");return 0;}
 yui_log("Map: native text width backdrop hook initialized; game visual NOT TESTED");return 1;
}
