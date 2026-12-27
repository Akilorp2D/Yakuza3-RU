#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <sys/mman.h>
// Compile real map source using mock game functions reached by synthetic RVA trampolines.
unsigned char *game_base;
#define MS __attribute__((ms_abi))
#define PTR(p,n) (*(unsigned char **)((unsigned char*)(p)+(n)))
#define U16(p,n) (*(uint16_t*)((unsigned char*)(p)+(n)))
#define U32(p,n) (*(uint32_t*)((unsigned char*)(p)+(n)))
#define F(p,n) (*(float*)((unsigned char*)(p)+(n)))
extern float MS map_delta(int,float);
extern void MS map_hook(void*,uint32_t,int,void*);
extern int MS map_init(unsigned char*);

static unsigned char owner[0x2a0],wrapper[0x30],scene[0x50],font[0x1000];
static unsigned char node[3][0x20],desc[3][0x30];
static int checks, setcalls, widths, scalehits, shifthits, evalhits, hookhits, width_value;
static float scale,shift;
#define CHECK(x) do { assert(x); ++checks; } while(0)
void MS yui_log(const char *s){(void)s;}
int MS yui_hook_call(unsigned char *p,const unsigned char *e,const unsigned char *pr,unsigned n,void*t){
 CHECK(p==game_base+0x2cdb54);CHECK(memcmp(p,e,5)==0);CHECK(n==3&&memcmp(pr,"\x49\x89\xd9",3)==0);CHECK(t==(void*)map_hook);hookhits++;return 1;
}
static void MS mock_setup(void*w,uint32_t id,int option){CHECK(w==wrapper&&id==7&&option==0);F(font,0xd9c)=1;setcalls++;}
static int MS mock_width(void*f,const char *s,int a,int b,void*c){CHECK(f==font&&a==0&&b==0&&c==NULL);CHECK(strcmp(s,(char*)owner+0x230)==0);CHECK(U32(font,0xd84)==0x46800000u);widths++;return width_value;}
static void* MS mock_node(void *s,uint32_t id){CHECK(s==scene);return id>=5&&id<=7?node[id-5]:NULL;}
static void MS mock_scale(void*s,uint32_t id,float x,float y){CHECK(s==scene&&id==5&&y==1);scale=x;scalehits++;}
static void MS mock_shift(void*s,uint32_t id,float x,float y){CHECK(s==scene&&id==6&&y==0);shift=x;shifthits++;}
static void MS mock_eval(void*s){CHECK(s==scene);evalhits++;}
static void trampoline(int off,void *target){unsigned char *p=game_base+off;p[0]=0x48;p[1]=0xb8;memcpy(p+2,&target,8);p[10]=0xff;p[11]=0xe0;}
int main(void){
 game_base=mmap(0,0x1200000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(game_base!=MAP_FAILED);
 memcpy(game_base+0x2cdb54,"\xe8\x27\x2d\x07\x00",5);
 const unsigned offsets[]={0x340880,0x471380,0x344c70,0x345ec0,0x345fe0,0x3454f0};
 const unsigned char expected[][4]={{0x4c,0x8b,0xdc,0x49},{0x48,0x83,0xec,0x38},{0x48,0x8b,0x41,0x30},{0x4c,0x8b,0x41,0x30},{0x4c,0x8b,0x41,0x30},{0x48,0x8b,0xc4,0x53}};
 for(int i=0;i<6;i++)memcpy(game_base+offsets[i],expected[i],4);
 CHECK(map_init(game_base)==1&&hookhits==1); game_base[0x2cdb54]=0;CHECK(map_init(game_base)==0&&hookhits==1);
 void*funcs[]={mock_setup,mock_width,mock_node,mock_scale,mock_shift,mock_eval};
 for(int i=0;i<6;i++)trampoline(offsets[i],funcs[i]);
 PTR(wrapper,0x10)=scene;PTR(owner,0)=game_base+0xc65c00;PTR(game_base,0x11b5f40)=font;
 int wh[3][2]={{300,44},{90,44},{208,16}};
 for(int i=0;i<3;i++){PTR(node[i],0x10)=desc[i];U16(desc[i],8)=5+i;U16(desc[i],0x14)=wh[i][0];U16(desc[i],0x16)=wh[i][1];}
 strcpy((char*)owner+0x230,"test long map name");width_value=440;map_hook(wrapper,7,0,owner);
 CHECK(scale>1.513f&&scale<1.514f&&shift==154.0f);CHECK(scalehits==1&&shifthits==1&&evalhits==1&&setcalls==2&&widths==1);
 width_value=160;map_hook(wrapper,7,0,owner);CHECK(scale==1&&shift==0&&setcalls==4&&widths==2);
 U16(desc[0],0x14)=301;map_hook(wrapper,7,0,owner);CHECK(setcalls==5&&scalehits==2);U16(desc[0],0x14)=300;
 PTR(owner,0)=NULL;map_hook(wrapper,7,0,owner);CHECK(setcalls==6&&scalehits==2);PTR(owner,0)=game_base+0xc65c00;
 memset(owner+0x230,'X',96);map_hook(wrapper,7,0,owner);CHECK(setcalls==7&&scalehits==2);
 CHECK(map_delta(-1,1)==0);CHECK(map_delta(0,1)==0);CHECK(map_delta(286,1)==0);CHECK(map_delta(287,1)==1);CHECK(map_delta(600,1)==314);CHECK(map_delta(881,1)==0);CHECK(map_delta(600,0.5f)==14);CHECK(map_delta(500,3)==0);
 printf("map native model: PASS %d checks; real screen NOT TESTED\n",checks);return 0;
}
