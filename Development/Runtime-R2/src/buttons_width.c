#include "yui_common.h"
#include <string.h>
static const struct { unsigned off; uint32_t old[6];uint32_t width; } widths[] = {
 {0xc4dcc8,{52,52,52,62,128,25680},56},
 {0xc4dec0,{48,48,48,50,128,23632},114},
 {0xc4ded8,{72,72,72,93,128,23120},94},
 {0xc4df68,{72,72,72,115,128,26192},82},
 {0xc4e1f0,{58,58,58,53,128,30288},77}
};
static const unsigned char oldgap[]={0xc5,0xea,0x5c,0x35,0x9e,0x03,0xa5,0x00};
static const unsigned char newgap[]={0xc5,0xea,0x5c,0x35,0x2e,0x2d,0xa4,0x00};
static const unsigned pages[]={0xc4d000,0xc4e000,0x1fc000};
static int restore_page(unsigned char *p,DWORD old){DWORD unused;return yui_VirtualProtect(p,0x1000,old,&unused)!=0;}
static void abort_button_init(void){yui_log("FAIL: button layout rollback incomplete; refusing to run");TerminateProcess(yui_GetCurrentProcess(),0x59414913);}
int yui_buttons_guard(const unsigned char *base){
 static const unsigned char code[]={0x40,0x53,0x48,0x83,0xec,0x20,0x0f,0xb6,0xda};
 static const unsigned char langgetter[]={0x8b,0x05,0x8a,0xb2,0x80,0x00,0xc3};
 static const unsigned char oldfloat[]={0,0,0x20,0x41},newfloat[]={0,0,0x80,0x40};
 if(!base||memcmp(base+0x1fcf50,code,sizeof code)||memcmp(base+0x7b4560,langgetter,sizeof langgetter)||memcmp(base+0x1fcad2,oldgap,sizeof oldgap)||memcmp(base+0xc4ce78,oldfloat,4)||memcmp(base+0xc3f808,newfloat,4))return 0;
 for(unsigned i=0;i<sizeof(widths)/sizeof(widths[0]);i++)if(memcmp(base+widths[i].off,widths[i].old,sizeof(widths[i].old)))return 0;
 return 1;
}
int yui_buttons_init(unsigned char *base){
 if(!yui_buttons_guard(base))return 0;
 DWORD old[3],tmp;unsigned i;
 for(i=0;i<3;i++)if(!yui_VirtualProtect(base+pages[i],0x1000,i==2?PAGE_EXECUTE_READWRITE:PAGE_READWRITE,&old[i]))break;
 if(i!=3){int ok=1;while(i){--i;if(!restore_page(base+pages[i],old[i]))ok=0;}if(!ok)abort_button_init();return 0;}
 for(i=0;i<sizeof(widths)/sizeof(widths[0]);i++)memcpy(base+widths[i].off+12,&widths[i].width,4);
 memcpy(base+0x1fcad2,newgap,sizeof newgap);
 int ok=yui_FlushInstructionCache(yui_GetCurrentProcess(),base+0x1fcad2,sizeof newgap)!=0;
 for(i=0;i<3;i++)if(!restore_page(base+pages[i],old[i]))ok=0;
 if(ok){yui_log("Buttons: exact native width + gap geometry applied; game display NOT TESTED");return 1;}
 for(i=0;i<3;i++)if(!yui_VirtualProtect(base+pages[i],0x1000,i==2?PAGE_EXECUTE_READWRITE:PAGE_READWRITE,&tmp)){abort_button_init();return 0;}
 for(i=0;i<sizeof(widths)/sizeof(widths[0]);i++)memcpy(base+widths[i].off+12,&widths[i].old[3],4);
 memcpy(base+0x1fcad2,oldgap,sizeof oldgap);
 ok=yui_FlushInstructionCache(yui_GetCurrentProcess(),base+0x1fcad2,sizeof oldgap)!=0;
 for(i=0;i<3;i++)if(!restore_page(base+pages[i],old[i]))ok=0;
 if(!ok)abort_button_init();
 return 0;
}
