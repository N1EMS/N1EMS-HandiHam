from pathlib import Path

def apply(root):
 p=root/'core/radio/radio_sm.c'
 s=p.read_text()
 def add(a,b):
  nonlocal s
  if s.count(a)!=1: raise RuntimeError('BPW anchor: '+a)
  s=s.replace(a,b)
 add('static bool pager_all;', '''static bool pager_all;
static bool bpw_active, bpw_enabled, bpw_restore_failed;
static uint32_t bpw_start, bpw_last, bpw_freq = 439987500u;
static uint32_t bpw_cap[10], bpw_alert[10], bpw_baud, bpw_gain;
static bool bpw_all, bpw_repeat, bpw_smart;
static radio_view_t bpw_foreground;''')
 add('static void kv_load(radio_sm_t *sm, uint32_t now_ms)', '''#if CONFIG_AIR
static uint32_t bpw_key(uint16_t key, uint32_t fallback)
{
 uint8_t b[8]; uint32_t x;
 int n=codeplug_kv_get(key,b,sizeof b);
 return codeplug_kv_uint(b,n,&x) ? x : fallback;
}
#endif
static void kv_load(radio_sm_t *sm, uint32_t now_ms)''')
 add('kv_seen = codeplug_kv_serial();','''kv_seen = codeplug_kv_serial();
#if CONFIG_AIR
 bpw_enabled=bpw_key(0x20,0)==1;
 bpw_freq=bpw_key(0x21,439987500u);
 bpw_baud=bpw_key(0x22,1200);
 bpw_all=bpw_key(0x23,0)==1;
 bpw_repeat=bpw_key(0x24,0)==1;
 bpw_gain=bpw_key(0x25,100);
 bpw_smart=bpw_key(0x26,1)==1;
 for(unsigned i=0;i<10;i++) {
  bpw_cap[i]=bpw_key(0x30+i,2097152u);
  bpw_alert[i]=bpw_key(0x40+i,0);
 }
#endif''')
 # Use existing pager tuning path, but never publish the synthetic channel.
 add('void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms)', '''#if CONFIG_AIR
static void bpw_restore(radio_sm_t *sm, uint32_t now)
{
 if (!bpw_active) return;
 bpw_active=false;
 bpw_last=now;
 bpw_restore_failed=!tune(sm,now);
}
static bool bpw_tick(radio_sm_t *sm,uint32_t now)
{
 if (bpw_active) {
  hh_pager_poll(&pager);
  if (!pager.active || !bpw_enabled || now-bpw_start>=12000u ||
      (now-bpw_start>=700u && !pager.rx.decoder.locked)) {
   bpw_restore(sm,now);
   return false;
  }
  return true;
 }
 if (bpw_restore_failed) { bpw_restore_failed=!tune(sm,now); return false; }
 if (!bpw_enabled || sm->standby || sm->hotspot || sm->power_off_req || sm->ptt ||
     sm->view.scan || dual_running(sm) || sm->view.monitor || sm->view.am ||
     sm->view.bcast || now-bpw_last<2000u ||
     (sm->view.ch.mode!=RADIO_MODE_FM && sm->view.ch.mode!=RADIO_MODE_DMR) ||
     (sm->view.state!=RS_IDLE && !(sm->view.ch.mode==RADIO_MODE_FM && !bpw_smart && sm->view.state==RS_RX)) ||
     bpw_freq<400000000u || bpw_freq>480000000u) return false;
#if CONFIG_BEEP
 if (beep_busy() || beep_shared_now() || pager_pending) return false;
#endif
 bpw_foreground=sm->view;
 sm->view.ch.mode=RADIO_MODE_POCSAG;
 sm->view.ch.rx_hz=bpw_freq;
 sm->view.ch.rx_only=true;
 sm->view.vfo=true;
 bool tuned=tune(sm,now);
 hh_pager_stop(&pager);
 for(unsigned i=0;i<10;i++) {
  pager_caps[i]=bpw_cap[i]<=2097151u?bpw_cap[i]:UINT32_MAX;
  pager_alerts[i]=bpw_alert[i]<=9?bpw_alert[i]:0;
 }
 pager_all=bpw_all;
#if CONFIG_BEEP
 pager_gain=bpw_gain<=100?bpw_gain:100;
 pager_repeat=bpw_repeat;
#endif
 bpw_active=tuned && hh_pager_start(&pager,board.baseband,bpw_baud==2400?2400:1200,0,0,true,pager_message,sm);
 sm->view=bpw_foreground;
 bpw_start=now;
 if (!bpw_active) { bpw_last=now; bpw_restore_failed=!tune(sm,now); }
 changed(sm);
 return bpw_active;
}
#endif
void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms)''')
 add('void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms)\n{','''void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms)
{
#if CONFIG_AIR
 bpw_restore(sm,now_ms);
 if (bpw_restore_failed) { bpw_restore_failed=!tune(sm,now_ms); if (bpw_restore_failed && req->type==RREQ_PTT) return; }
#if CONFIG_DUAL_WATCH
 if (bpw_enabled && req->type==RREQ_DUAL) return;
#endif
#endif''')
 add('void radio_sm_poll(radio_sm_t *sm, uint32_t now_ms)\n{','''void radio_sm_poll(radio_sm_t *sm, uint32_t now_ms)
{
#if CONFIG_AIR
 if (bpw_active) return;
#endif''')
 add('void radio_sm_tick(radio_sm_t *sm, uint32_t now_ms)\n{','''void radio_sm_tick(radio_sm_t *sm, uint32_t now_ms)
{
#if CONFIG_AIR
 if (bpw_active && codeplug_kv_serial()!=kv_seen) bpw_restore(sm,now_ms);
 if (bpw_active && bpw_tick(sm,now_ms)) return;
#endif''')
 add('if (pager.active && !sm->standby && !sm->power_off_req)','''if (bpw_enabled && dual_running(sm)) scan_stop(sm,true,now_ms);
 if (bpw_tick(sm,now_ms)) return;
 if (pager.active && !sm->standby && !sm->power_off_req)''')
 p.write_text(s)
 p=root/'core/ui/ui_dual.c'; s=p.read_text()
 s=s.replace('#include "codeplug/codeplug.h"','#include "codeplug/codeplug.h"\n#include "codeplug/codeplug_kv.h"')
 a='bool ui_dual_start(const ui_dual_ref_t *b)\n{'
 assert s.count(a)==1
 s=s.replace(a,a+'''
 uint8_t bpw[8]; uint32_t enabled;
 if (codeplug_kv_uint(bpw,codeplug_kv_get(0x20,bpw,sizeof bpw),&enabled) && enabled==1) {
  ui_toast("Disable BPW in CPS first");
  return false;
 }''')
 p.write_text(s)
