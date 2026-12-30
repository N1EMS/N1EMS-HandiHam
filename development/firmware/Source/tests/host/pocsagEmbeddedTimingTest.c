// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include "pocsag_embedded.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define N 24000u
#define HALF 256u
static int16_t pcm[N];
static unsigned count, pos, phase, rate, received, lost_at;
static bool inv;
static uint32_t encode(uint32_t info) {
 uint32_t v=info<<10, rem=v;
 for(int i=30;i>=10;i--) if(rem&(1u<<i)) rem^=0x769u<<(i-10);
 uint32_t w=(v|rem)<<1; unsigned p=0;
 for(unsigned i=1;i<32;i++) p^=(w>>i)&1u;
 return w|p;
}
static void bit(unsigned b){
 phase+=8000; unsigned n=phase/rate; phase%=rate;
 assert(count+n<=N);
 for(unsigned i=0;i<n;i++) pcm[count++]=(b^inv)?1200:-1200;
}
static void word(uint32_t w){for(int i=31;i>=0;i--)bit((w>>i)&1u);}
static bool start(void){return true;}
static void stop(void){}
static uint32_t time_us(void){
 // 32 ms modem halves, alternating interrupt latency +/- 1.5 ms.
 if(pos==lost_at) pos+=HALF; // omit one complete modem half
 unsigned half=pos/HALF;
 return 100000u+125u*pos+(half%2?3000u:0u);
}
static uint16_t read_samples(int16_t *b,uint16_t max){
 unsigned n=count-pos, left=HALF-pos%HALF;
 if(n>left)n=left;
 if(n>max)n=max;
 memcpy(b,pcm+pos,n*sizeof *b);pos+=n;return n;
}
static const hal_baseband_t bb={
 .rx_rate_hz=8000,.rx_channels=1,.rx_start=start,.rx_stop=stop,
 .rx_read=read_samples,.rx_time_us=time_us
};
static void cb(void *ctx,uint32_t cap,unsigned fn,const uint8_t *d,unsigned bits,bool bad){
 (void)ctx;(void)fn;
 if(!bad){char text[20];pocsag_text(d,bits,false,text,sizeof text);
  assert(cap==0x123450u);assert(!strcmp(text,"HI"));received++;}
}
static void run(unsigned baud,bool inverted,bool gap){
 hh_pager_t pager={0};
 rate=baud; inv=inverted;count=pos=phase=received=0;
 lost_at=gap?HALF*3u:~0u;
 for(unsigned i=0;i<576;i++)bit(i&1u);
 word(0x7cd215d8u);
 word(encode((0x123450u/8u<<2)|3u));
 unsigned payload=0;const char *msg="HI";
 for(unsigned i=0;i<20;i++)payload=(payload<<1)|(i<14?((msg[i/7]>>(i%7))&1u):0u);
 word(encode((1u<<20)|payload));word(0x7a89c197u);
 for(unsigned i=3;i<16;i++)word(0x7a89c197u);
 word(0x7cd215d8u);
 assert(hh_pager_start(&pager,&bb,baud,0,0,true,cb,NULL));
 while(hh_pager_poll(&pager)){}
 printf("%u baud, invert=%u, lost-half=%u: messages=%u gaps=%u\n",baud,inverted,gap,received,pager.gaps);
 assert(received==1);assert(pager.gaps==(gap?1u:0u));
 hh_pager_stop(&pager);
}
int main(void){
 setbuf(stdout,NULL);
 const unsigned baud[]={1200,512,2400};
 for(unsigned i=0;i<3;i++)for(unsigned inv=0;inv<2;inv++)for(unsigned gap=0;gap<2;gap++)run(baud[i],inv,gap);
 puts("PASS embedded pager: timestamp jitter does not reset decoder; real sample loss does.");
 return 0;
}
