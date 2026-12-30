/* Included by debuglink.c; host task and audio task share bounded queues. */
#include "hh_audio_codec.h"
#include "hh_audio.h"
#include "FreeRTOS.h"
#include "task.h"
#define HH_Q 4u
typedef struct {uint8_t frames[HH_Q][HH_FRAME];unsigned head,tail,count;} hh_queue_t;
static hh_queue_t hh_rxq,hh_txq;
static unsigned hh_flags,hh_epoch,hh_index;
static uint32_t hh_frames,hh_delivered,hh_peak;
static uint32_t hh_rx_until,hh_tx_until,hh_last_push;
static int16_t hh_mic_pcm[HH_SAMPLES];
static bool hh_starved,hh_mic_started,hh_fm_ptt_down;
static bool hh_alive(uint32_t deadline,uint32_t now);
unsigned hh_fm_flags(void){
 uint32_t now=hal_millis();unsigned f=0;
 taskENTER_CRITICAL();
 if((hh_flags&1u)&&hh_alive(hh_rx_until,now))f|=1u;
 if((hh_flags&2u)&&hh_alive(hh_tx_until,now)&&!hh_starved)f|=2u;
 taskEXIT_CRITICAL();return f;
}

static bool hh_alive(uint32_t deadline,uint32_t now){return (int32_t)(deadline-now)>0;}
bool hh_fm_requested(void){taskENTER_CRITICAL();bool v=hh_fm_ptt_down;taskEXIT_CRITICAL();return v;}
void hh_fm_ptt(bool on){taskENTER_CRITICAL();hh_fm_ptt_down=on&&(hh_flags&2u);taskEXIT_CRITICAL();}
void hh_fm_fail(void){taskENTER_CRITICAL();hh_fm_ptt_down=false;hh_starved=true;taskEXIT_CRITICAL();(void)input_inject_ptt(false,0);}
unsigned hh_fm_pending(void){taskENTER_CRITICAL();unsigned n=hh_txq.count;taskEXIT_CRITICAL();return n;}
static bool hh_push(hh_queue_t *q,const uint8_t *f){
 if(q->count>=HH_Q)return false;
 memcpy(q->frames[q->head],f,HH_FRAME);q->head=(q->head+1u)%HH_Q;q->count++;return true;
}
static bool hh_pop(hh_queue_t *q,uint8_t *f){
 if(!q->count)return false;
 memcpy(f,q->frames[q->tail],HH_FRAME);q->tail=(q->tail+1u)%HH_Q;q->count--;return true;
}
void hh_audio_rx(const int16_t *spk){
 uint32_t now=hal_millis();unsigned epoch,idx;uint8_t frame[HH_FRAME];
 taskENTER_CRITICAL();bool enabled=(hh_flags&1u)&&hh_alive(hh_rx_until,now);epoch=hh_epoch;idx=hh_index;taskEXIT_CRITICAL();
 if(!enabled)return;
 uint32_t peak=0;for(unsigned i=0;i<HH_SAMPLES;i++){int32_t v=spk[i];uint32_t a=(uint32_t)(v<0?-v:v);if(a>peak)peak=a;}
 hh_encode(spk,frame,&idx);
 taskENTER_CRITICAL();if(epoch==hh_epoch&&(hh_flags&1u)){
  if(hh_rxq.count==HH_Q){hh_rxq.tail=(hh_rxq.tail+1u)%HH_Q;hh_rxq.count--;}
  (void)hh_push(&hh_rxq,frame);hh_index=idx;hh_frames++;hh_peak=peak;
 }taskEXIT_CRITICAL();
}
const int16_t *hh_audio_mic(const int16_t *mic){
 uint8_t frame[HH_FRAME];uint32_t now=hal_millis();bool starve=false,got=false,session;
 taskENTER_CRITICAL();session=(hh_flags&2u)&&hh_alive(hh_tx_until,now);
 if(session){if(!hh_mic_started){hh_mic_started=true;hh_last_push=now;}got=hh_pop(&hh_txq,frame);if(!got&&(uint32_t)(now-hh_last_push)>600u&&!hh_starved){hh_starved=true;starve=true;}}
 taskEXIT_CRITICAL();
 if(!session)return mic;
 if(starve)(void)input_inject_ptt(false,0); /* lost PC audio fails closed */
 if(!got||!hh_decode(frame,hh_mic_pcm))memset(hh_mic_pcm,0,sizeof hh_mic_pcm);
 return hh_mic_pcm;
}
static size_t hh_cmd_audio(const uint8_t *req,uint16_t len,uint8_t *out,size_t cap){
 if(!len)return status_only(out,DL_ST_BAD_ARG);
 uint32_t now=hal_millis();unsigned op=req[0];
 if(op==0&&len==1&&cap>=5){out[0]=DL_ST_OK;memcpy(out+1,
#if CONFIG_DEBUGLINK && CONFIG_APRS_AFSK && CONFIG_APRS_RX && CONFIG_DMR
 "HH\2\r",
#else
 "HH\1\r",
#endif
 4);return 5;}
 if(op==1&&len==2&&req[1]<=3u){
  radio_get_view(&hostlink_view);
  unsigned mode=hostlink_view.ch.mode;
  if(req[1]&&(hostlink_view.hotspot||!(mode==RADIO_MODE_DMR||mode==RADIO_MODE_NXDN||mode==RADIO_MODE_YSF||mode==RADIO_MODE_P25
#if CONFIG_DEBUGLINK && CONFIG_APRS_AFSK && CONFIG_APRS_RX && CONFIG_DMR
 ||mode==RADIO_MODE_FM
#endif
 )))return status_only(out,DL_ST_REFUSED);
  if((req[1]&2u)&&hostlink_view.state!=RS_IDLE)return status_only(out,DL_ST_REFUSED);
  taskENTER_CRITICAL();
  bool release=(hh_flags&2u)&&!(req[1]&2u);
  hh_fm_ptt_down=false;hh_flags=req[1];hh_frames=hh_delivered=hh_peak=0;hh_epoch++;hh_index=20;hh_rxq.count=hh_rxq.head=hh_rxq.tail=0;hh_txq.count=hh_txq.head=hh_txq.tail=0;
  hh_rx_until=now+1500u;hh_tx_until=now+4000u;hh_last_push=now;hh_starved=false;hh_mic_started=false;
  taskEXIT_CRITICAL();if(release)(void)input_inject_ptt(false,0);
  return status_only(out,DL_ST_OK);
 }
 if(op==2&&len==1+HH_FRAME&&req[3]<=88){
  taskENTER_CRITICAL();bool enabled=(hh_flags&2u)&&hh_alive(hh_tx_until,now)&&!hh_starved;
  bool ok=enabled&&hh_push(&hh_txq,req+1);
  if(ok){hh_tx_until=now+4000u;hh_last_push=now;}taskEXIT_CRITICAL();
  return status_only(out,ok?DL_ST_OK:enabled?DL_ST_BUSY:DL_ST_REFUSED);
 }
 if((op==4||op==6)&&len==1&&cap>=(op==6?32u:28u)){
  radio_get_view(&hostlink_view);const radio_view_t *v=&hostlink_view;
  memset(out,0,28);out[0]=DL_ST_OK;out[1]=(uint8_t)v->state;out[2]=(uint8_t)v->ch.mode;out[3]=v->hotspot;
  put16(out+4,(uint16_t)v->rssi_dbm);put32(out+6,v->ch.tx_hz);put32(out+10,v->ch.rx_hz);
#if CONFIG_DMR
  put32(out+14,v->dmr.target_id);out[18]=v->dmr.target_private;
  put32(out+19,v->dmr.call.src);put32(out+23,v->dmr.call.dst);out[27]=v->dmr.call.group;
#endif
  if(op==6){
#if CONFIG_DMR
   put32(out+28,hh_dmr_tx_count());
#else
   put32(out+28,0);
#endif
   return 32;
  }
  return 28;
 }
 if(op==5&&len==1&&cap>=25){
  uint32_t owner=0,halves=0,dropped=0;
#if CONFIG_DEBUGLINK && CONFIG_APRS_AFSK && CONFIG_APRS_RX && CONFIG_DMR
  hrc_hh_rx_diag(&owner,&halves,&dropped);
#endif
  taskENTER_CRITICAL();uint32_t frames=hh_frames,delivered=hh_delivered,peak=hh_peak;taskEXIT_CRITICAL();
  out[0]=DL_ST_OK;put32(out+1,owner);put32(out+5,halves);put32(out+9,dropped);
  put32(out+13,frames);put32(out+17,delivered);put32(out+21,peak);return 25;
 }
 if(op==3&&len==1&&cap>=2+HH_FRAME){
  taskENTER_CRITICAL();bool enabled=(hh_flags&1u)!=0;bool got=enabled&&hh_pop(&hh_rxq,out+2);if(enabled)hh_rx_until=now+1500u;if(got)hh_delivered++;taskEXIT_CRITICAL();
  if(!enabled)return status_only(out,DL_ST_REFUSED);
  out[0]=DL_ST_OK;out[1]=got?1:0;return got?2+HH_FRAME:2;
 }
 return status_only(out,DL_ST_BAD_ARG);
}
