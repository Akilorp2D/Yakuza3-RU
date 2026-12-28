#ifndef YUI_NAME_MODEL_H
#define YUI_NAME_MODEL_H
#include <stdint.h>
#include <stddef.h>

#define YUI_NAME_CAP 12u
#define YUI_NAME_MAX (YUI_NAME_CAP-1u)

static const unsigned char glyph_map[64] = { 0xf8, 0xe5, 0xce, 0xc2, 0xc7, 0xcc, 0xda, 0xe7, 0xca, 0xe4, 0xa4, 0xfa, 0xdc, 0xc9, 0xea, 0xc8, 0xe1, 0xe0, 0xcb, 0xe8, 0xde, 0xeb, 0xf5, 0xe2, 0xd9, 0xdb, 0xdd, 0xd1, 0xa3, 0xe3, 0xd0, 0xcf, 0xee, 0xfb, 0xed, 0xd5, 0xe9, 0xcd, 0xf0, 0xc0, 0xc6, 0xd4, 0xa7, 0xf1, 0xf9, 0xc5, 0xfe, 0xd3, 0xa2, 0xfd, 0xd2, 0xec, 0xf6, 0xa1, 0xd6, 0xc4, 0xf3, 0xf4, 0xf2, 0xdf, 0xc3, 0xe6, 0xa6, 0xc1 };
static unsigned char map_ru(unsigned c) {
    if (c >= 0x410 && c<=0x44f) return glyph_map[c-0x410];
    if (c==0x401) return 0xff;
    if (c==0x451) return 0xfc;
    return 0;
}
static unsigned unmap_ru(unsigned c) {
    if (c==0xff) return 0x401;
    if (c==0xfc) return 0x451;
    for (unsigned i=0;i<64;i++) if (glyph_map[i]==c) return 0x410+i;
    return 0;
}
static int ascii_ok(unsigned c) {
    if ((c>='A'&&c<='Z')||(c>='a'&&c<='z')||(c>='0'&&c<='9')) return 1;
    const unsigned char allowed[] = "-_ !?:'()[]<>{}.,\"";
    for(unsigned i=0;i<sizeof(allowed)-1;++i) if(c==allowed[i]) return 1;
    return 0;
}
static size_t read_z(const unsigned char *p,size_t cap) {
    size_t i=0; while(i<cap && p[i]) ++i; return i;
}
static unsigned read_utf8(const unsigned char *s,size_t n,size_t *i) {
    unsigned c=s[(*i)++];
    if(c<0x80) return c;
    unsigned k=(c>=0xc2&&c<=0xdf)?1:(c>=0xe0&&c<=0xef)?2:(c>=0xf0&&c<=0xf4)?3:0;
    if (!k || *i+k>n) return 0xffffffffu;
    unsigned v=c&((1u<<(6-k))-1u);
    for(unsigned j=0;j<k;j++){
        unsigned b=s[*i]; if((b&0xc0)!=0x80)return 0xffffffffu;
        ++*i; v=(v<<6)|(b&63);
    }
    if((k==1&&v<0x80)||(k==2&&v<0x800)||(k==3&&v<0x10000)||
       (v>=0xd800&&v<=0xdfff)||v>0x10ffff) return 0xffffffffu;
    return v;
}
/* Returns 0 (unsupported), 1 or 2 (complete encoded bytes). */
static unsigned encode_glyph(unsigned c,unsigned char out[2]) {
    if(ascii_ok(c)){out[0]=(unsigned char)c;return 1;}
    unsigned v=map_ru(c); if(!v)return 0;
    out[0]=(unsigned char)(0xc0|(v>>6));out[1]=(unsigned char)(0x80|(v&63));return 2;
}
/* Accept only supported whole glyphs, stop at first character which cannot fit.
   Ignore unsupported symbols like the original Steam filter. */
static size_t encode_name(const unsigned char *in,size_t n,unsigned char out[YUI_NAME_CAP]) {
    size_t w=0,i=0;
    while(i<n&&in[i]){
        unsigned c=read_utf8(in,n,&i);unsigned char tmp[2];unsigned m=encode_glyph(c,tmp);
        if(!m)continue;
        if(w+m>YUI_NAME_MAX)break;
        for(unsigned j=0;j<m;j++)out[w++]=tmp[j];
    }
    for(size_t j=w;j<YUI_NAME_CAP;j++)out[j]=0;
    return w;
}
/* Decode a stored encoded glyph name for the Steam-native Unicode keyboard. */
static int decode_name(const unsigned char *in,unsigned char out[32]) {
    size_t n=read_z(in,YUI_NAME_CAP);if(n>=YUI_NAME_CAP)return 0;
    size_t w=0,i=0;
    while(i<n){
        unsigned c=read_utf8(in,n,&i);
        if(ascii_ok(c)){out[w++]=(unsigned char)c;continue;}
        unsigned u=unmap_ru(c);if(!u)return 0;
        out[w++]=(unsigned char)(0xc0|(u>>6));out[w++]=(unsigned char)(0x80|(u&63));
    }
    out[w]=0;return 1;
}
static int valid_name(const unsigned char *in,size_t n) {
    if(n>YUI_NAME_MAX||in[n])return 0;
    for(size_t i=0;i<n;){
        unsigned c=read_utf8(in,n,&i);
        if(!ascii_ok(c)&&!unmap_ru(c))return 0;
    }
    return 1;
}
/* Native editor records BYTE position, so restore a complete UTF-8 unit. */
static size_t previous_glyph(const unsigned char *in,size_t n){
    if(n==0||n>YUI_NAME_MAX)return n;
    size_t i=n-1;
    while(i>0&&(in[i]&0xc0)==0x80)--i;
    return i;
}
#endif
