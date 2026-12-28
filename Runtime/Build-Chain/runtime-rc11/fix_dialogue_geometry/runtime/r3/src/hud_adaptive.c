#include "yui_common.h"
#include <string.h>
static unsigned char *g;
typedef void (*setup_t)(void*,uint32_t,int);
typedef int (*width_t)(void*,const char*,int,int,void*);
typedef void *(*node_t)(void*,uint32_t);
typedef void (*vec_t)(void*,uint32_t,float,float);
typedef void (*eval_t)(void*);
#define FN(type,rva) ((type)(g+(rva)))
#define PTR(p,n) (*(unsigned char **)((unsigned char*)(p)+(n)))
#define U16(p,n) (*(uint16_t*)((unsigned char*)(p)+(n)))
#define U32(p,n) (*(uint32_t*)((unsigned char*)(p)+(n)))
#define ID(n) (0x20000u+(n))
float yui_hud_delta(int width) { if(width<0 || width>880) return -1.0f; return width>280 ? (float)(width-280):0.0f; }
static int node_ok(void *scene,unsigned id,unsigned w,unsigned h){ unsigned char *n=FN(node_t,0x344c70)(scene,ID(id)); if(!n)return 0; unsigned char *d=PTR(n,0x10); return d && U16(d,8)==id && U16(d,0x14)==w && U16(d,0x16)==h; }
static void hud_hook(void *wrapper,uint32_t id,int option,void *item){
  setup_t setup=FN(setup_t,0x340880);
  setup(wrapper,id,option); // preserve original call unconditionally
  if(!wrapper||!item||id!=ID(16)||option||PTR(item,0)!=g+0xc56680)return;
  void *scene=PTR(wrapper,0x10); unsigned char *font=PTR(g,0x11b5f40); if(!scene||!font)return;
  static const unsigned short nodes[][3]={{2,300,40},{4,72,32},{12,14,18},{13,14,18},{14,14,18},{15,28,18},{16,208,16}};
  static int warned, observed, last_width=-1;
  for(unsigned i=0;i<sizeof(nodes)/sizeof(nodes[0]);i++)if(!node_ok(scene,nodes[i][0],nodes[i][1],nodes[i][2])){if(!warned){warned=1;yui_log("HUD: scene descriptor mismatch; no geometry changed");}return;}
  const char *raw=(const char*)item+0x1c0; char name[288]={0}; unsigned i=0; for(;i<256 && raw[i];i++)name[i]=raw[i]; if(i==256)return;
  U32(font,0xd84)=0x47300000u; // same as game's next instruction; no new wrapping behavior
  int width=i?FN(width_t,0x471380)(font,name,0,0,0):0;
  float delta=yui_hud_delta(width); if(delta<0){delta=0.0f;if(!warned){warned=1;yui_log("HUD: width outside validated range; original layout restored");}}
  FN(vec_t,0x345ec0)(scene,ID(2),1.0f+delta/300.0f,1.0f);
  static const unsigned shift[]={4,12,13,14,15};
  for(unsigned k=0;k<sizeof(shift)/sizeof(shift[0]);k++)FN(vec_t,0x345fe0)(scene,ID(shift[k]),delta,0.0f);
  FN(eval_t,0x3454f0)(scene);
  setup(wrapper,id,option); // re-establish original font state for downstream text draw
  if(last_width!=width && observed<200){char line[96];wsprintfA(line,"HUD: observed width=%d, delta=%d",width,(int)delta);yui_log(line);last_width=width;++observed;}
}
int yui_hud_init(unsigned char *base){
 static const unsigned char expected[]={0xe8,0x84,0x24,0x0f,0x00};
 static const unsigned char prefix[]={0x49,0x89,0xf9};
 const struct {unsigned rva;unsigned char bytes[4];} f[]={ {0x340880,{0x4c,0x8b,0xdc,0x49}}, {0x471380,{0x48,0x83,0xec,0x38}}, {0x344c70,{0x48,0x8b,0x41,0x30}}, {0x345ec0,{0x4c,0x8b,0x41,0x30}}, {0x345fe0,{0x4c,0x8b,0x41,0x30}}, {0x3454f0,{0x48,0x8b,0xc4,0x53}}};
 if(!base || memcmp(base+0x24e3f7,expected,5))return 0;
 for(unsigned i=0;i<sizeof(f)/sizeof(f[0]);i++)if(memcmp(base+f[i].rva,f[i].bytes,4))return 0;
 g=base; return yui_hook_call(base+0x24e3f7,expected,prefix,sizeof(prefix),(void*)hud_hook);
}
