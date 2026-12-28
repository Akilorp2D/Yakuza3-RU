#include "yui_name_model.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void) {
    const unsigned char *r=(const unsigned char*)"Анастасия";
    unsigned char out[12],dec[32];
    assert(encode_name(r,strlen((char*)r),out)==10);
    assert(valid_name(out,10)); assert(decode_name(out,dec)); assert(strcmp((char*)dec,"Анаст")==0);
    assert(previous_glyph(out,10)==8);
    assert(encode_name((const unsigned char*)"12AbC -!xyz",11,out)==11);
    assert(valid_name(out,11));assert(strcmp((char*)out,"12AbC -!xyz")==0);
    assert(previous_glyph(out,11)==10);
    assert(encode_name((const unsigned char*)"AБeЦёЁя",strlen("AБeЦёЁя"),out)==10);
    assert(valid_name(out,10));assert(decode_name(out,dec));assert(strcmp((char*)dec,"AБeЦёЁ")==0);
    for(unsigned c=0x410;c<=0x44f;c++){unsigned char t[2];assert(encode_glyph(c,t)==2);size_t i=0;assert(unmap_ru(read_utf8(t,2,&i))==c&&i==2);}
    for(unsigned c=0x401;c<=0x451;c+=0x50){unsigned char t[2];assert(encode_glyph(c,t)==2);size_t i=0;assert(unmap_ru(read_utf8(t,2,&i))==c&&i==2);}
    assert(encode_name((const unsigned char*)"Ａ🌈ßЯ",strlen("Ａ🌈ßЯ"),out)==2);
    assert(decode_name(out,dec));assert(strcmp((char*)dec,"Я")==0);
    unsigned char invalid[]={0xc0,0x80,0xe2,0x82,0,0};
    assert(encode_name(invalid,4,out)==0);
    for(unsigned n=0;n<12;n++){ memset(out,'A',12);out[n]=0;assert(valid_name(out,n));}
    puts("PASS: all 66 mapped Cyrillic glyphs, ASCII retention, UTF-8 boundaries, unsupported chars, byte limit, backspace.");
}
