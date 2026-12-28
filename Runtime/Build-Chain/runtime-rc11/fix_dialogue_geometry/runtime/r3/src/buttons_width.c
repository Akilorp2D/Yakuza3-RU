#include "yui_common.h"
#include <string.h>
static const struct { unsigned off; uint32_t old[6];uint32_t width; } widths[] = {
 {0xc4dcc8,{52,52,52,62,128,25680},56}, // menu_asc_modoru
 {0xc4dd40,{48,48,48,45,128,23888},73}, // menu_asc_uru
 {0xc4de30,{72,72,72,43,128,23376},58}, // menu_asc_taberu
 {0xc4de60,{58,58,58,39,128,25424},30}, // menu_asc_kettei
 {0xc4de78,{72,72,72,71,128,24400},61}, // menu_asc_kaeru
 {0xc4de90,{58,58,58,100,128,24656},102}, // menu_asc_kakudai
 {0xc4dea8,{54,54,54,122,128,22864},78}, // menu_asc_shukushou
 {0xc4dec0,{48,48,48,50,128,23632},114}, // menu_asc_tsukau
 {0xc4ded8,{72,72,72,93,128,23120},94}, // menu_asc_suteru
 {0xc4df20,{60,60,60,94,128,24912},74}, // menu_asc_kakutei
 {0xc4df50,{52,52,52,62,128,25936},78}, // menu_asc_miru
 {0xc4df68,{72,72,72,115,128,26192},82}, // menu_asc_kichouhin
 {0xc4dfc8,{54,54,54,47,128,26900},62}, // menu_asc_ichiran
 {0xc4dfe0,{54,54,54,98,128,27156},52}, // menu_asc_hazusu
 {0xc4e040,{48,48,48,49,128,25168},60}, // menu_asc_kau
 {0xc4e058,{58,58,58,77,128,27728},94}, // menu_asc_kakunin
 {0xc4e088,{72,72,72,62,128,22608},89}, // menu_asc_naraberu
 {0xc4e0a0,{54,54,54,68,128,24144},77}, // menu_asc_utsusu
 {0xc4e100,{96,96,96,82,128,28496},74}, // menu_asc_kirikae
 {0xc4e118,{96,96,96,53,128,28752},105}, // menu_asc_narabikae
 {0xc4e1a8,{72,72,72,84,128,26704},82}, // menu_asc_nigasu
 {0xc4e1d8,{58,58,58,70,128,30032},62}, // menu_asc_soubi
 {0xc4e1f0,{58,58,58,53,128,30288},77}, // menu_asc_seiri
 {0xc4e208,{58,58,58,77,128,30544},74}, // menu_asc_sentaku
 {0xc4e238,{54,54,54,84,128,30800},97}, // menu_asc_shousai
 {0xc4e250,{96,96,96,95,128,31056},66}, // menu_asc_nrk_kakunin
 {0xc4e268,{96,96,96,103,128,31312},78}, // menu_asc_nrk_kyouka
 {0xc4e280,{96,96,96,67,128,31568},86}, // menu_asc_item
 {0xc4e298,{120,120,120,58,128,31824},49}, // menu_asc_map_sentaku
 {0xc4e2b0,{96,96,96,110,128,32080},97}, // menu_asc_sozai
 {0xc4e2e0,{72,72,72,90,128,32336},89}, // menu_asc_zensaisei
 {0xc4e2f8,{54,54,54,82,128,32592},89}, // menu_asc_kaiten
 {0xc4e310,{84,67,51,88,128,32848},54}, // menu_asc_default
 {0xc4e328,{248,214,195,316,512,33104},170}, // menu_asc_default_sgs
 {0xc4e340,{259,214,195,270,512,33360},178}, // menu_asc_default_ags
 {0xc4e358,{48,45,49,69,128,33616},97}, // menu_asc_apply
 {0xc4e370,{120,165,123,196,256,33872},150}, // menu_asc_return_and_save
 {0xc4e388,{50,44,51,79,128,34128},65}, // menu_asc_delete
};
static const uint32_t full_table[76][6] = {
 {0,0,0,0,128,0},
 {0,0,0,0,128,17468},
 {0,0,0,0,128,17212},
 {52,52,52,62,128,25680},
 {0,0,0,0,128,18492},
 {0,0,0,0,128,16956},
 {0,0,0,0,128,21258},
 {2,2,2,0,128,19210},
 {48,48,48,45,128,23888},
 {0,0,0,0,128,21780},
 {0,0,0,0,128,17930},
 {0,0,0,0,128,17674},
 {0,0,0,0,128,10},
 {0,0,0,0,128,19722},
 {0,0,0,0,128,22026},
 {0,0,0,0,128,19978},
 {0,0,0,0,128,20234},
 {0,0,0,0,128,18708},
 {72,72,72,43,128,23376},
 {0,0,0,0,128,80},
 {58,58,58,39,128,25424},
 {72,72,72,71,128,24400},
 {58,58,58,100,128,24656},
 {54,54,54,122,128,22864},
 {48,48,48,50,128,23632},
 {72,72,72,93,128,23120},
 {72,72,72,0,128,18954},
 {72,72,72,0,128,18954},
 {60,60,60,94,128,24912},
 {0,0,0,0,128,19466},
 {52,52,52,62,128,25936},
 {72,72,72,115,128,26192},
 {72,72,72,0,128,26448},
 {0,0,0,0,128,20},
 {0,0,0,0,128,20},
 {54,54,54,47,128,26900},
 {54,54,54,98,128,27156},
 {0,0,0,0,128,20500},
 {0,0,0,0,128,20756},
 {0,0,0,0,128,21012},
 {48,48,48,49,128,25168},
 {58,58,58,77,128,27728},
 {0,0,0,0,128,20},
 {72,72,72,62,128,22608},
 {54,54,54,68,128,24144},
 {72,72,72,0,128,27472},
 {0,0,0,0,128,18256},
 {96,96,96,0,128,27984},
 {96,96,96,82,128,28496},
 {96,96,96,53,128,28752},
 {96,96,96,0,128,29008},
 {96,96,96,0,128,29520},
 {96,96,96,0,128,29264},
 {72,72,72,0,128,28240},
 {0,0,0,0,128,80},
 {72,72,72,84,128,26704},
 {96,96,96,0,128,29776},
 {58,58,58,70,128,30032},
 {58,58,58,53,128,30288},
 {58,58,58,77,128,30544},
 {0,0,0,0,128,21524},
 {54,54,54,84,128,30800},
 {96,96,96,95,128,31056},
 {96,96,96,103,128,31312},
 {96,96,96,67,128,31568},
 {120,120,120,58,128,31824},
 {96,96,96,110,128,32080},
 {0,0,0,0,128,22292},
 {72,72,72,90,128,32336},
 {54,54,54,82,128,32592},
 {84,67,51,88,128,32848},
 {248,214,195,316,512,33104},
 {259,214,195,270,512,33360},
 {48,45,49,69,128,33616},
 {120,165,123,196,256,33872},
 {50,44,51,79,128,34128},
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
 if(memcmp(base+0xc4dc80,full_table,sizeof full_table))return 0;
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
