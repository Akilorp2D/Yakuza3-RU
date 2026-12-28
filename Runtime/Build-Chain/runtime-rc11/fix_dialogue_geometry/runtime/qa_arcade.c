#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <sys/mman.h>
#define MS __attribute__((ms_abi))
unsigned char *game_base;
unsigned hook_count;
static unsigned char *mem;
static int calls,protect_fail,atlas_ok,hook_fail,hook_tries,checks;
static unsigned protections[2];
static unsigned sites[]={0x74d2c9,0x7505fa,0x750ab0,0x75b00e,0x75b0c7,0x75a1e2,0x75a23b,0x75afd0};
static unsigned char orig[]={0x44,0x8d,0x40,0xd0,0x41,0x83,0xf8,0x09,0x0f,0x87,0xa7,0,0,0};
static const unsigned char oldcall[][5]={{0xe8,0x01,0x42,0x06,0x00},{0xe8,0x4b,0x3d,0x06,0x00},{0xe8,0xed,0x97,0x05,0x00},{0xe8,0x34,0x97,0x05,0x00},{0xe8,0x19,0xa6,0x05,0x00},{0xe8,0xc0,0xa5,0x05,0x00},{0xe8,0xcb,0x21,0xff,0xff}};
static const unsigned char fn_before[]={0x48,0x89,0x5c,0x24,0x08,0x48,0x89,0x6c,0x24,0x10,0x48,0x89,0x74,0x24,0x18,0x57};
static const unsigned char *expect(unsigned i){return i?oldcall[i-1]:orig;}
static unsigned llen(unsigned i){return i?5:14;}
static unsigned char replace[14];
static const unsigned char sha[32]={0xf4,0x73,0xc0,0x6e,0x5e,0xaa,0xb1,0x71,0x87,0x78,0xb6,0x12,0xc5,0x7c,0x8c,0x71,0x55,0x1e,0x25,0xe8,0x01,0x34,0x49,0xa5,0x3a,0x1d,0x44,0x2b,0x25,0x92,0xc9,0x23};
MS int verify_par_member(const char *p,const char *n,const unsigned char *s,unsigned z){return atlas_ok && !strcmp(p,"data\\2d\\picture_en.par") && !strcmp(n,"2d_yk_mg_shoot_text.dds") && z==131200 && !memcmp(s,sha,32);}
MS int yui_hook_branch(unsigned char*p,const unsigned char*e,unsigned n,int jump,const unsigned char*pr,unsigned pl,void*f){unsigned i=hook_count-10;if(i>=8||p!=mem+sites[i]||n!=llen(i)||jump!=(i==0)||pr||pl||!f||memcmp(p,e,n)||memcmp(p,expect(i),n))abort();if(++hook_tries==hook_fail)return 0;memset(p,0xcc,n);hook_count++;return 1;}
MS int yui_hook_call(unsigned char*p,const unsigned char*e,const unsigned char*pr,unsigned pl,void*f){return yui_hook_branch(p,e,5,0,pr,pl,f);}
MS void rollback_to(unsigned n){while(hook_count>n){unsigned i=--hook_count-10;memcpy(mem+sites[i],expect(i),llen(i));}}
MS void yui_log(const char *s){}
MS void *GetCurrentProcess(void){return 0;}
MS int TerminateProcess(void*p,unsigned n){abort();}
MS int protect(void*p,size_t n,unsigned v,unsigned*old){int i=(unsigned char*)p==mem+0xd35000?0:1;if(p!=(mem+0xd35000+i*4096)||n!=4096)abort();if(++calls==protect_fail)return 0;*old=protections[i];protections[i]=v;return 1;}
MS int (*yui_VirtualProtect)(void*,size_t,unsigned,unsigned*)=protect;
extern MS int arcade_init(unsigned char*);
extern MS const unsigned char **arcade_lookup(const unsigned char **,unsigned,unsigned);
extern MS int arcade_rank_draw(const unsigned char*,const void*,unsigned,float,float);
#include "arcade_quad_original.h"
static unsigned char s0[24]="TIME:%dxLEVEL:%d :%d",s1[12]="Level %d",s2[8]="RESULT",s3[8]="rank";
static unsigned char t0[24]={0x80,0x81,0x82,0x83,0x84,':','%','d','x',0x85,0x81,0x86,0x80,0x82,0x87,0x88,':','%','d',' ',':','%','d',0};
static unsigned char t1[12]={0x85,0x81,0x86,0x80,0x82,0x87,0x88,' ','%','d',0,0};
static unsigned char t2[8]={0x89,0x8a,0x86,0x8b,0x89,0,0,0};
static const unsigned char src0[]={0xc3,0xa8,0xc2,0xa2,0xc3,0xbe,0xc3,0xad,0xc3,0x8d,0xc3,0x85,0xc3,0x83,0},dst0[]={0x85,0x81,0x86,0x80,0x82,0x87,0x88,0};
static const unsigned char src1[]={0xc3,0xa0,0xc3,0x84,0xc3,0xbc,0xc3,0x92,0},dst1[]={0x8d,0x8e,0x8f,0x8a,0};
static const unsigned char src2[]={0xc3,0xaa,0xc3,0xbd,0xc3,0x92,0xc3,0xae,0xc3,0xb1,0xc3,0xbe,0xc3,0xbd,0xc3,0x83,0x20,0xc3,0xad,0xc2,0xa2,0xc3,0x8d,0xc3,0xb9,0xc3,0x8d,0xc3,0x85,0xc3,0x86,0},dst2[]={0x86,0x8d,0x8a,0x8c,0x90,0x86,0x8d,0x88,0x20,0x80,0x81,0x82,0x83,0x82,0x87,0x89,0};
#define CHECK(x) do{++checks;if(!(x)){printf("FAIL line %d\n",__LINE__);return 1;}}while(0)
static const unsigned char *text;
static unsigned tab_seen,row_seen;
MS const unsigned char **mock_lookup(const unsigned char **out,unsigned tab,unsigned row){tab_seen=tab;row_seen=row;if(out)*out=text;return out;}
static unsigned char seen[64];static unsigned color_seen;static float advance_seen,height_seen;static const void *pos_seen;
MS int mock_draw(const unsigned char *s,const void*p,unsigned c,float a,float h){strcpy((char*)seen,(const char*)s);pos_seen=p;color_seen=c;advance_seen=a;height_seen=h;return 73;}
static void jump_to(unsigned rva,void* fn){unsigned char *p=mem+rva;p[0]=0x48;p[1]=0xb8;memcpy(p+2,&fn,8);p[10]=0xff;p[11]=0xe0;}
int main(){mem=mmap(0,0xd37000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(mem==MAP_FAILED)return 1;memset(replace,0xcc,sizeof(replace));
 // success, atlas reject, each of eight branch failures, each page-protection
 // failure including restoration, rank mismatch, call mismatch, renderer mismatch
 for(int k=0;k<17;k++){calls=0;protect_fail=k>=10&&k<=13?k-9:0;atlas_ok=k!=1;hook_tries=0;hook_fail=k>=2&&k<=9?k-1:0;hook_count=10;protections[0]=protections[1]=2;
 for(unsigned i=0;i<8;i++)memcpy(mem+sites[i],expect(i),llen(i));memcpy(mem+0x74d4f6,quad_original,sizeof(quad_original));memcpy(mem+0xd35788,s0,24);memcpy(mem+0xd35dc8,s1,12);memcpy(mem+0xd360c0,s2,8);memcpy(mem+0xd360c8,s3,8);memcpy(mem+0x74d1a0,fn_before,16);memcpy(mem+0x7b4800,fn_before,16);
 if(k==14)mem[0xd360c8]='!';if(k==15)mem[sites[4]]='!';if(k==16)mem[0x74d1a0]='!';int ok=arcade_init(mem);CHECK(ok==(k==0));CHECK(hook_count==10+8*ok);
 for(unsigned i=0;i<8;i++)CHECK(k==15&&i==4?mem[sites[i]]=='!':!memcmp(mem+sites[i],ok?replace:expect(i),llen(i)));
 CHECK(!memcmp(mem+0xd35788,ok?t0:s0,24));CHECK(!memcmp(mem+0xd35dc8,ok?t1:s1,12));CHECK(!memcmp(mem+0xd360c0,ok?t2:s2,8));CHECK(k==14?mem[0xd360c8]=='!':!memcmp(mem+0xd360c8,s3,8));CHECK(protections[0]==2&&protections[1]==2);}
 game_base=mem;jump_to(0x7b4800,mock_lookup);jump_to(0x74d1a0,mock_draw);
 const unsigned char *sources[]={src0,src1,src2},*dests[]={dst0,dst1,dst2};const unsigned char *v=NULL;
 for(unsigned row=410;row<=412;row++){text=sources[row-410];CHECK(arcade_lookup(&v,2,row)==&v);CHECK(!strcmp((char*)v,(char*)dests[row-410]));CHECK(tab_seen==2&&row_seen==row);CHECK(arcade_lookup(&v,3,row)==&v&&v==text);CHECK(arcade_lookup(&v,2,400)==&v&&v==text);text=(unsigned char*)"original unknown";CHECK(arcade_lookup(&v,2,row)==&v&&v==text);}
 text=NULL;CHECK(arcade_lookup(&v,2,410)==&v&&v==NULL);CHECK(arcade_lookup(NULL,2,410)==NULL);
 for(unsigned i=1;i<=33;i++){unsigned char rank[32],want[32];float pos[4]={1,2,3,4};snprintf((char*)rank,sizeof(rank),"%u-\xc3\x8d",i);snprintf((char*)want,sizeof(want),"%u\x91" "e",i);CHECK(arcade_rank_draw(rank,pos,0xabcdefef,17.5f,22.0f)==73);CHECK(!strcmp((char*)seen,(char*)want));CHECK(pos_seen==pos&&color_seen==0xabcdefef&&advance_seen==17.5f&&height_seen==22.0f);}
 const char *others[]={"1st","12th","14-e","${rank}-\xc3\x8d","x","", "12-\xc3\x8d" "extra","12345678901-\xc3\x8d"};for(unsigned i=0;i<sizeof(others)/sizeof(others[0]);i++){CHECK(arcade_rank_draw((const unsigned char*)others[i],NULL,3,4,5)==73);CHECK(!strcmp((char*)seen,others[i]));}
 printf("Boxcelios init+lookup+rank %d assertions PASS\n",checks);return 0;}
