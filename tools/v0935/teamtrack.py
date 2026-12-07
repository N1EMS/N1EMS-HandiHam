from pathlib import Path
def apply(root):
 def edit(file,a,b):
  p=root/file;s=p.read_text()
  if s.count(a)!=1: raise RuntimeError(f'{file}: {a[:100]}')
  p.write_text(s.replace(a,b))
 r='core/radio/radio_sm.c'; u='core/ui/ui_menus.c'; a='core/ui/ui_aprs.c'
 # Channel allow-list applies only when TeamTrack is enabled; default leaves conventional APRS behavior alone.
 edit(r,'static bool bpw_active, bpw_enabled, bpw_restore_failed;','''static bool bpw_active, bpw_enabled, bpw_restore_failed;
static bool teamtrack_enabled;
static uint16_t teamtrack_channels[10];''')
 edit(r,'bpw_enabled=bpw_key(0x20,0)==1;','''teamtrack_enabled=bpw_key(0x50,0)==1;
 for(unsigned i=0;i<10;i++) teamtrack_channels[i]=(uint16_t)bpw_key(0x51+i,0);
 bpw_enabled=bpw_key(0x20,0)==1;''')
 edit(r,'static bool aprs_can_start(const radio_sm_t *sm)\n{','''static bool aprs_can_start(const radio_sm_t *sm)
{
#if CONFIG_AIR
 if(teamtrack_enabled) {
  bool allowed=false;
  if(!sm->view.vfo && !sm->view.ch.rx_only && sm->view.ch.mode==RADIO_MODE_FM)
   for(unsigned i=0;i<10;i++) if(teamtrack_channels[i] && teamtrack_channels[i]==sm->view.channel_number) allowed=true;
  if(!allowed) return false;
 }
#endif''')
 # TeamTrack uses RF APRS and opts into auto reporting explicitly.
 edit('core/ui/ui_nav.h',' SCR_HH_LISTEN,',' SCR_HH_LISTEN, SCR_TEAMTRACK,')
 edit(u,'[SCR_HH_LISTEN]=&listen_screen,','[SCR_HH_LISTEN]=&listen_screen,\n [SCR_TEAMTRACK]=&ui_teamtrack_screen,')
 edit(u,'extern const ui_scr_def_t ui_aprs_screen,','extern const ui_scr_def_t ui_teamtrack_screen;\nextern const ui_scr_def_t ui_aprs_screen,')
 # build new screen in same translation unit as the station roster helpers
 p=root/a;s=p.read_text();s+='''
#if CONFIG_AIR
#include "codeplug/codeplug_kv.h"
static bool team_enabled(void)
{
 uint8_t b[8];uint32_t x;
 return codeplug_kv_uint(b,codeplug_kv_get(0x50,b,sizeof b),&x) && x==1;
}
static bool team_station(unsigned i,aprs_station_t *s)
{
 unsigned n=ui_svc_aprs_station_count();
 for(unsigned j=0;j<n;j++) if(ui_svc_aprs_station(j,s) && s->has_pos) { if(i==0) return true; i--; }
 return false;
}
static uint16_t team_count(void)
{
 aprs_station_t s;unsigned n=0;
 while(team_station(n,&s)) n++;
 return 5+n;
}
static const char *team_title(void) { return "TeamTrack"; }
static void team_item(uint16_t i,ui_item_t *it)
{
 aprs_cfg_t c; ui_svc_aprs_cfg(&c);
 sbuf_t b; sb_init(&b,it->value,sizeof it->value);
 static const char *const names[]={"Channel permission","Configure direct APRS","Send position now","Automatic reports","APRS settings"};
 if(i<5) {
  str_copy(it->label,sizeof it->label,names[i]);
  if(i==0) sb_str(&b,team_enabled()?"CPS enabled":"CPS disabled");
  if(i==3) sb_str(&b,c.tx_on?"On":"Off");
  return;
 }
 aprs_station_t s;if(!team_station(i-5,&s)) return;
 sbuf_t t;sb_init(&t,it->label,sizeof it->label);sb_str(&t,s.call);
 uint32_t m;uint16_t deg;
 if(ui_svc_aprs_range(&s,&m,&deg)) { sb_str(&t," "); sb_range(&t,m,deg); }
 if(ui_st.now_ms-s.pos_ms>=180000u) sb_str(&b,"Stale ");
 char age[24];ui_sb_age(age,sizeof age,ui_st.now_ms-s.pos_ms);sb_str(&b,age);
}
static void team_select(uint16_t i,bool hold)
{
 aprs_cfg_t c;ui_svc_aprs_cfg(&c);
 if(i==0) { ui_toast("Enable and select channels in CPS"); return; }
 if(i==4) { ui_push(SCR_APRS,0); return; }
 if(i==1) {
  if(!team_enabled()) { ui_toast("Enable TeamTrack in CPS");return; }
  c.via=APRS_VIA_RF;c.path=APRS_PATH_NONE;c.rx_on=true;c.tx_on=false;c.smart=false;c.interval_s=60;
  c.to_is=false;c.igate=false;c.igate_tx=false;c.after_ptt=false;c.boot=false;c.digi=0;
  ui_svc_aprs_set_cfg(&c);ui_toast("Direct APRS ready");return;
 }
 if(i==2 || i==3) {
  if(!team_enabled()) { ui_toast("Enable TeamTrack in CPS");return; }
  if(i==2) { ui_toast(ui_svc_aprs_send_now()?"Position queued":"Position unavailable");return; }
  c.tx_on=!c.tx_on; c.interval_s=60;c.via=APRS_VIA_RF;c.path=APRS_PATH_NONE;
  ui_svc_aprs_set_cfg(&c);return;
 }
 aprs_station_t s;
 if(!team_station(i-5,&s)) return;
#if CONFIG_APRS_RX
 if(hold) {
  if(!team_enabled()) { ui_toast("Enable TeamTrack in CPS");return; }
  ui_toast(ui_svc_aprs_send_message(s.call,"?APRSP",0)?"Position request queued":"Request unavailable");
 } else { str_copy(station_call,sizeof station_call,s.call);ui_push(SCR_APRS_STATION,0); }
#else
 (void)hold;
#endif
}
const ui_scr_def_t ui_teamtrack_screen={
 .name="teamtrack",.flags=SF_LIST|SF_FIELD,.title=team_title,
 .count=team_count,.item=team_item,.select=team_select
};
#endif
'''
 p.write_text(s)
 # Direct addressed query, opt-in by periodic beacon setting; throttle and avoid lock recursion.
 edit('core/aprs/aprs_ax25.c','\tif (p->ack || p->rej) {',''' if (p->text_len==6 && !memcmp(p->text,"?APRSP",6) && aprs_s.cfg.tx_on &&
     aprs_s.cfg.via==APRS_VIA_RF && aprs_s.cfg.path==APRS_PATH_NONE && aprs_s.block==APRS_OK) {
  static uint32_t last;static bool sent;
  if(!sent || aprs_s.now-last>=60000u) { last=aprs_s.now;sent=true;aprs_beacon_manual(&aprs_s.bc,aprs_s.now); }
 }
\tif (p->ack || p->rej) {''')
 # Explicit TeamTrack opt-in controls automatic replies, without changing legacy APRS.
 edit('core/aprs/aprs_ax25.c','static void message_in(const ax25_frame_t *f, const aprs_parsed_t *p)','''static bool team_query_enabled;
void aprs_teamtrack_enable(bool on)
{
 LOCK();team_query_enabled=on;UNLOCK();
}
static void message_in(const ax25_frame_t *f, const aprs_parsed_t *p)''')
 edit('core/aprs/aprs_ax25.c','if (p->text_len==6 && !memcmp(p->text,"?APRSP",6)','if (team_query_enabled && p->text_len==6 && !memcmp(p->text,"?APRSP",6)')
 edit('core/aprs/aprs.h','bool aprs_send_now(void);','bool aprs_send_now(void);\n#if CONFIG_APRS_AFSK\nvoid aprs_teamtrack_enable(bool on);\n#endif')
 edit(r,'teamtrack_enabled=bpw_key(0x50,0)==1;','''teamtrack_enabled=bpw_key(0x50,0)==1;
#if CONFIG_APRS_AFSK
 aprs_teamtrack_enable(teamtrack_enabled);
#endif''')
 edit(a,'static bool team_station(unsigned i,aprs_station_t *s)','''static bool team_allowed(void)
{
 const radio_view_t *v=ui_view();
 if(!team_enabled() || v->vfo || v->ch.rx_only || v->ch.mode!=RADIO_MODE_FM) return false;
 for(unsigned i=0;i<10;i++) {
  uint8_t b[8];uint32_t x;
  if(codeplug_kv_uint(b,codeplug_kv_get(0x51+i,b,sizeof b),&x) && x && x==v->channel_number) return true;
 }
 return false;
}
static bool team_station(unsigned i,aprs_station_t *s)''')
 edit(a,'if(i==0) sb_str(&b,team_enabled()?"CPS enabled":"CPS disabled");','if(i==0) sb_str(&b,team_allowed()?"Allowed":"Not allowed");')
 edit(a,'if(i==2) { ui_toast(ui_svc_aprs_send_now()?', 'if(!team_allowed() && (i==2 || !c.tx_on)) { ui_toast("Select an allowed channel");return; }\n  if(i==2) { ui_toast(ui_svc_aprs_send_now()?')
 edit(a,'ui_toast(ui_svc_aprs_send_message(s.call,"?APRSP",0)?','if(!team_allowed()) { ui_toast("Select an allowed channel");return; }\n  ui_toast(ui_svc_aprs_send_message(s.call,"?APRSP",0)?')
 # Directed alerts in TeamTrack station details. Existing APRS messaging carries the current fix.
 edit(a,'static char station_call[AX25_CALL_LEN + 4];','''static char station_call[AX25_CALL_LEN + 4];
#if CONFIG_AIR
static bool team_station_context;
static bool team_allowed(void);
#endif''')
 edit(a,'str_copy(station_call, sizeof station_call, s.call);\n\t\tui_push(SCR_APRS_STATION, 0);','''str_copy(station_call, sizeof station_call, s.call);
#if CONFIG_AIR
  team_station_context=false;
#endif
\t\tui_push(SCR_APRS_STATION, 0);''')
 edit(a,'ST_TEXT, ST_PACKETS, ST_COUNT','ST_TEXT, ST_PACKETS, ST_TEAM_FOUND, ST_TEAM_EMERGENCY, ST_COUNT')
 edit(a,'if ((row == ST_RANGE && !range) ||','''if (
#if CONFIG_AIR
            ((row==ST_TEAM_FOUND || row==ST_TEAM_EMERGENCY) && !team_station_context) ||
#else
            row==ST_TEAM_FOUND || row==ST_TEAM_EMERGENCY ||
#endif
            (row == ST_RANGE && !range) ||''')
 edit(a,'\tcase ST_PACKETS:\n',''' case ST_TEAM_FOUND: label="Found subject";sb_str(&b,"Hold to send");break;
 case ST_TEAM_EMERGENCY: label="Emergency";sb_str(&b,"Hold to send");break;
\tcase ST_PACKETS:
''')
 edit(a,'\t\tui_aprs_compose(station_call);\n\t}\n}', '''\t\tui_aprs_compose(station_call);
\t}
#if CONFIG_AIR
 else if(team_station_context) {
  aprs_station_t s;uint8_t shown[ST_COUNT];uint32_t m;uint16_t deg;
  if(!ui_svc_aprs_station_find(station_call,&s)) return;
  uint8_t n=station_rows(&s,shown,&m,&deg);
  if(i>=n || (shown[i]!=ST_TEAM_FOUND && shown[i]!=ST_TEAM_EMERGENCY)) return;
  if(!hold) { ui_toast("Hold OK to confirm alert");return; }
  if(!team_allowed()) { ui_toast("Select an allowed channel");return; }
  const char *text=shown[i]==ST_TEAM_FOUND?"FOUND SUBJECT":"EMERGENCY";
  ui_toast(ui_svc_aprs_send_message(station_call,text,APRS_MSG_POSITION|APRS_MSG_ACK)?"Alert queued":"No position or radio unavailable");
 }
#endif
}''')
 edit(a,'} else { str_copy(station_call,sizeof station_call,s.call);ui_push(SCR_APRS_STATION,0); }','} else { team_station_context=true;str_copy(station_call,sizeof station_call,s.call);ui_push(SCR_APRS_STATION,0); }')
 edit(r,'#if CONFIG_APRS_AFSK\n aprs_teamtrack_enable(teamtrack_enabled);','#if CONFIG_APRS_AFSK && CONFIG_APRS_RX\n aprs_teamtrack_enable(teamtrack_enabled);')
 edit('core/aprs/aprs.h','#if CONFIG_APRS_AFSK\nvoid aprs_teamtrack_enable','#if CONFIG_APRS_AFSK && CONFIG_APRS_RX\nvoid aprs_teamtrack_enable')
 edit(r,'if(!sm->view.vfo && !sm->view.ch.rx_only && sm->view.ch.mode==RADIO_MODE_FM)','if(!sm->view.vfo && !sm->view.ch.rx_only && sm->view.ch.mode==RADIO_MODE_FM && aprs_amateur_hz(sm->view.ch.rx_hz) && aprs_amateur_hz(sm->view.ch.tx_hz))')
