from pathlib import Path
def apply(root):
 def edit(file,a,b):
  p=root/file;s=p.read_text()
  if s.count(a)!=1: raise RuntimeError(f'{file}: {a[:80]}')
  p.write_text(s.replace(a,b))
 r='core/radio/radio_sm.c'
 # Public API uses an isolated, transient RX-only session.
 edit('core/radio/radio_sm.h','\tRREQ_MONITOR_TOGGLE,','\tRREQ_HH_LISTEN,\n\tRREQ_MONITOR_TOGGLE,')
 edit('core/radio/radio.h','void radio_req_vfo(bool on);','''void radio_req_hh_listen(uint8_t kind, uint32_t action);
void radio_req_vfo(bool on);''')
 edit('core/radio/radio.h',' bool pager_on, bpw_enabled, bpw_listening;',''' bool pager_on, bpw_enabled, bpw_listening;
 uint8_t hh_listen_kind, hh_listen_index, hh_listen_scan;
 bool hh_listen_fault;''')
 edit('core/radio/radio_task.c','void radio_req_vfo(bool on)', '''void radio_req_hh_listen(uint8_t kind, uint32_t action) { post_pair(RREQ_HH_LISTEN,kind,action,pdMS_TO_TICKS(100)); }
void radio_req_vfo(bool on)''') if False else None
 # post_pair is defined late; put function after definition, outside conditional
 edit('core/radio/radio_task.c','\n#if CONFIG_DMR || CONFIG_P25 || CONFIG_NXDN || CONFIG_YSF\nvoid radio_req_mode', '''
void radio_req_hh_listen(uint8_t kind, uint32_t action) { post_pair(RREQ_HH_LISTEN,kind,action,pdMS_TO_TICKS(100)); }
#if CONFIG_DMR || CONFIG_P25 || CONFIG_NXDN || CONFIG_YSF
void radio_req_mode''')
 # Both UI and core use the same fixed channel lists and numbering.
 p=root/'core/radio/hh_listen.h'
 p.write_text('''#ifndef HH_LISTEN_H
#define HH_LISTEN_H
#include <stdint.h>
enum { HH_EXIT, HH_FM, HH_WX, HH_MARINE };
enum { HH_OPEN, HH_PREV, HH_NEXT, HH_SEEK_DOWN, HH_SEEK_UP, HH_STOP, HH_BEST, HH_CH16, HH_SELECT=100 };
static const uint32_t hh_wx_hz[]={162550000u,162400000u,162475000u,162425000u,162450000u,162500000u,162525000u};
/* Shared international simplex voice channels; no DSC or duplex TX. */
static const uint8_t hh_marine_ch[]={6,8,9,10,11,12,13,14,15,16,17,67,68,69,71,72,73,74,77};
static const uint32_t hh_marine_hz[]={156300000u,156400000u,156450000u,156500000u,156550000u,156600000u,156650000u,156700000u,156750000u,156800000u,156850000u,156375000u,156425000u,156475000u,156575000u,156625000u,156675000u,156725000u,156875000u};
#define HH_WX_N (sizeof hh_wx_hz/sizeof *hh_wx_hz)
#define HH_MARINE_N (sizeof hh_marine_hz/sizeof *hh_marine_hz)
#endif
''')
 edit(r,'static radio_view_t bpw_foreground;','''static radio_view_t bpw_foreground;
#include "radio/hh_listen.h"
static radio_view_t hh_saved;
static uint8_t hh_kind, hh_index, hh_scan, hh_base_mode;
static uint32_t hh_freq, hh_tuned, hh_remaining;
static int16_t hh_best_rssi;
static uint8_t hh_best_index;
static void hh_listen_end(radio_sm_t *,uint32_t);
static void follow_volume(radio_sm_t *);
static void battery_poll(radio_sm_t *,uint32_t);
''')
 # Ensure settings updates restore the original channel first.
 edit(r,' bpw_restore(sm,now_ms);\n#endif\n',' hh_listen_end(sm,now_ms);\n bpw_restore(sm,now_ms);\n#endif\n')
 # Avoid copying hidden utility session into saved settings.
 edit(r,'static void persist(radio_sm_t *sm, uint32_t now_ms)\n{','''static void persist(radio_sm_t *sm, uint32_t now_ms)
{
#if CONFIG_AIR
 if (hh_kind) return;
#endif''')
 # Insert before BPW helper / request dispatcher, using normal tuner and dedicated safe polling.
 edit(r,'static void bpw_restore(radio_sm_t *sm, uint32_t now)\n{','''static void hh_listen_end(radio_sm_t *sm,uint32_t now)
{
 if(!hh_kind) return;
 hh_kind=hh_scan=0;
 sm->view=hh_saved;
 sm->base_mode=hh_base_mode;
 tune(sm,now);
}
static bool hh_listen_tune(radio_sm_t *sm,uint32_t now)
{
 if(hh_kind==HH_WX) hh_freq=hh_wx_hz[hh_index];
 if(hh_kind==HH_MARINE) hh_freq=hh_marine_hz[hh_index];
 sm->view.ch=(channel_t){0};
 sm->view.ch.mode=RADIO_MODE_FM;
 sm->view.ch.rx_hz=hh_freq;
 sm->view.ch.tx_hz=hh_freq;
 sm->view.ch.rx_only=true;
 sm->view.ch.bw=RADIO_BW_25K;
 sm->view.vfo=false;
 sm->view.monitor=false;
 sm->view.talkaround=false;
 sm->view.hh_listen_kind=hh_kind;
 sm->view.hh_listen_index=hh_index;
 sm->view.hh_listen_scan=hh_scan;
 sm->view.hh_listen_fault=!tune(sm,now);
 sm->view.ch.rx_only=true;
 hh_tuned=now;
 changed(sm);
 return !sm->view.hh_listen_fault;
}
static void hh_listen_step(radio_sm_t *sm,int dir,uint32_t now)
{
 if(hh_kind==HH_FM) {
  int32_t f=(int32_t)hh_freq+dir*100000;
  hh_freq=f<87500000?108000000u:f>108000000?87500000u:(uint32_t)f;
 } else {
  int n=hh_kind==HH_WX?HH_WX_N:HH_MARINE_N;
  hh_index=(uint8_t)((hh_index+n+dir)%n);
 }
 hh_listen_tune(sm,now);
}
static void hh_listen_command(radio_sm_t *sm,uint8_t kind,uint32_t action,uint32_t now)
{
 if(!kind) { hh_listen_end(sm,now); return; }
 if(kind>HH_MARINE) return;
 if(kind!=hh_kind) {
  if(hh_kind) hh_listen_end(sm,now);
  if(sm->ptt || sm->standby || sm->hotspot || sm->view.scan || sm->view.state!=RS_IDLE || sm->view.monitor ||
     !board_in_band(kind==HH_WX?hh_wx_hz[0]:kind==HH_MARINE?hh_marine_hz[9]:99500000u,false)) return;
#if CONFIG_MONITOR_SCAN
  if(sm->monitor_session.owns_rx) return;
#endif
#if CONFIG_APRS_AFSK
  if(sm->aprs_phase!=APRS_RF_OFF) return;
#endif
  if(kind==HH_FM && !radio_bcast_capable()) return;
  hh_saved=sm->view;
  hh_base_mode=sm->base_mode;
  hh_kind=kind;hh_index=kind==HH_MARINE?9:0;hh_freq=99500000u;hh_scan=0;
  hh_listen_tune(sm,now);
 }
 if(action==HH_OPEN) return;
 hh_scan=0;
 if(action==HH_PREV || action==HH_NEXT) hh_listen_step(sm,action==HH_NEXT?1:-1,now);
 else if(action==HH_SEEK_DOWN || action==HH_SEEK_UP) {
  hh_scan=action==HH_SEEK_UP?1:2;
  hh_remaining=kind==HH_FM?206:kind==HH_WX?HH_WX_N:HH_MARINE_N;
  hh_listen_step(sm,hh_scan==1?1:-1,now);
 } else if(action==HH_BEST && kind==HH_WX) {
  hh_scan=3;hh_remaining=HH_WX_N;hh_best_rssi=-32768;hh_index=0;hh_listen_tune(sm,now);
 } else if(action==HH_CH16 && kind==HH_MARINE) { hh_index=9;hh_listen_tune(sm,now); }
 else if(action>=HH_SELECT && kind!=HH_FM && action-HH_SELECT<(kind==HH_WX?HH_WX_N:HH_MARINE_N)) {
  hh_index=(uint8_t)(action-HH_SELECT);hh_listen_tune(sm,now);
 }
 sm->view.hh_listen_scan=hh_scan;changed(sm);
}
static void hh_listen_poll(radio_sm_t *sm,uint32_t now)
{
 radio_status_t st={0};
 sm->led_now=now;
 follow_volume(sm);battery_poll(sm,now);
#if CONFIG_BEEP
 beep_service(voice_streaming(),now);
#endif
#if CONFIG_BCAST_FM
 if(sm->view.bcast) bcast_status(sm,&st);
 else
#endif
 board.radio->status(&st);
 sm->view.rssi_dbm=st.rssi_dbm;
 sm->view.noise=st.noise;
 bool heard=hh_kind==HH_FM ? st.rssi_dbm>-100 : st.carrier;
 sm->view.state=(hh_kind==HH_FM || heard)?RS_RX:RS_IDLE;
 if(hh_scan && now-hh_tuned>=450u) {
  uint8_t scan=hh_scan;
  if(scan==3 && st.rssi_dbm>hh_best_rssi) { hh_best_rssi=st.rssi_dbm;hh_best_index=hh_index; }
  if(--hh_remaining==0 || (scan!=3 && heard)) {
   hh_scan=0;
   if(scan==3) { hh_index=hh_best_index;hh_listen_tune(sm,now); }
  } else hh_listen_step(sm,scan==2?-1:1,now);
 }
 sm->view.hh_listen_scan=hh_scan;
 outputs(sm);changed(sm);
}
static void bpw_restore(radio_sm_t *sm, uint32_t now)
{''')
 # Restore before user command, never allow TX while utility screen owns RX.
 edit(r,' bpw_restore(sm,now_ms);\n if (bpw_restore_failed)', ''' bpw_restore(sm,now_ms);
 if (req->type==RREQ_HH_LISTEN) { hh_listen_command(sm,(uint8_t)req->arg,req->arg2,now_ms); return; }
 if (hh_kind) {
  if(req->type==RREQ_POWER_OFF || req->type==RREQ_STANDBY || req->type==RREQ_RELOAD) hh_listen_end(sm,now_ms);
  else if(req->type!=RREQ_VOLUME && req->type!=RREQ_VOLUME_OVERRIDE && req->type!=RREQ_VOLUME_HOLD && req->type!=RREQ_BEEP) return;
 }
 if (bpw_restore_failed)''')
 edit(r,' if (bpw_active) return;\n#endif',' if (hh_kind) { hh_listen_poll(sm,now_ms); return; }\n if (bpw_active) return;\n#endif')
 edit(r,' if (bpw_active && codeplug_kv_serial()!=kv_seen)',' if (hh_kind) return;\n if (bpw_active && codeplug_kv_serial()!=kv_seen)')
 u='core/ui/ui_menus.c'
 edit(u,'// ======================= Tools =======================','''// ======================= Tools =======================
#if CONFIG_AIR
#include "radio/hh_listen.h"
#include "radio/radio_bcast.h"
static uint8_t listen_kind(void) { return (uint8_t)ui_frame()->arg; }
static const char *listen_title(void)
{
 return listen_kind()==HH_FM?"Broadcast FM":listen_kind()==HH_WX?"NOAA Weather":"Marine (RX)";
}
static void listen_enter(void) { radio_req_hh_listen(listen_kind(),HH_OPEN); }
static void listen_leave(void) { radio_req_hh_listen(HH_EXIT,0); }
static uint16_t listen_count(void)
{
 return listen_kind()==HH_FM?6:listen_kind()==HH_WX?4+HH_WX_N:4+HH_MARINE_N;
}
static void listen_item(uint16_t i,ui_item_t *it)
{
 const radio_view_t *v=ui_view();
 uint8_t kind=listen_kind();
 sbuf_t b;
 sb_init(&b,it->value,sizeof it->value);
 if(i==0) {
  str_copy(it->label,sizeof it->label,"Frequency");
  if(v->hh_listen_kind!=kind) sb_str(&b,"Busy / unavailable");
  else if(v->hh_listen_fault) sb_str(&b,"Tuner error");
  else sb_freq(&b,v->ch.rx_hz);
 } else if(i==1) {
  str_copy(it->label,sizeof it->label,"Signal");
  if(v->hh_listen_kind==kind) { sb_i32(&b,v->rssi_dbm); sb_str(&b," dBm"); }
 } else if(kind==HH_FM) {
  static const char *const labels[]={"Tune down","Tune up","Seek down","Seek up"};
  str_copy(it->label,sizeof it->label,labels[i-2]);
  if(v->hh_listen_scan && i>=4) sb_str(&b,"Scanning");
 } else if(i==2) {
  str_copy(it->label,sizeof it->label,kind==HH_WX?"Find strongest":"Scan channels");
  if(v->hh_listen_scan) sb_str(&b,"Scanning");
 } else if(i==3) {
  str_copy(it->label,sizeof it->label,kind==HH_WX?"Stop scan":"Channel 16");
 } else {
  unsigned n=i-4; sbuf_t label;
  sb_init(&label,it->label,sizeof it->label);
  sb_str(&label,kind==HH_WX?"WX ":"CH ");
  sb_u32(&label,kind==HH_WX?n+1:hh_marine_ch[n],1);
  if(v->hh_listen_kind==kind && v->hh_listen_index==n) sb_str(&label," *");
  sb_freq(&b,kind==HH_WX?hh_wx_hz[n]:hh_marine_hz[n]);
 }
}
static void listen_select(uint16_t i,bool hold)
{
 (void)hold;
 uint8_t kind=listen_kind();
 if(i<2) return;
 if(kind==HH_FM) {
  static const uint8_t cmd[]={HH_PREV,HH_NEXT,HH_SEEK_DOWN,HH_SEEK_UP};
  radio_req_hh_listen(kind,ui_view()->hh_listen_scan&&i>=4?HH_STOP:cmd[i-2]);
 } else if(i==2) radio_req_hh_listen(kind,ui_view()->hh_listen_scan?HH_STOP:kind==HH_WX?HH_BEST:HH_SEEK_UP);
 else if(i==3) radio_req_hh_listen(kind,kind==HH_WX?HH_STOP:HH_CH16);
 else radio_req_hh_listen(kind,HH_SELECT+i-4);
}
static const ui_scr_def_t listen_screen={
 .name="hh-listen",.flags=SF_LIST|SF_FIELD,.title=listen_title,
 .count=listen_count,.item=listen_item,.select=listen_select,.enter=listen_enter,.leave=listen_leave
};
#endif''')
 edit(u,'T_SATELLITE, T_NXDN_CHMAP, T_COUNT','T_SATELLITE, T_NXDN_CHMAP, T_HH_FM, T_HH_WX, T_HH_MARINE, T_COUNT')
 edit(u,'static bool tool_shown(uint16_t i)\n{','''static bool tool_shown(uint16_t i)
{
#if CONFIG_AIR
 if(i==T_HH_FM) return radio_bcast_capable();
 if(i==T_HH_WX || i==T_HH_MARINE) return true;
#else
 if(i>=T_HH_FM) return false;
#endif''')
 edit(u,'\tstr_copy(it->label, sizeof it->label, i == T_BATTERY','''#if CONFIG_AIR
 if(i>=T_HH_FM) {
  str_copy(it->label,sizeof it->label,i==T_HH_FM?"Broadcast FM":i==T_HH_WX?"NOAA Weather":"Marine (RX)");
  item_num(it,(uint16_t)(row+1u)); return;
 }
#endif
\tstr_copy(it->label, sizeof it->label, i == T_BATTERY''')
 edit(u,'\tswitch (tool) {','''\tswitch (tool) {
#if CONFIG_AIR
 case T_HH_FM: case T_HH_WX: case T_HH_MARINE:
  if(ui_view()->state!=RS_IDLE || ui_view()->scan || ui_view()->hotspot) {
   ui_toast("Stop traffic and scanning first"); return;
  }
  ui_push(SCR_HH_LISTEN,tool==T_HH_FM?HH_FM:tool==T_HH_WX?HH_WX:HH_MARINE);
  return;
#endif''')
 edit('core/ui/ui_nav.h','\tSCR_COUNT\n','''#if CONFIG_AIR
 SCR_HH_LISTEN,
#endif
\tSCR_COUNT
''')
 edit(u,'\t[SCR_TOOLS] = &tools_screen,','''#if CONFIG_AIR
 [SCR_HH_LISTEN]=&listen_screen,
#endif
\t[SCR_TOOLS] = &tools_screen,''')
 # Leave field and dispatcher must exist even if all other optional tools are disabled.
 for f in ('core/ui/ui_nav.h','core/ui/ui_app.c'):
  p=root/f;s=p.read_text();s=s.replace('#if CONFIG_BACKLIGHT_TEST || CONFIG_TONE_SCAN ||','#if CONFIG_AIR || CONFIG_BACKLIGHT_TEST || CONFIG_TONE_SCAN ||');p.write_text(s)
 edit(r,' sm->base_mode=hh_base_mode;\n tune(sm,now);',' sm->base_mode=hh_base_mode;\n bpw_restore_failed=!tune(sm,now);')
 edit(r,'     !board_in_band(kind==HH_WX?hh_wx_hz[0]:kind==HH_MARINE?hh_marine_hz[9]:99500000u,false)) return;',
 '''     (kind!=HH_FM && !board_in_band(kind==HH_WX?hh_wx_hz[0]:hh_marine_hz[9],false))) return;''')
 edit(r,'  if(kind==HH_FM && !radio_bcast_capable()) return;','''#if CONFIG_BCAST_FM
  if(kind==HH_FM && !radio_bcast_capable()) return;
#else
  if(kind==HH_FM) return;
#endif''')
 edit(u,' if(i==T_HH_FM) return radio_bcast_capable();',''' if(i==T_HH_FM) {
#if CONFIG_BCAST_FM
  return radio_bcast_capable();
#else
  return false;
#endif
 }''')
 edit(r,' sm->view.hh_listen_fault=!tune(sm,now);',''' sm->view.hh_listen_fault=!tune(sm,now);
#if CONFIG_BCAST_FM
 if(hh_kind==HH_FM && (!sm->view.bcast || sm->view.bcast_fault)) sm->view.hh_listen_fault=true;
#endif''')
 edit(r,' if (hh_kind) { hh_listen_poll(sm,now_ms); return; }',''' if (hh_kind) {
  if(codeplug_serial()!=sm->codeplug_serial || ZONES_MOVED(sm)) hh_listen_end(sm,now_ms);
  else { hh_listen_poll(sm,now_ms); return; }
 }''')
 edit(r,' if (req->type==RREQ_HH_LISTEN) { hh_listen_command(sm,(uint8_t)req->arg,req->arg2,now_ms); return; }',''' if (req->type==RREQ_HH_LISTEN) {
  if(bpw_restore_failed) { bpw_restore_failed=!tune(sm,now_ms); if(bpw_restore_failed) return; }
  hh_listen_command(sm,(uint8_t)req->arg,req->arg2,now_ms); return;
 }''')
