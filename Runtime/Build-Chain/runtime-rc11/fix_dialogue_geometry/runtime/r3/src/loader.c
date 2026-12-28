#include "yui_common.h"
#include <bcrypt.h>
#include <string.h>
#include <wchar.h>
#include <stdio.h>
#define ARRCOUNT(a) (sizeof(a)/sizeof((a)[0]))
BOOL (WINAPI *yui_VirtualProtect)(LPVOID,SIZE_T,DWORD,PDWORD)=VirtualProtect;
BOOL (WINAPI *yui_FlushInstructionCache)(HANDLE,LPCVOID,SIZE_T)=FlushInstructionCache;
HANDLE (WINAPI *yui_GetCurrentProcess)(void)=GetCurrentProcess;
HMODULE (WINAPI *yui_GetModuleHandleW)(LPCWSTR)=GetModuleHandleW;
LPVOID (WINAPI *yui_VirtualAlloc)(LPVOID,SIZE_T,DWORD,DWORD)=VirtualAlloc;
BOOL (WINAPI *yui_PeekMessageW)(LPMSG,HWND,UINT,UINT,UINT)=PeekMessageW;
LRESULT (WINAPI *yui_DispatchMessageW)(const MSG *)=DispatchMessageW;
static const unsigned char expected_sha[32]={0x8d,0x0f,0xf7,0x16,0x02,0xc4,0x97,0xdb,0xb0,0x7b,0x00,0x7c,0x13,0x6a,0x2c,0x3a,0xc6,0x9e,0x34,0xd3,0xf4,0xbb,0x6e,0x9d,0xbf,0xfd,0x45,0x1e,0x14,0x6b,0xc0,0x0b};
static wchar_t exe_path[32768], log_path[32768], ini_path[32768];
static HMODULE real_dinput;
static struct Record {unsigned char *site;unsigned char orig[16],replacement[16];unsigned len;void *relay;} records[32];
static unsigned used;
void yui_log(const char *line){
 if(!*log_path)return;
 HANDLE h=CreateFileW(log_path,FILE_APPEND_DATA,FILE_SHARE_READ|FILE_SHARE_WRITE,NULL,OPEN_ALWAYS,FILE_ATTRIBUTE_NORMAL,NULL);
 if(h!=INVALID_HANDLE_VALUE){DWORD n;WriteFile(h,line,(DWORD)strlen(line),&n,NULL);WriteFile(h,"\r\n",2,&n,NULL);CloseHandle(h);}
}
static int read_hash_expected(const wchar_t*path,const unsigned char *want,LONGLONG size){
 int ok=0;BCRYPT_ALG_HANDLE alg=NULL; BCRYPT_HASH_HANDLE hash=NULL; unsigned char digest[32];
 DWORD got=0,objlen=0;PUCHAR obj=NULL,buffer=NULL;HANDLE h=INVALID_HANDLE_VALUE;LARGE_INTEGER sz;
 h=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
 if(h==INVALID_HANDLE_VALUE||!GetFileSizeEx(h,&sz)||sz.QuadPart!=size)goto done;
 if(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,NULL,0)<0)goto done;
 if(BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,(PUCHAR)&objlen,sizeof(objlen),&got,0)<0||got!=sizeof(objlen)||objlen==0||objlen>65536)goto done;
 obj=HeapAlloc(GetProcessHeap(),0,objlen);buffer=HeapAlloc(GetProcessHeap(),0,65536);if(!obj||!buffer)goto done;
 if(BCryptCreateHash(alg,&hash,obj,objlen,NULL,0,0)<0)goto done;
 for(;;){if(!ReadFile(h,buffer,65536,&got,NULL))goto done;if(!got)break;if(BCryptHashData(hash,buffer,got,0)<0)goto done;}
 if(BCryptFinishHash(hash,digest,sizeof(digest),0)<0)goto done;
 ok=memcmp(digest,want,32)==0;
 done: if(hash)BCryptDestroyHash(hash);if(obj)HeapFree(GetProcessHeap(),0,obj);if(buffer)HeapFree(GetProcessHeap(),0,buffer);if(alg)BCryptCloseAlgorithmProvider(alg,0);if(h!=INVALID_HANDLE_VALUE)CloseHandle(h);return ok;
}
static int in_rel32(uintptr_t from, uintptr_t to){int64_t d=(int64_t)to-(int64_t)from;return d>=INT32_MIN&&d<=INT32_MAX;}
static void* relay_alloc(unsigned char *site){
 SYSTEM_INFO info;GetSystemInfo(&info);uintptr_t step=info.dwAllocationGranularity;uintptr_t center=(uintptr_t)site&~(step-1);
 for(uintptr_t delta=step;delta<=0x70000000;delta+=step){
  uintptr_t a[2]={center+delta,center>=delta?center-delta:0};
  for(int j=0;j<2;j++){if(a[j]<(uintptr_t)info.lpMinimumApplicationAddress||a[j]>(uintptr_t)info.lpMaximumApplicationAddress||!in_rel32((uintptr_t)site+5,a[j]))continue;
   MEMORY_BASIC_INFORMATION mb; if(!VirtualQuery((void*)a[j],&mb,sizeof mb)||mb.State!=MEM_FREE)continue;
   void *p=VirtualAlloc((LPVOID)a[j],4096,MEM_COMMIT|MEM_RESERVE,PAGE_READWRITE);if(p){if(in_rel32((uintptr_t)site+5,(uintptr_t)p))return p;VirtualFree(p,0,MEM_RELEASE);}
  }
 }
 return NULL;
}
static int write_code(unsigned char *site,const unsigned char *src,unsigned n){DWORD old,discard;if(!VirtualProtect(site,n,PAGE_EXECUTE_READWRITE,&old))return 0;memcpy(site,src,n);BOOL flush=FlushInstructionCache(GetCurrentProcess(),site,n);BOOL prot=VirtualProtect(site,n,old,&discard);return (flush&&prot)?1:-1;}
int yui_hook_branch(unsigned char *site,const unsigned char *expected,unsigned len,int is_jump,const unsigned char *prefix,unsigned prefix_len,void *target){
 if(!site||!expected||!target||len<5||len>16||prefix_len>64||(prefix_len&&!prefix)||used==ARRCOUNT(records)||memcmp(site,expected,len))return 0;
 for(unsigned i=0;i<used;i++)if(records[i].site==site)return 0;
 unsigned char *relay=relay_alloc(site);if(!relay)return 0;
 if(prefix_len){memcpy(relay,prefix,prefix_len);}
 unsigned char *p=relay+prefix_len; const unsigned char jmp[6]={0xff,0x25,0,0,0,0};memcpy(p,jmp,6);memcpy(p+6,&target,8);
 DWORD old;if(!VirtualProtect(relay,4096,PAGE_EXECUTE_READ,&old)||!FlushInstructionCache(GetCurrentProcess(),relay,prefix_len+14)){VirtualFree(relay,0,MEM_RELEASE);return 0;}
 struct Record *r=&records[used];r->site=site;r->len=len;r->relay=relay;memcpy(r->orig,expected,len);memset(r->replacement,0x90,len);r->replacement[0]=(unsigned char)(is_jump?0xe9:0xe8);int32_t rel=(int32_t)((int64_t)(uintptr_t)relay-(int64_t)((uintptr_t)site+5));memcpy(r->replacement+1,&rel,4);
 int ok=write_code(site,r->replacement,len);if(ok!=1){if(ok<0){if(write_code(site,r->orig,len)!=1){++used;yui_log("FAIL: hook protection/rollback; exiting to avoid inconsistent executable state");TerminateProcess(GetCurrentProcess(),0x59414901);return 0;}}VirtualFree(relay,0,MEM_RELEASE);return 0;}
 ++used;return 1;
}
int yui_hook_call(unsigned char *site,const unsigned char expected[5],const unsigned char *prefix,unsigned prefix_len,void *target){return yui_hook_branch(site,expected,5,0,prefix,prefix_len,target);}
int yui_unhook_call(unsigned char *site){for(unsigned i=0;i<used;i++)if(records[i].site==site){struct Record *r=&records[i];if(memcmp(site,r->replacement,r->len)||write_code(site,r->orig,r->len)!=1)return 0;VirtualFree(r->relay,0,MEM_RELEASE);*r=records[--used];return 1;}return 0;}
static void rollback_to(unsigned start){while(used>start){if(!yui_unhook_call(records[used-1].site)){yui_log("FAIL: rollback of partial initialization; refusing to run");TerminateProcess(GetCurrentProcess(),0x59414902);return;}}}
static void init_mod(void){
 DWORD n=GetModuleFileNameW(NULL,exe_path,ARRCOUNT(exe_path));if(!n||n>=ARRCOUNT(exe_path)-64)return;
 wchar_t *slash=wcsrchr(exe_path,L'\\');if(!slash||_wcsicmp(slash+1,L"Yakuza3.exe"))return;
 size_t dir=(size_t)(slash-exe_path+1);wmemcpy(log_path,exe_path,dir);wcscpy(log_path+dir,L"YuiRuntime.log");
 wmemcpy(ini_path,exe_path,dir);wcscpy(ini_path+dir,L"YuiRuntime.ini");
 yui_log("YuiRuntime R3: initializing");
 if(!read_hash_expected(exe_path,expected_sha,19621168)){yui_log("BLOCKED: exact executable SHA256 mismatch; no hooks installed");return;}
 unsigned char *base=(unsigned char*)GetModuleHandleW(NULL);if(!base){yui_log("BLOCKED: executable base");return;}
 unsigned st=used; if(GetPrivateProfileIntW(L"Features",L"HUD",0,ini_path)==1){if(yui_hud_init(base))yui_log("HUD: initialized; runtime visual QA not yet confirmed");else{rollback_to(st);yui_log("HUD: declined/blocked; original remains");}}else yui_log("HUD: disabled");
 if(GetPrivateProfileIntW(L"Features",L"Buttons",0,ini_path)==1){ static const unsigned char expected_sprite[32]={0xe3,0xb4,0x6a,0x5e,0xbc,0xb9,0x29,0x2d,0xdc,0x22,0x98,0x0c,0x51,0x10,0x15,0xc0,0x50,0xdc,0xf6,0x1d,0xc3,0xf1,0x42,0x71,0xc9,0x4e,0xaa,0xbb,0x8f,0xbc,0xb5,0x20}; wchar_t sprite_path[32768];wmemcpy(sprite_path,exe_path,dir);wcscpy(sprite_path+dir,L"data\\2d\\sprite_en.par"); if(!read_hash_expected(sprite_path,expected_sprite,5568512))yui_log("Buttons: sprite SHA mismatch; blocked");else if(yui_buttons_init(base))yui_log("Buttons: initialized; runtime visual QA not yet confirmed");else yui_log("Buttons: declined/blocked; original remains");}else yui_log("Buttons: disabled");
 st=used;if(GetPrivateProfileIntW(L"Features",L"Name",0,ini_path)==1){if(yui_name_init(base))yui_log("Name: initialized; runtime visual QA not yet confirmed");else{rollback_to(st);yui_log("Name: declined/blocked; original remains");}}else yui_log("Name: disabled");
}
static BOOL CALLBACK initialize(PINIT_ONCE once,PVOID param,PVOID *context){(void)once;(void)param;(void)context; wchar_t path[32768];UINT n=GetSystemDirectoryW(path,ARRCOUNT(path));if(!n||n>ARRCOUNT(path)-32)return FALSE;wcscpy(path+n,L"\\dinput8.dll");real_dinput=LoadLibraryW(path);if(!real_dinput)return FALSE;wchar_t actual[32768];DWORD actual_n=GetModuleFileNameW(real_dinput,actual,ARRCOUNT(actual));if(!actual_n||actual_n>=ARRCOUNT(actual)||_wcsicmp(actual,path)){FreeLibrary(real_dinput);real_dinput=NULL;return FALSE;}init_mod();return TRUE;}
static INIT_ONCE once=INIT_ONCE_STATIC_INIT;
typedef HRESULT (WINAPI *InputCreate)(HINSTANCE,DWORD,REFIID,LPVOID*,LPVOID);
__declspec(dllexport) HRESULT WINAPI DirectInput8Create(HINSTANCE h,DWORD version,REFIID iid,LPVOID *out,LPVOID outer){if(!InitOnceExecuteOnce(&once,initialize,NULL,NULL))return E_FAIL;InputCreate fn=(InputCreate)(void*)GetProcAddress(real_dinput,"DirectInput8Create");if(!fn)return E_FAIL;return fn(h,version,iid,out,outer);}
BOOL WINAPI DllMain(HINSTANCE dll,DWORD reason,LPVOID reserved){(void)dll;(void)reserved;if(reason==DLL_PROCESS_ATTACH)DisableThreadLibraryCalls(dll);return TRUE;}
