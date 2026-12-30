// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include "pocsag/pocsag.h"
#include "pocsag/pocsag_rx.h"
#include "pocsag/pocsag_config.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#define CAP_A 0x123450u
#define CAP_B 0x123458u
#define SYNC 0x7cd215d8u
#define IDLE 0x7a89c197u
typedef struct {
 pocsag_rx_t rx;
 int16_t block[160];
 unsigned count, phase, baud;
 unsigned total, tones, damaged, text;
 pocsag_format_t format;
 bool invert;
 uint32_t caps[4];
} test_t;
static uint32_t encode(uint32_t info)
{
 uint32_t v=info<<10,rem=v;
 for (int i=30;i>=10;--i) if(rem&(UINT32_C(1)<<i)) rem^=UINT32_C(0x769)<<(i-10);
 uint32_t w=(v|rem)<<1;
 unsigned p=0;
 for(unsigned i=1;i<32;i++) p^=(w>>i)&1u;
 return w|p;
}
static void cb(void *ctx,uint32_t cap,unsigned fn,const uint8_t *data,unsigned bits,bool bad)
{
 test_t *t=ctx;
 (void)fn;
 assert(t->total<4);
 t->caps[t->total++]=cap;
 if(pocsag_tone_page(bits,bad))t->tones++;
 else if(bad)t->damaged++;
 else {
  char msg[16];pocsag_message_text(data,bits,fn,t->format,msg,sizeof msg);
  assert(!strcmp(msg,"HI"));t->text++;
 }
}
static void flush(test_t *t)
{
 if(t->count)pocsag_rx_samples(&t->rx,t->block,t->count);
 t->count=0;
}
static void bit(test_t *t,unsigned b)
{
 // Fractional 8 kHz sample clock, variable number of samples per symbol.
 // This tests the production PCM slicer instead of calling pocsag_bit only.
 t->phase+=8000u;
 unsigned n=t->phase/t->baud;t->phase%=t->baud;
 for(unsigned i=0;i<n;i++){
  t->block[t->count++]=(b^t->invert)?1200:-1200;
  if(t->count==160)flush(t);
 }
}
static void word(test_t *t,uint32_t w)
{
 for(int i=31;i>=0;--i)bit(t,(w>>i)&1u);
}
static void init(test_t *t,unsigned baud,bool invert,bool all,unsigned phase)
{
 memset(t,0,sizeof *t);t->baud=baud;t->invert=invert;t->phase=phase;
 assert(pocsag_rx_init(&t->rx,8000,baud,0,CAP_A,all,cb,t));
 for(unsigned i=0;i<576;i++)bit(t,i&1u);
 word(t,SYNC);
}
static void tone_test(unsigned baud,bool invert,unsigned phase,bool all)
{
 test_t t;init(&t,baud,invert,all,phase);
 // Both arbitrary RICs share frame 0, first ends on the next valid address.
 word(&t,encode(((CAP_A/8u)<<2)|0u));
 word(&t,encode(((CAP_B/8u)<<2)|3u));
 word(&t,IDLE);
 for(unsigned i=3;i<16;i++)word(&t,IDLE);
 word(&t,SYNC);flush(&t);
 assert(t.rx.decoder.locked);
 assert(t.total==(all?2u:1u) && t.tones==t.total && !t.damaged && !t.text);
 assert(t.caps[0]==CAP_A);
 if(all)assert(t.caps[1]==CAP_B);
}
static void bad_test(unsigned baud,bool invert,unsigned phase)
{
 test_t t;init(&t,baud,invert,true,phase);
 word(&t,encode(((CAP_A/8u)<<2)|3u));flush(&t);
 pocsag_rx_gap(&t.rx);
 assert(t.total==1 && t.damaged==1 && !t.tones);
}
static void text_test(unsigned baud,bool invert,unsigned phase,unsigned fn)
{
 test_t t;init(&t,baud,invert,true,phase);
 t.format=fn==0?POCSAG_FORMAT_ALPHA:POCSAG_FORMAT_DEFAULT;
 word(&t,encode(((CAP_A/8u)<<2)|fn));
 uint32_t payload=0;const char *p="HI";
 for(unsigned i=0;i<20;i++)payload=(payload<<1)|(i<14?((p[i/7]>>(i%7))&1u):0u);
 word(&t,encode((1u<<20)|payload));word(&t,IDLE);
 for(unsigned i=3;i<16;i++)word(&t,IDLE);
 word(&t,SYNC);flush(&t);
 assert(t.total==1 && t.text==1 && !t.tones && !t.damaged);
}
static void format_test(void)
{
 // Actual numeric-rendered 512 baud preview, reconstructed from wrapped lines.
 const char *digits="0123456789*U -)(";
 const char *garbled="4 07*9-9701 07*381 041)*3-(--)03-3-3601-U 37*380)1)37914669(";
 uint8_t data[POCSAG_MAX_BITS/8]={0};
 unsigned bits=0;
 for(const char *s=garbled;*s;s++){
  const char *d=strchr(digits,*s);assert(d);
  unsigned n=(unsigned)(d-digits);
  for(unsigned j=0;j<4;j++,bits++)data[bits/8]|=((n>>j)&1u)<<(7u-bits%8u);
 }
 // 13001 (0x32c9); F0 alpha, F1 numeric, F2 tone, F3 legacy default.
 uint8_t formats[]={1,0xc9,0x32,0,0x39};
 assert(pocsag_formats_valid(formats,sizeof formats));
 assert(!pocsag_formats_valid(formats,sizeof formats-1));
 assert(pocsag_format_for(formats,sizeof formats,13002,0)==POCSAG_FORMAT_DEFAULT);
 char text[150];
 pocsag_message_text(data,bits,0,POCSAG_FORMAT_DEFAULT,text,sizeof text);
 assert(!strcmp(text,garbled));
 pocsag_message_text(data,bits,0,pocsag_format_for(formats,sizeof formats,13001,0),text,sizeof text);
 assert(!strcmp(text,"Daily 08:00 automatic test page fr"));
 pocsag_message_text(data,bits,3,POCSAG_FORMAT_DEFAULT,text,sizeof text);
 assert(!strcmp(text,"Daily 08:00 automatic test page fr"));
 assert(pocsag_format_for(formats,sizeof formats,13001,1)==POCSAG_FORMAT_NUMERIC);
 assert(pocsag_message_text(data,bits,2,pocsag_format_for(formats,sizeof formats,13001,2),text,sizeof text)==0 && !text[0]);
 uint8_t duplicate[]={1,0xc9,0x32,0,1,0xc9,0x32,0,2};
 assert(!pocsag_formats_valid(duplicate,sizeof duplicate));
 printf("PASS: actual 512-baud garbled preview restores Daily test page; per-function and legacy formats.\n");
}
int main(void)
{
 format_test();
 assert(pocsag_config_baud(0)==1200);
 assert(pocsag_config_baud(2)==2400);
 assert(pocsag_config_baud(32)==512);
 assert(pocsag_config_baud(34)==0);
 for(unsigned f=0;f<256;f++){
  bool rate=(f&34u)!=34u;
  assert(pocsag_config_valid(f,5)==(rate && !(f&~99u)));
  assert(pocsag_config_valid(f,51)==(rate && !(f&~127u)));
  assert(!pocsag_config_valid(f,6));
 }
 const unsigned rates[]={512,1200,2400};
 for(unsigned i=0;i<3;i++)for(unsigned inv=0;inv<2;inv++)for(unsigned phase=0;phase<4;phase++){
  unsigned b=rates[i], p=phase*b/4u;
  tone_test(b,inv,p,true);tone_test(b,inv,p,false);text_test(b,inv,p,3);text_test(b,inv,p,0);bad_test(b,inv,p);
 }
 puts("PASS RC1: 5/51-byte flags, 512/1200/2400 actual 8 kHz PCM, both polarities and four clock phases, all-RIC tone-only, selective filtering, text, and interrupted address rejection.");
}
