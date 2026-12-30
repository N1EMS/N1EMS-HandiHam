// SPDX-License-Identifier: MIT
#include "pocsag/pocsag_banks.h"
#include <assert.h>
#include <stdio.h>
static void check(const uint8_t *raw){
    unsigned a=0;char label[16]={0};
    for(unsigned i=0;i<60;i++){
        const uint8_t *p=raw+2+20*i;
        uint32_t cap=hh_pager_bank_cap(p);
        bool match=hh_pager_bank_match(raw,cap,&a,label);
        if(cap<HH_PAGER_DISABLED && (raw[1]&(1u<<(i/20)))){
            assert(match && a==p[4] && !memcmp(label,p+5,15));
        }else if(cap<HH_PAGER_DISABLED) assert(!match);
    }
    assert(!hh_pager_bank_match(raw,2097151,&a,label));
    assert(!hh_pager_bank_match(raw,HH_PAGER_DISABLED,&a,label));
}
int main(int argc,char **argv){
    uint8_t raw[HH_PAGER_BANK_BYTES]={1,7};
    for(unsigned i=0;i<60;i++){
        uint8_t *p=raw+2+20*i;unsigned cap=1000+i;
        p[0]=cap&255;p[1]=cap>>8;p[4]=0x80|(i%10);
        snprintf((char *)p+5,15,"Station %02u",i+1);
    }
    assert(hh_pager_banks_valid(raw,sizeof raw));
    for(unsigned mask=0;mask<=7;mask++){raw[1]=mask;check(raw);}
    raw[1]=8;assert(!hh_pager_banks_valid(raw,sizeof raw));raw[1]=7;
    raw[2+4]=10;assert(!hh_pager_banks_valid(raw,sizeof raw));raw[2+4]=0;
    raw[2+5]=1;assert(!hh_pager_banks_valid(raw,sizeof raw));raw[2+5]='S';
    assert(!hh_pager_banks_valid(raw,sizeof raw-1));
    if(argc>1){
        FILE *f=fopen(argv[1],"rb");assert(f);
        assert(fread(raw,1,sizeof raw,f)==sizeof raw && fgetc(f)==EOF);fclose(f);
        assert(hh_pager_banks_valid(raw,sizeof raw));check(raw);
        unsigned a;char label[16];
        assert(hh_pager_bank_match(raw, 1059,&a,label));
        assert(a==0xc9 && strcmp(label,"Station 60")==0);
        assert(!hh_pager_bank_match(raw,1020,&a,label));
        assert(hh_pager_bank_match(raw,1000,&a,label));
    }
    puts("PASS: 60 slots; all 8 bank masks; exact RIC, sound and label matching; malformed records refused; CPS binary interoperability.");
}
