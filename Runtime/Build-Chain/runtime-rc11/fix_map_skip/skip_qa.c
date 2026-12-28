#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <sys/mman.h>
unsigned char *game_base;unsigned hook_count;
#include "skip_geometry.c"
static unsigned char owner1[0x2a0],owner2[0x680],key1[0x78],label1[0x78],key2[0x78],label2[0x78];
static int checks, selections, sizehits, positionhits, rollbackhits, fail_second;
#define CHECK(x) do{assert(x);checks++;}while(0)
void yui_log(const char *s){(void)s;}
void rollback_to(unsigned st){hook_count=st;rollbackhits++;}
int yui_hook_call(unsigned char*p,const unsigned char*e,const unsigned char*pr,unsigned n,void*t){
 CHECK((p==game_base+0x1ffacf&&t==(void*)skip_camera&&memcmp(pr,"\x49\x89\xf8",3)==0)||(p==game_base+0x491e05&&t==(void*)skip_cinematic&&memcmp(pr,"\x49\x89\xd8",3)==0));
 CHECK(n==3&&memcmp(p,e,5)==0);if(fail_second&&p==game_base+0x491e05)return 0;hook_count++;return 1;
}
static void selector(void*k,int id){CHECK((k==key1||k==key2)&&(id==15||id==0));selections++;}
static void pos(void*k,float x,float y,uint32_t flags){CHECK(k==key1||k==key2);CHECK(x==1004&&flags==0x2000&&(y==666||y==698));F(k,0x14)=x;F(k,0x18)=y;U16(k,0x1c)=flags;positionhits++;}
static void size(void*l,float x,float y){CHECK(l==label1||l==label2);CHECK(x==256&&y==64);F(l,0x30)=x;F(l,0x34)=y;sizehits++;}
static void jump(int off,void *target){unsigned char *p=game_base+off;p[0]=0x48;p[1]=0xb8;memcpy(p+2,&target,8);p[10]=0xff;p[11]=0xe0;}
static void setup(unsigned char*k,unsigned char*l,float y){PTR(k,0)=game_base+0xc4e4e8;PTR(l,0)=game_base+0xc4e4e8;F(k,0x14)=1108;F(k,0x18)=y;U16(k,0x1c)=0x2000;F(l,0x14)=1172;F(l,0x18)=y;U16(l,0x1c)=0x2000;U32(l,0x64)=47;U32(l,0x68)=0;F(l,0x30)=128;F(l,0x34)=64;}
int main(void){
 game_base=mmap(0,0x1200000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(game_base!=MAP_FAILED);
 memcpy(game_base+0x1ffacf,"\xe8\x1c\x0e\x68\x00",5);memcpy(game_base+0x491e05,"\xe8\xe6\xea\x3e\x00",5);
 memcpy(game_base+0x8808f0,"\x48\x89\x5c\x24",4);memcpy(game_base+0x880290,"\xc5\xfa\x11\x49",4);memcpy(game_base+0x880310,"\x83\x79\x74\x00",4);
 hook_count=12;CHECK(skip_init(game_base)==1&&hook_count==14);hook_count=12;fail_second=1;CHECK(skip_init(game_base)==0&&hook_count==12&&rollbackhits==1);fail_second=0;
 game_base[0x1ffacf]=0;CHECK(skip_init(game_base)==0&&hook_count==12);
 jump(0x8808f0,selector);jump(0x880290,pos);jump(0x880310,size);
 PTR(owner1,0)=game_base+0xc4f140;PTR(owner1,0x1b8)=key1;PTR(owner1,0x1b0)=label1;PTR(owner2,0x600)=key2;PTR(owner2,0x5f8)=label2;
 setup(key1,label1,666);setup(key2,label2,698);
 skip_camera(key1,15,owner1);CHECK(selections==1&&positionhits==1&&sizehits==1);CHECK(F(key1,0x14)==1004&&F(label1,0x30)==256);
 skip_cinematic(key2,15,owner2);CHECK(selections==2&&positionhits==2&&sizehits==2);CHECK(F(key2,0x14)==1004&&F(label2,0x30)==256);
 // Repeated/nonmatching layout must not double translate or affect unrelated prompts.
 skip_camera(key1,15,owner1);CHECK(selections==3&&positionhits==2);
 setup(key1,label1,666);U32(label1,0x64)=46;skip_camera(key1,15,owner1);CHECK(selections==4&&positionhits==2);
 setup(key2,label2,698);skip_cinematic(key2,0,owner2);CHECK(selections==5&&positionhits==2);
 setup(key2,label2,698);F(label2,0x30)=112;skip_cinematic(key2,15,owner2);CHECK(selections==6&&positionhits==2);
 printf("skip native model: PASS %d checks; real screen NOT TESTED\n",checks);return 0;
}
