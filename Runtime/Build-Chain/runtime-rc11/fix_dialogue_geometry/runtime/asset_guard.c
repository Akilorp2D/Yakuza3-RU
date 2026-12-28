/* Exact asset guards; uses only existing loader's imported APIs plus SetFilePointerEx.
   No file writes or temporary files. uint16_t for Windows WCHAR. */
#include <stdint.h>
#include <stddef.h>
extern uint16_t exe_path[];
extern int read_hash_expected(const uint16_t*,const unsigned char*,int64_t);
extern void *GetModuleHandleW(const uint16_t *);
extern void *GetProcAddress(void *,const char *);
extern void *CreateFileW(const uint16_t*,uint32_t,uint32_t,void*,uint32_t,uint32_t,void*);
extern int ReadFile(void*,void*,uint32_t,uint32_t*,void*);
extern int GetFileSizeEx(void*,int64_t*);
extern int CloseHandle(void*);
extern void *GetProcessHeap(void);
extern void *HeapAlloc(void*,uint32_t,size_t);
extern int HeapFree(void*,uint32_t,void*);
extern int BCryptOpenAlgorithmProvider(void**,const uint16_t*,const uint16_t*,uint32_t);
extern int BCryptGetProperty(void*,const uint16_t*,void*,uint32_t,uint32_t*,uint32_t);
extern int BCryptCreateHash(void*,void**,void*,uint32_t,void*,uint32_t,uint32_t);
extern int BCryptHashData(void*,const unsigned char*,uint32_t,uint32_t);
extern int BCryptFinishHash(void*,unsigned char*,uint32_t,uint32_t);
extern int BCryptDestroyHash(void*);
extern int BCryptCloseAlgorithmProvider(void*,uint32_t);
typedef int (*Seek)(void*,int64_t,int64_t*,uint32_t);
static const uint16_t kernel[]={107,101,114,110,101,108,51,50,46,100,108,108,0};
static const uint16_t sha_name[]={'S','H','A','2','5','6',0};
static const uint16_t obj_name[]={'O','b','j','e','c','t','L','e','n','g','t','h',0};
static uint32_t be32(const unsigned char *p){return ((uint32_t)p[0]<<24)|((uint32_t)p[1]<<16)|((uint32_t)p[2]<<8)|p[3];}
static int eq(const unsigned char *a,const unsigned char*b,unsigned n){for(unsigned i=0;i<n;++i)if(a[i]!=b[i])return 0;return 1;}
static int path_of(uint16_t out[512],const char*rel){
 unsigned n=0,last=0;
 while(n<480 && exe_path[n]){if(exe_path[n]=='\\'||exe_path[n]=='/')last=n+1;out[n]=exe_path[n];++n;}
 if(n==480||!last)return 0;
 for(unsigned i=0;rel[i];++i){if(last+i>=511)return 0;out[last+i]=(uint16_t)(unsigned char)rel[i];if(rel[i+1]==0){out[last+i+1]=0;return 1;}}
 return 0;
}
int verify_asset(const char*rel,const unsigned char *hash,int64_t size){
 uint16_t path[512];
 return path_of(path,rel)&&read_hash_expected(path,hash,size);
}
static int read_exact(void*h,unsigned char*p,unsigned n){
 uint32_t got=0;return ReadFile(h,p,n,&got,0)&&got==n;
}
static int verify_range(void*h,unsigned size,const unsigned char *want){
 void *alg=0,*hash=0,*obj=0,*buf=0,*heap=GetProcessHeap();unsigned objlen=0,got=0;
 unsigned char digest[32];int ok=0;
 if(!heap||BCryptOpenAlgorithmProvider(&alg,sha_name,0,0)<0)goto done;
 if(BCryptGetProperty(alg,obj_name,&objlen,4,&got,0)<0||got!=4||!objlen||objlen>65536)goto done;
 obj=HeapAlloc(heap,0,objlen);buf=HeapAlloc(heap,0,65536);if(!obj||!buf)goto done;
 if(BCryptCreateHash(alg,&hash,obj,objlen,0,0,0)<0)goto done;
 while(size){unsigned n=size>65536?65536:size;if(!read_exact(h,buf,n)||BCryptHashData(hash,buf,n,0)<0)goto done;size-=n;}
 if(BCryptFinishHash(hash,digest,32,0)<0)goto done;
 ok=eq(digest,want,32);
 done:
 if(hash)BCryptDestroyHash(hash);if(obj)HeapFree(heap,0,obj);if(buf)HeapFree(heap,0,buf);if(alg)BCryptCloseAlgorithmProvider(alg,0);
 return ok;
}
int verify_par_member(const char*relative,const char*leaf,const unsigned char *want,unsigned raw_size){
 uint16_t path[512];if(!path_of(path,relative)||!raw_size||raw_size>64*1024*1024)return 0;
 void*k=GetModuleHandleW(kernel);if(!k)return 0;
 Seek seek=(Seek)GetProcAddress(k,"SetFilePointerEx");if(!seek)return 0;
 void*h=CreateFileW(path,0x80000000u,1,0,3,0x80,0);if(h==(void*)(intptr_t)-1||!h)return 0;
 unsigned char header[64];int64_t fs=0;int ok=0;
 if(!GetFileSizeEx(h,&fs)||fs<32||!read_exact(h,header,32))goto done;
 if(!eq(header,(const unsigned char*)"PARC\x02\x01",6))goto done;
 unsigned d=be32(header+16),dofs=be32(header+20),n=be32(header+24),nofs=be32(header+28);
 if(!d||!n||d>10000||n>10000||dofs!=(d+n)*64+32||nofs!=d*32+dofs||(int64_t)nofs+n*32>fs)goto done;
 unsigned hit=0,idx=0,length=0;while(length<64&&leaf[length])++length;if(length==64)goto done;
 if(!seek(h,32+(int64_t)d*64,0,0))goto done;
 for(unsigned i=0;i<n;++i){if(!read_exact(h,header,64))goto done;if(!header[length]&&eq(header,(const unsigned char*)leaf,length)){idx=i;++hit;}}
 if(hit!=1||!seek(h,nofs+(int64_t)idx*32,0,0)||!read_exact(h,header,32))goto done;
 unsigned flags=be32(header),length_raw=be32(header+4),packed=be32(header+8),offset=be32(header+12);
 unsigned stored=flags&0x80000000u?packed:length_raw;
 if(stored!=raw_size||offset<nofs+n*32||(int64_t)offset+stored>fs||!seek(h,offset,0,0))goto done;
 ok=verify_range(h,stored,want);
 done:CloseHandle(h);return ok;
}
