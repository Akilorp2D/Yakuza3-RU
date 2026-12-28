#define _GNU_SOURCE
#include <sys/mman.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
typedef void (__attribute__((ms_abi)) *Draw)(void*,const unsigned char*,uintptr_t,uintptr_t);
typedef int (__attribute__((ms_abi)) *Init)(unsigned char*);
static unsigned char *dll,*game;
static unsigned char font[4096],captured[1024];
static int cx,cy,calls,measure=200,failat=-1,log_count;static float scale;
static uintptr_t av,bv;
static int *const_dummy;
static unsigned char *hook_targets[10];
#define I(p,o) (*(int*)((unsigned char*)(p)+(o)))
#define F(p,o) (*(float*)((unsigned char*)(p)+(o)))
static void __attribute__((ms_abi)) capture(void *f,const unsigned char*s,uintptr_t a,uintptr_t b){
 ++calls;cx=I(f,0xd78);cy=I(f,0xd7c);scale=F(f,0xd9c);av=a;bv=b;memcpy(captured,s,strlen((const char*)s)+1);
}
static int __attribute__((ms_abi)) width(void *f,const unsigned char*s,int a,int b,void*p){assert(f==font&&s&&a==0&&b==0&&p==0);return measure;}
static int __attribute__((ms_abi)) hook(unsigned char*site,const unsigned char*want,const unsigned char*prefix,unsigned n,void*target){
 assert(!prefix&&!n&&!memcmp(site,want,5));unsigned *count=(unsigned*)(dll+0xa028);
 if((int)*count==failat)return 0;
 hook_targets[*count]=target;++*count;return 1;
}
static void __attribute__((ms_abi)) rollback(unsigned n){*(unsigned*)(dll+0xa028)=n;}
static void __attribute__((ms_abi)) logger(const char*s){assert(s);++log_count;}
static void stub(unsigned char*p,void*fn,const unsigned char *prefix,unsigned n){
 if(n)memcpy(p,prefix,n);p+=n;
 p[0]=0x48;p[1]=0xb8;memcpy(p+2,&fn,8);p[10]=0xff;p[11]=0xe0;
}
static void setup(int x,int y,float s){I(font,0xd78)=x;I(font,0xd7c)=y;F(font,0xd9c)=s;calls=0;}
static void check_restore(int x,int y,float s){assert(I(font,0xd78)==x&&I(font,0xd7c)==y&&F(font,0xd9c)==s&&calls==1);}
#define CALL(idx,s,a,b) ((Draw)(dll+(idx)))(font,(const unsigned char*)(s),a,b)
int main(){
 dll=mmap(0,0x54000,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);game=mmap(0,0x800000,7,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(dll!=MAP_FAILED&&game!=MAP_FAILED);
 FILE *f=fopen("extension.bin","rb");assert(f);assert(fread(dll+0x52000,1,4096,f)>1000);fclose(f);
 unsigned char pre1[]={0x4c,0x8b,0xdc},pre2[]={0x48,0x83,0xc4,0};
 stub(game+0x471ff0,capture,pre1,3);stub(game+0x471380,width,pre2,4);
 stub(dll+0x1e60,hook,0,0);stub(dll+0x1f90,rollback,0,0);stub(dll+0x1800,logger,0,0);
 unsigned sites[]={0x7b7b0c,0x7b7c14,0x7b7d72,0x7b7ec5,0x7b8007,0x7b8909,0x7b89e7,0x7d42d0,0x7b79da,0x7b7a1d};
 for(unsigned i=0;i<10;++i){unsigned char *p=game+sites[i];p[0]=0xe8;int rel=0x471ff0-sites[i]-5;memcpy(p+1,&rel,4);}
 Init init=(Init)(dll+0x524c0);
 for(int i=0;i<10;i++){failat=i;*(unsigned*)(dll+0xa028)=0;assert(!init(game)&&*(unsigned*)(dll+0xa028)==0);}
 failat=-1;unsigned char save=game[sites[5]];game[sites[5]]=0;assert(!init(game)&&*(unsigned*)(dll+0xa028)==0);game[sites[5]]=save;
 assert(init(game)&&*(unsigned*)(dll+0xa028)==10);
 assert(*(void**)(dll+0x3a8d0)==game);
 // Each of the actual linked hook destinations is executed as x64 MS ABI.
 setup(825,380,1.0);CALL(0x52020,"\xe2\x96\xb2 20",11,12);assert(!strcmp((char*)captured,"\xe3\x80\x80 20 \xe2\x96\xb2")&&av==11&&bv==12);check_restore(825,380,1.0);
 setup(825,380,1.0);CALL(0x52020,"\xe2\x96\xbc 15",11,12);assert(!strcmp((char*)captured,"\xe3\x80\x80 15 \xe2\x96\xbc"));check_restore(825,380,1.0);
 setup(825,380,1.0);CALL(0x52020,"\xe3\x80\x80 80",11,12);assert(!strcmp((char*)captured,"\xe3\x80\x80 80"));check_restore(825,380,1.0);
 setup(833,420,1.0);CALL(0x523e0,"\xe2\x97\x8b",0,0);assert(cx==865&&cy==420);check_restore(833,420,1.0);
 setup(990,420,1.0);CALL(0x523e0,"\xc3\x97",0,0);assert(cx==1022);check_restore(990,420,1.0);
 setup(833,420,1.0);CALL(0x523e0,"other",0,0);assert(cx==833);check_restore(833,420,1.0);
 setup(777,312,1.0);measure=200;CALL(0x522a0,"Battery",0,0);assert(cx==813&&scale==1.0);check_restore(777,312,1.0);
 setup(777,312,1.0);measure=400;CALL(0x522a0,"Long material",0,0);assert(cx==813&&scale>0.89&&scale<0.90);check_restore(777,312,1.0);
 static unsigned char warning[]={40,195,137,195,141,32,194,161,195,173,195,174,195,146,195,174,195,141,195,146,32,195,185,195,174,195,146,195,141,194,162,195,134,195,174,195,177,195,190,195,173,41,0};
 setup(304,512,1);CALL(0x52150,warning,0,0);assert(cx==304&&cy==537);check_restore(304,512,1);
 setup(304,512,1);CALL(0x52150,"Other warning",0,0);assert(cy==512);check_restore(304,512,1);
 setup(1017,271,1);CALL(0x52200,"Title",0,0);assert(cx==986);check_restore(1017,271,1);
 setup(1146,271,1);CALL(0x52250,"%d/%d",1,2);assert(cx==1161&&av==1&&bv==2);check_restore(1146,271,1);
 puts("PASS: actual linked machine code; 10 hook guards, all 10 rollback positions, all layout callbacks, arguments and font state.");
}
