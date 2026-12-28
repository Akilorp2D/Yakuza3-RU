#include <assert.h>
#include <stdio.h>
float yui_hud_delta(int width);
int main(void){
  unsigned n=0;
  for(int width=-3;width<=1000;width++){
    const float d=yui_hud_delta(width);
    if(width<0||width>880)assert(d<0);
    else{assert(d>=0);assert(d==(width>280?width-280:0));float background=300+d,frame_left=344+d,first_digit=357+d,last_digit=385+d;assert(background+44==frame_left);assert(frame_left-(52+width)>=12);assert(last_digit-first_digit==28);assert(416+d+74<1280);}
    n++;
  }
  for(unsigned i=0;i<1000;i++){assert(yui_hud_delta(280)==0);assert(yui_hud_delta(352)==72);assert(yui_hud_delta(352)==72);assert(yui_hud_delta(80)==0);n+=4;}
  printf("HUD model: %u checks, PASS; not rendered game.\n",n);return 0;
}
