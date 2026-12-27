#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <math.h>
#define FOOTER_TEST
#include "footer.c"
unsigned char *game_base;
static int clicks,measure,w;
static float rendered;
static unsigned char expected[112];
static void draw(void *f,const unsigned char *fmt,const unsigned char *s,uintptr_t unused){
 assert(!memcmp(s,expected,strlen((char*)expected)+1));clicks++;rendered=F(f,0xd9c);assert(F(f,0xda0)==1.0f);
}
static int width(void*f,const unsigned char*s,int a,int b,void*z){assert(a==0&&b==0&&z==NULL);measure++;return w;}
Draw mock_draw=draw;Width mock_width=width;
int main(){
 game_base=calloc(1,0xc66000);assert(game_base);
 unsigned char font[0xe00]={0},addr[0x2a0]={0};unsigned char *fmt=game_base+0xc4dc5c,*s=addr+0x230;
 memcpy(fmt,"%s",3);strcpy((char*)s,"Purgatory (West Park)");strcpy((char*)expected,(char*)s);
 Q(addr,0)=(uintptr_t)(game_base+0xc65c00);I(addr,0x1b8)=1;
 I(font,0xd78)=300;I(font,0xd7c)=646;I(font,0xd80)=9;F(font,0xd9c)=F(font,0xda0)=1.0f;
 for(int k=1;k<=1400;k++){w=k;footer_draw(font,fmt,s,addr);assert(fabsf(rendered-fminf(1.0f,286.0f/k))<0.00001f);assert(F(font,0xd9c)==1.0f);}
 assert(clicks==1400&&measure==1400);
 I(addr,0x1b8)=0;w=500;footer_draw(font,fmt,s,addr);assert(rendered==1&&measure==1400);
 I(addr,0x1b8)=1;I(font,0xd7c)=200;footer_draw(font,fmt,s,addr);assert(rendered==1&&measure==1400);
 I(font,0xd7c)=646;I(font,0xd78)=430;I(font,0xd80)=2;w=400;footer_draw(font,fmt,s,addr);assert(fabsf(rendered-.74)<.00001);
 I(font,0xd78)=550;I(font,0xd80)=4;w=400;footer_draw(font,fmt,s,addr);assert(fabsf(rendered-.67)<.00001);
 I(font,0xd78)=300;I(font,0xd80)=9;w=0;footer_draw(font,fmt,s,addr);assert(rendered==1);
 w=500;F(font,0xd9c)=.8;footer_draw(font,fmt,s,addr);assert(fabsf(rendered-.572)<.00001&&fabsf(F(font,0xd9c)-.8)<.00001);
 puts("1406 width and guard cases PASS; native game rendering NOT TESTED");
 free(game_base);
}
