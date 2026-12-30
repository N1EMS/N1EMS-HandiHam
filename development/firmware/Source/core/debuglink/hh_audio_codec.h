/* HandiHam 24 kbps block ADPCM, independent 20 ms blocks. MIT. */
#ifndef HH_AUDIO_CODEC_H
#define HH_AUDIO_CODEC_H
#include <stdint.h>
#define HH_SAMPLES 160u
#define HH_FRAME 63u
static const int16_t hh_steps[89]={7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767};
static inline int hh_bound(int n,int lo,int hi){return n<lo?lo:n>hi?hi:n;}
static inline int hh_delta(int step,unsigned mag){return ((2*(int)mag+1)*step+2)/4;}
static inline int hh_next(int index,unsigned mag){static const int8_t adjustment[4]={-1,-1,2,6};return hh_bound(index+adjustment[mag],0,88);}
static inline void hh_encode(const int16_t *pcm,uint8_t *p,unsigned *history){
 int pred=pcm[0],index=(int)*history;
 p[0]=(uint8_t)pred;p[1]=(uint8_t)((uint16_t)pred>>8);p[2]=(uint8_t)index;
 unsigned bits=0,n=0,j=3;
 for(unsigned i=0;i<HH_SAMPLES;i++){
  int d=(int)pcm[i]-pred;unsigned sign=d<0?4u:0u;unsigned a=(unsigned)(d<0?-d:d);
  unsigned mag=a*2u/(unsigned)hh_steps[index];if(mag>3)mag=3;
  int delta=hh_delta(hh_steps[index],mag);pred=hh_bound(pred+(sign?-delta:delta),-32768,32767);index=hh_next(index,mag);
  bits|=(mag|sign)<<n;n+=3;if(n>=8){p[j++]=(uint8_t)bits;bits>>=8;n-=8;}
 }
 *history=(unsigned)index;
}
static inline int hh_decode(const uint8_t *p,int16_t *pcm){
 int pred=(int16_t)((uint16_t)p[0]|((uint16_t)p[1]<<8)),index=p[2];if(index>88)return 0;
 unsigned bits=0,n=0,j=3;
 for(unsigned i=0;i<HH_SAMPLES;i++){
  if(n<3){bits|=(unsigned)p[j++]<<n;n+=8;}
  unsigned c=bits&7u;bits>>=3;n-=3;unsigned mag=c&3u;
  int delta=hh_delta(hh_steps[index],mag);pred=hh_bound(pred+(c&4u?-delta:delta),-32768,32767);index=hh_next(index,mag);pcm[i]=(int16_t)pred;
 }
 return 1;
}
#endif
