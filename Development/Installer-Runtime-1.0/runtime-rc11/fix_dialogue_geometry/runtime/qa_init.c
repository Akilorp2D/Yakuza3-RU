#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <assert.h>
#define MS __attribute__((ms_abi))
unsigned hook_count;
extern int MS italic_init(unsigned char*);
extern unsigned char shear_a_start[],shear_b_start[];
static unsigned attempts,fail_on,rollback_count;
static unsigned char *base;
int MS yui_hook_branch(unsigned char *site,const unsigned char *expected,unsigned len,int is_jump,const unsigned char *prefix,unsigned plen,void *target){
 ++attempts;
 const unsigned offsets[]={0x47588b,0x475984};
 assert(attempts==1||attempts==2);
 assert(site==base+offsets[attempts-1]);
 assert(len==6 && is_jump==1 && plen==24 && !memcmp(site,expected,6));
 assert(prefix==(attempts==1?shear_a_start:shear_b_start));
 assert(target==site+6);
 if(attempts==fail_on)return 0;
 ++hook_count;
 return 1;
}
void MS rollback_to(unsigned start){++rollback_count;assert(hook_count>=start);hook_count=start;}
void MS yui_log(const char *line){assert(line&&*line);}
int main(){
 base=calloc(1,0xc50000);assert(base);
 const unsigned char a[]={0xc5,0xfa,0x10,0x54,0x24,0x64};
 const unsigned char b[]={0xc5,0xfa,0x10,0x44,0x24,0x64};
 const unsigned char c[]={0xc5,0xa2,0x58,0xc2},d[]={0xc5,0xa2,0x58,0xd0};
 memcpy(base+0x47588b,a,6);memcpy(base+0x475984,b,6);
 memcpy(base+0x4758a0,c,4);memcpy(base+0x47598a,d,4);
 *(uint32_t*)(base+0xc4fd1c)=0x41000000;
 for(fail_on=0;fail_on<=2;fail_on++){
  attempts=rollback_count=0;hook_count=10;
  int ok=italic_init(base);
  assert(ok==!fail_on);
  assert(hook_count==(fail_on?10:12));
  assert(rollback_count==(fail_on?1:0));
  assert(attempts==(fail_on==1?1:2));
 }
 unsigned sites[]={0x47588b,0x47588f,0x475984,0x475988,0x4758a0,0x47598a,0xc4fd1c};
 for(unsigned i=0;i<sizeof(sites)/sizeof(*sites);i++){
  hook_count=10;attempts=rollback_count=0;unsigned off=sites[i];base[off]^=1;
  assert(!italic_init(base)&&!attempts&&!rollback_count&&hook_count==10);
  base[off]^=1;
 }
 puts("Italic native init QA: 10 paths PASS, all-site preflight and failure rollback; actual Windows game NOT TESTED.");
 free(base);return 0;
}
