// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#ifndef HH_POCSAG_BANKS_H
#define HH_POCSAG_BANKS_H
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
// Radio-wide POCSAG mode record, key 0x0a0b. One frequency/rate, three independently enabled banks.
#define HH_PAGER_BANK_KEY 0x0a0bu
#define HH_PAGER_BANKS 3u
#define HH_PAGER_BANK_SIZE 20u
#define HH_PAGER_SLOTS 60u
#define HH_PAGER_LABEL 15u
#define HH_PAGER_RECORD 20u
#define HH_PAGER_BANK_BYTES (2u + HH_PAGER_SLOTS * HH_PAGER_RECORD)
#define HH_PAGER_DISABLED 2097152u
static inline bool hh_pager_alert_valid(unsigned v) {
    return v<=9u || ((v & ~0xcfu)==0u && (v & 0x80u) && (v & 15u)<=9u);
}
static inline uint32_t hh_pager_bank_cap(const uint8_t *p) {
    return (uint32_t)p[0] | ((uint32_t)p[1]<<8) | ((uint32_t)p[2]<<16) | ((uint32_t)p[3]<<24);
}
static inline bool hh_pager_banks_valid(const uint8_t *raw, int len) {
    if (len != (int)HH_PAGER_BANK_BYTES || raw[0]!=1 || (raw[1]&~7u)) return false;
    for(unsigned i=0;i<HH_PAGER_SLOTS;i++){
        const uint8_t *p=raw+2+i*HH_PAGER_RECORD;
        if(hh_pager_bank_cap(p)>HH_PAGER_DISABLED || !hh_pager_alert_valid(p[4])) return false;
        bool end=false;
        for(unsigned j=0;j<HH_PAGER_LABEL;j++){
            unsigned c=p[5+j];
            if(!c)end=true;
            else if(end || c<32 || c>126)return false;
        }
    }
    return true;
}
// Match lowest enabled bank/slot; copy label as a NUL-terminated string.
static inline bool hh_pager_bank_match(const uint8_t *raw,uint32_t cap,unsigned *alert,char label[HH_PAGER_LABEL+1]){
    if(cap>=HH_PAGER_DISABLED)return false;
    for(unsigned i=0;i<HH_PAGER_SLOTS;i++){
        if(!(raw[1] & (1u<<(i/HH_PAGER_BANK_SIZE))))continue;
        const uint8_t *p=raw+2+i*HH_PAGER_RECORD;
        if(hh_pager_bank_cap(p)!=cap)continue;
        *alert=p[4];memcpy(label,p+5,HH_PAGER_LABEL);label[HH_PAGER_LABEL]=0;
        return true;
    }
    return false;
}
#endif
