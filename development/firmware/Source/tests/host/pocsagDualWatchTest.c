// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include "pocsag/pocsag.h"
#include "pocsag/pocsag_watch.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned received;
static void message(void *ctx, uint32_t cap, unsigned fn, const uint8_t *data,
                    unsigned bits, bool bad)
{
 (void)ctx;
 char text[16];
 assert(!bad && cap == 123458u && fn == 3u);
 pocsag_text(data,bits,false,text,sizeof text);
 assert(!strcmp(text,"HI"));
 received++;
}
static void word(pocsag_t *d, uint32_t w)
{
 for (int i=31;i>=0;i--) pocsag_bit(d,(w>>i)&1u);
}
static uint32_t encode(uint32_t info)
{
 uint32_t v=info<<10, rem=v;
 for(int i=30;i>=10;i--) if(rem&(UINT32_C(1)<<i)) rem^=UINT32_C(0x769)<<(i-10);
 uint32_t w=(v|rem)<<1; unsigned p=0;
 for(unsigned i=1;i<32;i++) p^=(w>>i)&1u;
 return w|p;
}
static void test(unsigned baud)
{
 pocsag_t d;
 pocsag_init(&d,123458u,false,message,NULL);
 // Preamble starts late in a visit, near the old 650ms cutoff.
 uint32_t start=600;
 for(unsigned i=0;i<576;i++) {
  pocsag_bit(&d,i&1u);
  unsigned age=start+i*1000u/baud;
  assert(pocsag_dual_hold(baud,age,d.locked,d.syncs!=0,
    false,d.preamble_seen,d.preamble_seen?(i-23u)*1000u/baud:0));
 }
 word(&d,UINT32_C(0x7cd215d8)); assert(d.locked);
 assert(pocsag_dual_hold(baud,2000,true,true,false,false,0));
 for(unsigned i=0;i<4;i++) word(&d,UINT32_C(0x7a89c197));
 word(&d,encode((123458u/8u)<<2|3u));
 uint32_t payload=0;
 const char *text="HI";
 for(unsigned i=0;i<20;i++) payload=(payload<<1)|(i<14?((text[i/7]>>(i%7))&1u):0u);
 word(&d,encode((1u<<20)|payload));
 word(&d,UINT32_C(0x7a89c197));
 for(unsigned i=7;i<16;i++) word(&d,UINT32_C(0x7a89c197));
 word(&d,0); assert(!d.locked);
 assert(!pocsag_dual_hold(baud,2000,false,true,false,true,100));
 assert(!pocsag_dual_hold(baud,2500,false,false,true,true,1));
 assert(!pocsag_dual_hold(baud,650,false,false,false,false,0));
}
int main(void)
{
 test(512);test(1200);test(2400);assert(received==3);
 puts("POCSAG dual-watch: late preamble, sync, RIC/text, bounded noise and resume passed at 512/1200/2400 baud.");
 return 0;
}
