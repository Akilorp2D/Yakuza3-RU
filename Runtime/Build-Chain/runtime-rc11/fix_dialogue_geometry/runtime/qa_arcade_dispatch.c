#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <stdint.h>
#include <stdlib.h>
unsigned char *game_base;
extern int run_dispatch(unsigned,void *);
#define CHECK(x) do{if(!(x)){printf("FAIL code %u line %d\n",code,__LINE__);return 1;}}while(0)
int main(){game_base=mmap(0,0x750000,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(game_base==MAP_FAILED)return 1;
 unsigned off[]={0x74d2d7,0x74d37e,0x74d7d6};
 for(unsigned i=0;i<3;i++){unsigned char b[]={0xb8,i+1,0,0,0,0xc3};memcpy(game_base+off[i],b,6);}
 for(unsigned code=0;code<256;code++){float v[24];memset(v,0,sizeof(v));int r=run_dispatch(code,v);if(code>=0x80&&code<=0x91){CHECK(r==3);float top=code<0x90?.640625f:.765625f,bottom=top+.09375f;unsigned col=(code-0x80)%16;CHECK(v[4]==top&&v[10]==top&&v[16]==bottom&&v[22]==bottom);CHECK(v[3]==col*.0625f&&v[9]==(col+1)*.0625f&&v[15]==v[9]&&v[21]==v[3]);}else CHECK(r==(code>=0x30&&code<=0x39?1:2));}
 puts("Boxcelios dispatch all 256 byte values PASS, 18 glyph UV quads PASS");
}
