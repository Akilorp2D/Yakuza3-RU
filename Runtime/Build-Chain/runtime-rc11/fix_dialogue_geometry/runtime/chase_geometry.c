#include <stdint.h>
#include <stddef.h>

extern unsigned char *game_base;
extern int yui_hook_call(unsigned char*,const unsigned char*,const unsigned char*,unsigned,void*);
extern void yui_log(const char*);
typedef void (*Anchor)(void*,int,float*);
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
#define ID(n) (0x60000u+(n))

/*
 * Native scene 6 in pj3_chase.csb. Name background 158 logical px,
 * center x=-84, right edge x=-5. Gauge anchor x=-172 is 9 px left
 * of the name background. The outer panel width is 420, with a left
 * endcap width 36. Both rows always have the same adjusted width.
 * Native width is in logical units before the scene scale.
 */
float chase_delta(float width) {
 if (!(width>=0.0f && width<=640.0f)) return -1.0f;
 // 8 logical px (12 screen px at 1080p) on each side.
 return width>142.0f ? width-142.0f : 0.0f;
}

static int chase_node_ok(void *scene,uint32_t id,uint16_t w,uint16_t h) {
 unsigned char *node=FN(Node,0x344c70)(scene,ID(id)),*d;
 if(!node||!(d=PTR(node,0x10))) return 0;
 return U16(d,8)==id && U16(d,0x14)==w && U16(d,0x16)==h;
}

static float chase_measure(void *wrapper,unsigned char *font,uint32_t id,const char *name) {
 char copy[144]={0};
 unsigned i=0;
 if(!name)return 0.0f;
 for(;i<128&&name[i];++i)copy[i]=name[i];
 if(i==128)return -1.0f;
 if(!i)return 0.0f;
 FN(Setup,0x340880)(wrapper,ID(id),0);
 // Identical font limits to the native draw call at 0x32d3fb/0x32d43a.
 U32(font,0xd84)=0x46e00000u;
 int w=FN(Width,0x471380)(font,copy,0,0,0);
 float sx=F(font,0xd9c);
 if(w<0||w>1500||!(sx>0.25f&&sx<=2.0f))return -1.0f;
 return (float)w*sx;
}

void chase_anchor_hook(void *owner,int side,float *xy) {
 Anchor anchor=FN(Anchor,0x32dd00);
 if(!owner||!xy)return;
 if(side<0||side>1||!U32(owner,0x32c)||!PTR(owner,0)||!PTR(PTR(owner,0),0x110)) {
  anchor(owner,side,xy);return;
 }
 unsigned char *wrapper=PTR(owner,0x38),*font=PTR(game_base,0x11b5f40);
 if(!wrapper||!font) {anchor(owner,side,xy);return;}
 unsigned char *scene=PTR(wrapper,0x10);
 if(!scene){anchor(owner,side,xy);return;}
 static const unsigned short nodes[][3]={{3,420,66},{4,36,66},{5,158,24},{6,158,24},{7,16,16},{8,16,16},{12,208,16},{13,208,16}};
 for(unsigned i=0;i<sizeof(nodes)/sizeof(nodes[0]);i++)
  if(!chase_node_ok(scene,nodes[i][0],nodes[i][1],nodes[i][2])) {anchor(owner,side,xy);return;}

 // Snapshot native font configuration exactly (setup writes d78..dd8).
 // Restore before native gauge query; native name draw configures itself again.
 unsigned char backup[0x68];
 for(unsigned i=0;i<sizeof(backup);i++)backup[i]=font[0xd78+i];
 float w1=chase_measure(wrapper,font,12,(const char*)PTR(owner,0x378));
 float w2=chase_measure(wrapper,font,13,(const char*)PTR(owner,0x380));
 for(unsigned i=0;i<sizeof(backup);i++)font[0xd78+i]=backup[i];

 float d=(w1<0||w2<0)?-1.0f:chase_delta(w1>w2?w1:w2);
 if(d<0)d=0.0f; // invalid input returns to original geometry, not stale offsets
 // Avoid clipping either gauge; expand outer panel and its left cap as a whole.
 // Native node translation offsets are additive; scaling is multiplicative around pivot.
 FN(Vec,0x345ec0)(scene,ID(3),1.0f+d/420.0f,1.0f);
 FN(Vec,0x345fe0)(scene,ID(4),-d,0.0f);
 for(unsigned id=5;id<=6;id++){
  FN(Vec,0x345ec0)(scene,ID(id),1.0f+d/158.0f,1.0f);
  FN(Vec,0x345fe0)(scene,ID(id),-0.5f*d,0.0f);
 }
 for(unsigned id=7;id<=8;id++)FN(Vec,0x345fe0)(scene,ID(id),-d,0.0f);
 for(unsigned id=12;id<=13;id++)FN(Vec,0x345fe0)(scene,ID(id),-0.5f*d,0.0f);
 // Original query evaluates these node transforms and returns the first gauge's
 // precise coordinate. The second gauge call (0x207fb6) reads the same scene.
 anchor(owner,side,xy);
}

int chase_init(unsigned char *base){
 static const unsigned char expected[]={0xe8,0xc6,0x5d,0x12,0x00};
 static const unsigned char second[]={0xe8,0x45,0x5d,0x12,0x00};
 static const struct {unsigned rva;unsigned char bytes[4];} f[]={
  {0x32dd00,{0x48,0x89,0x5c,0x24}},
  {0x340880,{0x4c,0x8b,0xdc,0x49}},
  {0x471380,{0x48,0x83,0xec,0x38}},
  {0x344c70,{0x48,0x8b,0x41,0x30}},
  {0x345ec0,{0x4c,0x8b,0x41,0x30}},
  {0x345fe0,{0x4c,0x8b,0x41,0x30}},
  {0x32d3fb,{0xe8,0x80,0x34,0x01}},
  {0x32d43a,{0xe8,0x41,0x34,0x01}},
  {0x32d411,{0xc7,0x80,0x84,0x0d}},
  {0x32d450,{0xc7,0x80,0x84,0x0d}},
  {0x32dd35,{0xba,0x07,0x00,0x06}},
  {0x32dd42,{0xba,0x08,0x00,0x06}}
 };
 if(!base)return 0;
 for(unsigned i=0;i<5;i++)
  if(base[0x207f35+i]!=expected[i]||base[0x207fb6+i]!=second[i])return 0;
 for(unsigned i=0;i<sizeof(f)/sizeof(f[0]);i++)
  for(unsigned j=0;j<4;j++)if(base[f[i].rva+j]!=f[i].bytes[j])return 0;
 game_base=base;
 if(!yui_hook_call(base+0x207f35,expected,0,0,(void*)chase_anchor_hook)){
  yui_log("Chase: hook blocked; original layout unchanged");return 0;
 }
 yui_log("Chase: adaptive name/gauge geometry initialized; game visual NOT TESTED");
 return 1;
}
