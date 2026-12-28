#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <openssl/sha.h>
#define MS __attribute__((ms_abi))
uint16_t exe_path[]={ 'C',':','\\','Y','a','k','u','z','a','3','.','e','x','e',0};
static const char*fname="../../combined_1_10/picture-symbolic-fixture.par";
MS int read_hash_expected(const uint16_t*p,const unsigned char*h,int64_t n){return 1;}
MS void *GetModuleHandleW(const uint16_t*p){return (void*)1;}
MS int seek(void*f,int64_t p,int64_t*r,uint32_t m){return !fseek(f,p,m);}
MS void *GetProcAddress(void*m,const char*n){return !strcmp(n,"SetFilePointerEx")?(void*)seek:0;}
MS void *CreateFileW(const uint16_t*p,uint32_t a,uint32_t b,void*c,uint32_t d,uint32_t e,void*f){FILE*h=fopen(fname,"rb");return h?h:(void*)-1;}
MS int ReadFile(void*f,void*b,uint32_t n,uint32_t*g,void*x){*g=fread(b,1,n,f);return 1;}
MS int GetFileSizeEx(void*f,int64_t*s){long p=ftell(f);fseek(f,0,SEEK_END);*s=ftell(f);fseek(f,p,SEEK_SET);return 1;}
MS int CloseHandle(void*f){return !fclose(f);}
MS void *GetProcessHeap(void){return (void*)1;}
MS void *HeapAlloc(void*h,uint32_t f,size_t n){return malloc(n);}
MS int HeapFree(void*h,uint32_t f,void*p){free(p);return 1;}
MS int BCryptOpenAlgorithmProvider(void**a,const uint16_t*b,const uint16_t*c,uint32_t d){*a=(void*)1;return 0;}
MS int BCryptGetProperty(void*a,const uint16_t*b,void*c,uint32_t d,uint32_t*e,uint32_t f){*(unsigned*)c=sizeof(SHA256_CTX);*e=4;return 0;}
MS int BCryptCreateHash(void*a,void**h,void*o,uint32_t n,void*s,uint32_t sn,uint32_t f){*h=o;return SHA256_Init(o)?0:-1;}
MS int BCryptHashData(void*h,const unsigned char*b,uint32_t n,uint32_t f){return SHA256_Update(h,b,n)?0:-1;}
MS int BCryptFinishHash(void*h,unsigned char*d,uint32_t n,uint32_t f){return SHA256_Final(d,h)?0:-1;}
MS int BCryptDestroyHash(void*h){return 0;}
MS int BCryptCloseAlgorithmProvider(void*a,uint32_t f){return 0;}
extern MS int verify_par_member(const char*,const char*,const unsigned char*,unsigned);
int main(int argc,char**argv){if(argc>1)fname=argv[1];unsigned char sh[]={0xc5,0x57,0xc0,0x29,0x1a,0x9a,0xfe,0xfe,0xa4,0x18,0x37,0x08,0xf3,0x6b,0x2e,0x7a,0x00,0xa2,0x99,0xe2,0xed,0x7f,0x07,0x10,0x06,0x51,0xe3,0xc5,0x54,0xa2,0xc2,0x82};int a=verify_par_member("data\\2d\\picture_en.par","2d_yk_mg_shoot_text.dds",sh,131200);if(a!=1){puts("exact fixture rejected");return 1;}sh[0]^=1;if(verify_par_member("data\\2d\\picture_en.par","2d_yk_mg_shoot_text.dds",sh,131200))return 2;sh[0]^=1;if(verify_par_member("data\\2d\\picture_en.par","2d_yk_mg_shoot_text.dds",sh,131199))return 3;if(verify_par_member("data\\2d\\picture_en.par","missing.dds",sh,131200))return 4;puts("Real PAR fixture exact member + 3 rejection checks PASS");}
