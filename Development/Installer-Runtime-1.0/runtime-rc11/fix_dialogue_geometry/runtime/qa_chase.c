#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include <string.h>
#include <math.h>
#include <sys/mman.h>
#define MS __attribute__((ms_abi))
unsigned char *game_base;
#define TEST 1
/* Include production implementation and attach native Win64 ABI to
 * function pointer aliases via a compile step below. */
extern MS void chase_anchor_hook(void*,int,float*);
extern MS float chase_delta(float);
extern MS int chase_init(unsigned char*);
static unsigned char owner[0x400],display[0x128],wrapper[0x30],scene[0x50],font[0x1000];
static unsigned char node[14][0x20],desc[14][0x30];
static unsigned char backup[0x68];
static float scale[14],shift[14];
static int checks,setcalls,widths,anchcalls,hk,blocked;
static int w1,w2;
static float sx=1.0;
#define PTR(p,n) (*(unsigned char **)((unsigned char*)(p)+(n)))
#define U16(p,n) (*(uint16_t*)((unsigned char*)(p)+(n)))
#define U32(p,n) (*(uint32_t*)((unsigned char*)(p)+(n)))
#define F(p,n) (*(float*)((unsigned char*)(p)+(n)))
#define CHECK(x) do{assert(x);checks++;}while(0)
static const char name1[]="Kiryu",name2[]="Long chase participant";
static const unsigned offs[]={0x32dd00,0x340880,0x471380,0x344c70,0x345ec0,0x345fe0,0x32d3fb,0x32d43a,0x32d411,0x32d450,0x32dd35,0x32dd42};
static const unsigned char expected[][4]={{0x48,0x89,0x5c,0x24},{0x4c,0x8b,0xdc,0x49},{0x48,0x83,0xec,0x38},{0x48,0x8b,0x41,0x30},{0x4c,0x8b,0x41,0x30},{0x4c,0x8b,0x41,0x30},{0xe8,0x80,0x34,0x01},{0xe8,0x41,0x34,0x01},{0xc7,0x80,0x84,0x0d},{0xc7,0x80,0x84,0x0d},{0xba,0x07,0x00,0x06},{0xba,0x08,0x00,0x06}};
MS void yui_log(const char*s){(void)s;}
MS int yui_hook_call(unsigned char*p,const unsigned char*e,const unsigned char*pr,unsigned n,void*t){
 CHECK(p==game_base+0x207f35&&memcmp(p,e,5)==0&&!pr&&!n&&t==(void*)chase_anchor_hook);++hk;return !blocked;
}
static MS void mock_anchor(void*o,int side,float*xy){
 CHECK(o==owner&&xy);CHECK(!memcmp(font+0xd78,backup,sizeof(backup)));
 ++anchcalls;if(side==0||side==1){xy[0]=1020+shift[7+side];xy[1]=side?651:620;}
}
static MS void mock_setup(void*w,uint32_t id,int option){
 CHECK(w==wrapper&&(id==0x6000c||id==0x6000d)&&option==0);setcalls++;
 memset(font+0xd78,0x55,0x68);F(font,0xd9c)=sx;
}
static MS int mock_width(void*f,const char*s,int a,int b,void*c){
 CHECK(f==font&&a==0&&b==0&&c==NULL&&U32(font,0xd84)==0x46e00000u);++widths;
 return !strcmp(s,name1)?w1:w2;
}
static MS void*mock_node(void*s,uint32_t id){
 CHECK(s==scene);return id>=0x60003&&id<=0x6000d?node[id&0xff]:NULL;
}
static MS void mock_scale(void*s,uint32_t id,float x,float y){
 CHECK(s==scene&&(id==0x60003||id==0x60005||id==0x60006)&&y==1.0f);
 scale[id&0xff]=x;
}
static MS void mock_shift(void*s,uint32_t id,float x,float y){
 CHECK(s==scene&&(id==0x60004||id==0x60005||id==0x60006||id==0x60007||id==0x60008||id==0x6000c||id==0x6000d)&&y==0.0f);
 shift[id&0xff]=x;
}
static void tramp(unsigned off,void*target){
 unsigned char*p=game_base+off;p[0]=0x48;p[1]=0xb8;memcpy(p+2,&target,8);p[10]=0xff;p[11]=0xe0;
}
static int closef(float a,float b){return fabsf(a-b)<0.001f;}
static void geometry(float d,float w){
 CHECK(closef(scale[3],1+d/420.0f)&&closef(shift[4],-d));
 for(int i=5;i<=6;i++)CHECK(closef(scale[i],1+d/158.0f)&&closef(shift[i],-d/2));
 for(int i=7;i<=8;i++)CHECK(closef(shift[i],-d));
 for(int i=12;i<=13;i++)CHECK(closef(shift[i],-d/2));
 float center=1108-d/2, half=79+d/2;
 CHECK(closef(center+half,1187)&&closef(center-half,1029-d));
 CHECK(closef(center-half-(1020-d),9));
 CHECK(736-d>=0); /* outer fade remains on screen */
 if(w>=0) CHECK(center-w/2>=center-half+7.999f&&center+w/2<=center+half-7.999f);
}
int main(void){
 game_base=mmap(0,0x1200000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(game_base!=MAP_FAILED);
 memcpy(game_base+0x207f35,"\xe8\xc6\x5d\x12\x00",5);
 memcpy(game_base+0x207fb6,"\xe8\x45\x5d\x12\x00",5);
 for(unsigned i=0;i<sizeof(offs)/sizeof(offs[0]);i++)memcpy(game_base+offs[i],expected[i],4);
 CHECK(chase_init(game_base)==1&&hk==1);
 blocked=1;CHECK(chase_init(game_base)==0&&hk==2);blocked=0;
 for(unsigned i=0;i<sizeof(offs)/sizeof(offs[0]);i++){game_base[offs[i]]^=1;CHECK(!chase_init(game_base)&&hk==2);game_base[offs[i]]^=1;}
 for(unsigned i=0;i<5;i++){game_base[0x207f35+i]^=1;CHECK(!chase_init(game_base)&&hk==2);game_base[0x207f35+i]^=1;}
 for(unsigned i=0;i<5;i++){game_base[0x207fb6+i]^=1;CHECK(!chase_init(game_base)&&hk==2);game_base[0x207fb6+i]^=1;}
 CHECK(!chase_init(NULL)&&hk==2);
 void*fn[]={mock_anchor,mock_setup,mock_width,mock_node,mock_scale,mock_shift};
 for(unsigned i=0;i<6;i++)tramp(offs[i],fn[i]);
 PTR(owner,0)=display;PTR(display,0x110)=scene;PTR(owner,0x38)=wrapper;PTR(wrapper,0x10)=scene;
 PTR(owner,0x378)=(unsigned char*)name1;PTR(owner,0x380)=(unsigned char*)name2;
 PTR(game_base,0x11b5f40)=font;U32(owner,0x32c)=1;
 unsigned wh[][3]={{3,420,66},{4,36,66},{5,158,24},{6,158,24},{7,16,16},{8,16,16},{12,208,16},{13,208,16}};
 for(int i=0;i<8;i++){int id=wh[i][0];PTR(node[id],0x10)=desc[id];U16(desc[id],8)=id;U16(desc[id],0x14)=wh[i][1];U16(desc[id],0x16)=wh[i][2];}
 for(int i=0;i<0x68;i++)font[0xd78+i]=backup[i]=(unsigned char)(i*17+23);
 float xy[2]={0};
 w1=72;w2=260;chase_anchor_hook(owner,0,xy);geometry(118,260);CHECK(closef(xy[0],902)&&xy[1]==620&&widths==2&&setcalls==2&&anchcalls==1);
 // Native second query inherits transforms, preserving the gap in either chase direction.
 mock_anchor(owner,1,xy);CHECK(closef(xy[0],902)&&xy[1]==651);
 w2=110;chase_anchor_hook(owner,1,xy);geometry(0,110);CHECK(closef(xy[0],1020));
 w1=310;w2=90;chase_anchor_hook(owner,1,xy);geometry(168,310);
 sx=.75f;w1=200;w2=400;chase_anchor_hook(owner,0,xy);geometry(158,300);
 sx=1;w1=0;w2=640;chase_anchor_hook(owner,0,xy);geometry(498,640);
 w2=641;chase_anchor_hook(owner,0,xy);geometry(0,-1);
 w2=-1;chase_anchor_hook(owner,0,xy);geometry(0,-1);
 sx=NAN;w2=100;chase_anchor_hook(owner,0,xy);geometry(0,-1);sx=1;
 PTR(owner,0x378)=NULL;PTR(owner,0x380)=NULL;
 int wc=widths;chase_anchor_hook(owner,0,xy);CHECK(widths==wc);geometry(0,0);
 PTR(owner,0x378)=(unsigned char*)name1;PTR(owner,0x380)=(unsigned char*)name2;
 U16(desc[6],0x14)=157;wc=widths;chase_anchor_hook(owner,0,xy);CHECK(widths==wc);U16(desc[6],0x14)=158;
 U32(owner,0x32c)=0;chase_anchor_hook(owner,0,xy);CHECK(widths==wc);U32(owner,0x32c)=1;
 char longraw[144];memset(longraw,'a',sizeof(longraw));PTR(owner,0x380)=(unsigned char*)longraw;chase_anchor_hook(owner,0,xy);geometry(0,-1);
 CHECK(chase_delta(-1)==-1&&chase_delta(0)==0&&chase_delta(142)==0&&chase_delta(143)==1&&chase_delta(640)==498&&chase_delta(641)==-1);
 CHECK(chase_delta(NAN)==-1&&chase_delta(INFINITY)==-1);
 int nc=anchcalls;chase_anchor_hook(NULL,0,xy);chase_anchor_hook(owner,0,NULL);CHECK(anchcalls==nc);
 puts("Native mock Win64 chase geometry: PASS");printf("checks=%d\n",checks);
 return 0;
}
