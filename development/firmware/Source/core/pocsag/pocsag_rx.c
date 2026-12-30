#include "pocsag_rx.h"
#include <string.h>
bool pocsag_rx_init(pocsag_rx_t *r,uint32_t rate,uint32_t baud,int16_t threshold,uint32_t cap,bool all,pocsag_cb cb,void *ctx){
 if(!r || rate>192000 || (baud!=512 && baud!=1200 && baud!=2400) || rate<3*baud || cap>2097151)return false;
 memset(r,0,sizeof *r);r->rate=rate;r->baud=baud;r->threshold=threshold;
 pocsag_init(&r->decoder,cap,all,cb,ctx);return true;
}
void pocsag_rx_samples(pocsag_rx_t *r,const int16_t *s,unsigned n){
 for(unsigned i=0;i<n;i++){
  bool level=s[i]>=r->threshold;
  if(!r->seen || level!=r->level){r->phase=r->baud/2;r->seen=true;r->level=level;}
  else r->phase+=r->baud;
  if(r->phase>=r->rate)r->phase-=r->rate;
  /* Emit once when the sample clock crosses the symbol midpoint. */
  if(r->phase>=r->rate/2 && r->phase-r->rate/2<r->baud)pocsag_bit(&r->decoder,level);
 }
}
void pocsag_rx_gap(pocsag_rx_t *r){pocsag_gap(&r->decoder);r->seen=false;r->phase=0;}
