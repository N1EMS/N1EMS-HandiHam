#include "pocsag_embedded.h"
#include <string.h>
/* The modem stamps each 32 ms half at interrupt time (up to +/- 2 ms).
 * Adjacent timestamps can differ by 4 ms without any lost PCM. */
#define PAGER_TIMESTAMP_TOLERANCE_US 4000
const char *hh_pager_status = "Pager OFF";
bool hh_pager_start(hh_pager_t *p,const hal_baseband_t *b,uint32_t baud,int16_t threshold,uint32_t cap,bool all,pocsag_cb cb,void *ctx){
 if(!p || p->active || !b || b->rx_channels!=1 || b->rx_rate_hz!=8000 || !b->rx_start || !b->rx_read || !b->rx_stop || !b->rx_time_us){hh_pager_status="Pager HAL";return false;}
 memset(p,0,sizeof *p);
 if(!pocsag_rx_init(&p->rx,b->rx_rate_hz,baud,threshold,cap,all,cb,ctx)){hh_pager_status="Pager decoder";return false;}
 if(!b->rx_start()){hh_pager_status="Pager start";return false;}
 p->bb=b;p->active=true;hh_pager_status="Pager RX";return true;
}
unsigned hh_pager_poll(hh_pager_t *p){
 if(!p || !p->active)return 0;
 unsigned total=0;
 for(unsigned i=0;i<4;i++){
  uint32_t t=p->bb->rx_time_us();
  uint16_t n=p->bb->rx_read(p->buffer,160);
  if(!n)break;
  int32_t delta=(int32_t)(t-p->next_us);
  if(p->clock_valid && (delta>PAGER_TIMESTAMP_TOLERANCE_US || delta< -PAGER_TIMESTAMP_TOLERANCE_US)){p->gaps++;pocsag_rx_gap(&p->rx);}
  p->next_us=t+125u*n;p->clock_valid=true;
  pocsag_rx_samples(&p->rx,p->buffer,n);total+=n;p->samples+=n;
 }
 return total;
}
void hh_pager_stop(hh_pager_t *p){
 if(!p || !p->active)return;
 hh_pager_status="Pager stopped";p->active=false;p->bb->rx_stop();pocsag_rx_gap(&p->rx);p->bb=0;
}
