#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <assert.h>
#include <stdlib.h>
#include <math.h>
// SysV Linux wrapper initializes the expected game-register contract and invokes
// exact generated relay prefix, ending in RET for native unit testing.
// output: [origin_after, top_left, bottom_left, top_right, bottom_right]
extern int run_relay(void *, int, float,float,float *);
int main(int argc,char **argv){
  assert(argc==2);
  unsigned char code[48];
  FILE *f=fopen(argv[1],"rb"); assert(f && fread(code,1,48,f)==48);fclose(f);
  void *p=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_ANON|MAP_PRIVATE,-1,0); assert(p!=MAP_FAILED);
  memcpy(p,code,24); ((unsigned char*)p)[24]=0xc3;
  memcpy((unsigned char*)p+32,code+24,24); ((unsigned char*)p)[56]=0xc3;
  assert(!mprotect(p,4096,PROT_READ|PROT_EXEC));
  unsigned count=0;
  for(int mode=0;mode<2;mode++)for(int x=-100;x<=100;x+=3)for(int italic=0;italic<2;italic++){
    float s=italic?8:0, v=x*0.25f, r[5];
    int flags=run_relay((unsigned char*)p+mode*32,mode,v,s,r);
    assert(flags);
    assert(r[0]==v-s/2);
    assert(r[1]==v+s/2);
    assert(r[2]==v-s/2);
    assert(r[3]==v+21+s/2);
    assert(r[4]==v+21-s/2);
    count++;
  }
  printf("Italic exact relay native QA: %u checks, 0 failures; EFLAGS unchanged. Runtime NOT TESTED.\n",count);
  munmap(p,4096);return 0;
}
