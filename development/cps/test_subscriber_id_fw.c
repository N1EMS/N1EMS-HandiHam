#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "config.h"
#include "p25/p25_codeplug.h"
#include "codeplug/codeplug_records.h"
#include "codeplug/codeplug_tag.h"
static uint8_t raw[8];
static int rawlen;
int codeplug_mode_settings(uint8_t kind,uint8_t *buf,uint16_t cap){
    assert(kind==CODEPLUG_KIND_P25 && kind==2);
    if(rawlen<0)return -1;
    memcpy(buf,raw,cap<(uint16_t)rawlen?cap:(uint16_t)rawlen);
    return rawlen;
}
uint32_t codeplug_dmr_id(void){return 1234567;}
int codeplug_tag_params(uint16_t number,const channel_t *ch,uint8_t *buf,uint16_t cap){
    (void)number;(void)ch;assert(cap>=8);memset(buf,0,8);return 8;
}
uint16_t codeplug_channel_talk_contact(const channel_t *ch){return ch->contact;}
bool codeplug_contact(uint16_t n,contact_t *out){(void)n;(void)out;return false;}
int main(int argc,char **argv){
    assert(argc==2);FILE *f=fopen(argv[1],"rb");assert(f);
    rawlen=fread(raw,1,4,f);fclose(f);
    assert(rawlen==4);
    assert(p25_radio_unit_id(1234567)==7654321);
    channel_t ch={0};ch.kind=CODEPLUG_KIND_P25; p25_conv_cfg_t cfg;
    assert(p25_conv_load(1,&ch,&cfg)&&cfg.unit_id==7654321);
    ch.dmr_id=2222222;assert(p25_conv_load(1,&ch,&cfg)&&cfg.unit_id==2222222);
    ch.dmr_id=0;rawlen=-1;assert(p25_conv_load(1,&ch,&cfg)&&cfg.unit_id==1234567);
    puts("PASS: exact firmware conventional P25 ID loader, global ID, DMR fallback, per-channel override.");
}
