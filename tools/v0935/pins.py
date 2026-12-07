from pathlib import Path
def apply(root):
 def edit(file,a,b):
  p=root/file;s=p.read_text()
  if s.count(a)!=1: raise RuntimeError(f'{file}: {a[:100]}')
  p.write_text(s.replace(a,b))
 a='core/aprs/aprs_ax25.c'; u='core/ui/ui_aprs.c'; r='core/radio/radio_sm.c'
 # Store independent APRS item pins in the existing received-position cache, never as the sender's location.
 edit(a,'static void station_update(const ax25_frame_t *f, const aprs_parsed_t *p)','''static void team_pin_store(const aprs_parsed_t *p, bool direct)
{
 if(p->type!=APRS_T_ITEM || !p->has_pos || p->killed || p->name[0]!='#') return;
 aprs_station_t *s=station_touch(p->name);
 s->type=APRS_T_ITEM;s->direct=direct;s->has_pos=true;
 s->lat=p->pos.lat;s->lon=p->pos.lon;
 s->heard_ms=s->pos_ms=aprs_s.now;s->count++;
 s->course=s->speed_kn=0xffffu;
 s->sym_table=p->pos.sym_table;s->sym_code=p->pos.sym_code;
 size_t n=p->text_len<sizeof(s->text)-1?p->text_len:sizeof(s->text)-1;
 if(p->text && n) memcpy(s->text,p->text,n); else n=0;
 s->text[n]=0;
 aprs_s.v.stations=aprs_s.nst;aprs_changed();
}
static void station_update(const ax25_frame_t *f, const aprs_parsed_t *p)''')
 edit(a,'\ts->heard_ms = aprs_s.now;\n\ts->direct = direct;',''' if(p->type==APRS_T_ITEM && p->has_pos && p->name[0]=='#') {
  team_pin_store(p,direct);
  return; /* station_touch might have moved the table */
 }
\ts->heard_ms = aprs_s.now;
\ts->direct = direct;''')
 # New API queues a standard APRS item with a fixed position and short label.
 edit(a,'bool aprs_send_status(const char *text)\n{','''#if CONFIG_APRS_RX
bool aprs_send_team_pin(const char *label)
{
 if(!label || !label[0] || strlen(label)>22) return false;
 position_fix_t fix;
 uint8_t src=position_fix(&fix,aprs_s.now);
 if(src!=POSITION_SRC_GPS && src!=POSITION_SRC_HOST) return false;
 LOCK();
 if(!team_query_enabled || rf_block()!=APRS_OK || aprs_s.cfg.via!=APRS_VIA_RF || aprs_s.cfg.path!=APRS_PATH_NONE) { UNLOCK();return false; }
 static uint16_t seq;
 char name[10];
 static const char hex[]="0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ";
 char call[AX25_CALL_LEN+4];addr_text(&aprs_s.me,call);
 uint32_t hash=0;for(unsigned i=0;call[i];i++) hash=hash*33u+(unsigned char)call[i];
 name[0]='#';
 for(unsigned i=1;i<6;i++) { name[i]=hex[hash%36u];hash/=36u; }
 uint32_t unique=(aprs_s.now/1000u+(++seq)*17u)%46656u;
 for(unsigned i=6;i<9;i++) { name[i]=hex[unique%36u];unique/=36u; }name[9]=0;
 aprs_report_t report={0};
 report.pos.lat=fix.lat;report.pos.lon=fix.lon;
 report.pos.course=APRS_COURSE_NONE;report.pos.speed_kn=APRS_SPEED_NONE;report.pos.alt_m=APRS_ALT_NONE;
 report.pos.sym_table='/';report.pos.sym_code='X';report.comment=label;report.ambiguity=position_ambiguity();
 char pos[96];size_t n=aprs_build_position(&report,pos,sizeof pos);
 bool ok=false;
 if(n && n+10<sizeof(aprs_s.info)) {
  aprs_s.info[0]=')';memcpy(aprs_s.info+1,name,9);
  memcpy(aprs_s.info+10,pos,n); /* position report begins with '!' */
  ok=queue_frame(K_STATUS,NULL,aprs_s.info,n+10);
  if(ok) { aprs_parsed_t parsed;aprs_parse(&aprs_s.me,(const uint8_t*)aprs_s.info,n+10,&parsed);team_pin_store(&parsed,true); }
 }
 UNLOCK();return ok;
}
#endif
bool aprs_send_status(const char *text)
{''')
 edit('core/aprs/aprs.h','void aprs_teamtrack_enable(bool on);','void aprs_teamtrack_enable(bool on);\nbool aprs_send_team_pin(const char *label);')
 # Strict simplex permission and selected APRS frequency: direct reports stay on the designated channel.
 edit(r,'aprs_amateur_hz(sm->view.ch.tx_hz))','aprs_amateur_hz(sm->view.ch.tx_hz) && sm->view.ch.rx_hz==sm->view.ch.tx_hz)')
 edit(r,'if(!allowed) return false;','''if(!allowed) return false;
  aprs_cfg_t c;aprs_get_cfg(&c);
  if(c.region!=APRS_REGION_CUSTOM || c.freq_hz!=sm->view.ch.rx_hz || c.via!=APRS_VIA_RF || c.path!=APRS_PATH_NONE) return false;''')
 edit(u,'if(!team_enabled() || v->vfo || v->ch.rx_only || v->ch.mode!=RADIO_MODE_FM) return false;','if(!team_enabled() || v->vfo || v->ch.rx_only || v->ch.mode!=RADIO_MODE_FM || v->ch.rx_hz!=v->ch.tx_hz) return false;')
 edit(u,'if(!team_enabled()) { ui_toast("Enable TeamTrack in CPS");return; }\n  c.via=APRS_VIA_RF;','''if(!team_allowed()) { ui_toast("Select an allowed simplex channel");return; }
  c.region=APRS_REGION_CUSTOM;c.freq_hz=ui_view()->ch.rx_hz;
  c.via=APRS_VIA_RF;''')
 # Insert menu and pin selection, all common labels, no recipient.
 edit('core/ui/ui_nav.h','SCR_HH_LISTEN, SCR_TEAMTRACK,','SCR_HH_LISTEN, SCR_TEAMTRACK, SCR_TEAM_PIN,')
 edit('core/ui/ui_menus.c','extern const ui_scr_def_t ui_teamtrack_screen;','extern const ui_scr_def_t ui_teamtrack_screen, ui_team_pin_screen;')
 edit('core/ui/ui_menus.c','[SCR_TEAMTRACK]=&ui_teamtrack_screen,','[SCR_TEAMTRACK]=&ui_teamtrack_screen,\n [SCR_TEAM_PIN]=&ui_team_pin_screen,')
 edit(u,'return 5+n;','return 6+n;')
 edit(u,'static const char *const names[]={"Channel permission","Configure direct APRS","Send position now","Automatic reports","APRS settings"};','static const char *const names[]={"Channel permission","Configure direct APRS","Send position now","Automatic reports","APRS settings","Drop labeled pin"};')
 edit(u,'if(i<5) {','if(i<6) {')
 edit(u,'if(!team_station(i-5,&s)) return;\n sbuf_t t;','if(!team_station(i-6,&s)) return;\n sbuf_t t;')
 edit(u,'sb_init(&t,it->label,sizeof it->label);sb_str(&t,s.call);','sb_init(&t,it->label,sizeof it->label);sb_str(&t,s.type==APRS_T_ITEM?s.text:s.call);')
 edit(u,'if(ui_st.now_ms-s.pos_ms>=180000u) sb_str(&b,"Stale ");','if(s.type!=APRS_T_ITEM && ui_st.now_ms-s.pos_ms>=180000u) sb_str(&b,"Stale ");')
 edit(u,'if(i==4) { ui_push(SCR_APRS,0); return; }','if(i==4) { ui_push(SCR_APRS,0); return; }\n if(i==5) { ui_push(SCR_TEAM_PIN,0);return; }')
 edit(u,'if(!team_station(i-5,&s)) return;\n#if CONFIG_APRS_RX','if(!team_station(i-6,&s)) return;\n#if CONFIG_APRS_RX\n if(s.type==APRS_T_ITEM) { team_station_context=true;str_copy(station_call,sizeof station_call,s.call);ui_push(SCR_APRS_STATION,0);return; }')
 edit(u,'ST_TEAM_FOUND, ST_TEAM_EMERGENCY, ST_COUNT','ST_TEAM_FOUND, ST_TEAM_EMERGENCY, ST_PIN_LAT, ST_PIN_LON, ST_COUNT')
 edit(u,'((row==ST_TEAM_FOUND || row==ST_TEAM_EMERGENCY) && !team_station_context) ||','((row==ST_TEAM_FOUND || row==ST_TEAM_EMERGENCY) && (!team_station_context || s->type==APRS_T_ITEM)) ||')
 edit(u,'(row == ST_RANGE && !range) ||','((row==ST_PIN_LAT || row==ST_PIN_LON) && s->type!=APRS_T_ITEM) ||\n            (row == ST_RANGE && !range) ||')
 edit(u,'if (i == 0) {\n\t\tstr_copy(it->label, sizeof it->label, TR(WORD_MESSAGE, "Message"));','if (i == 0) {\n        if(found && s.type==APRS_T_ITEM) { str_copy(it->label,sizeof it->label,s.text);return; }\n\t\tstr_copy(it->label, sizeof it->label, TR(WORD_MESSAGE, "Message"));')
 edit(u,'case ST_TEAM_FOUND: label="Found subject";','case ST_PIN_LAT: label="Latitude";sb_degrees(&b,s.lat);break;\n case ST_PIN_LON: label="Longitude";sb_degrees(&b,s.lon);break;\n case ST_TEAM_FOUND: label="Found subject";')
 edit(u,'\t\tui_aprs_compose(station_call);','\t\taprs_station_t pin; if(ui_svc_aprs_station_find(station_call,&pin) && pin.type==APRS_T_ITEM) return;\n\t\tui_aprs_compose(station_call);')
 edit(u,'const ui_scr_def_t ui_teamtrack_screen={','''static const char *const pin_labels[]={"FOUND SUBJECT","EMERGENCY","HAZARD","RENDEZVOUS","SEARCH POINT","AREA CLEARED"};
static uint16_t pin_count(void) { return sizeof pin_labels/sizeof *pin_labels; }
static const char *pin_title(void) { return "Drop labeled pin"; }
static void pin_item(uint16_t i,ui_item_t *it) {
 if(i>=pin_count()) return;
 str_copy(it->label,sizeof it->label,pin_labels[i]);
 if(i<2) str_copy(it->value,sizeof it->value,"Hold OK");
}
static void pin_select(uint16_t i,bool hold) {
 if(i>=pin_count()) return;
 if(i<2 && !hold) { ui_toast("Hold OK to confirm");return; }
 if(!team_allowed()) { ui_toast("Select an allowed simplex channel");return; }
#if CONFIG_APRS_AFSK && CONFIG_APRS_RX
 aprs_cfg_t c;ui_svc_aprs_cfg(&c);
 if(c.region!=APRS_REGION_CUSTOM || c.freq_hz!=ui_view()->ch.rx_hz) { ui_toast("Configure direct APRS first");return; }
 ui_toast(aprs_send_team_pin(pin_labels[i])?"Pin queued":"No live fix or radio unavailable");
#else
 ui_toast("APRS unavailable");
#endif
}
const ui_scr_def_t ui_team_pin_screen={
 .name="team-pin",.flags=SF_LIST|SF_FIELD,.title=pin_title,.count=pin_count,.item=pin_item,.select=pin_select
};
const ui_scr_def_t ui_teamtrack_screen={''')
 edit(u,'#include "ui_svc_aprs.h"','#include "ui_svc_aprs.h"\n#include "aprs/aprs_fmt.h"')
 # Make drop-pin first and hide channel permission as a separate action.
 edit(u,'return 6+n;','return 5+n;')
 edit(u,'static const char *const names[]={"Channel permission","Configure direct APRS","Send position now","Automatic reports","APRS settings","Drop labeled pin"};','static const char *const names[]={"Drop labeled pin","Join channel team","Send position now","Automatic reports","APRS settings"};')
 edit(u,'if(i<6) {','if(i<5) {')
 edit(u,'if(i==0) sb_str(&b,team_allowed()?"Allowed":"Not allowed");','if(i==1) sb_str(&b,team_allowed()?"Ready":"Not allowed");')
 edit(u,'if(!team_station(i-6,&s)) return;\n sbuf_t t;','if(!team_station(i-5,&s)) return;\n sbuf_t t;')
 edit(u,'if(!team_station(i-6,&s)) return;\n#if CONFIG_APRS_RX','if(!team_station(i-5,&s)) return;\n#if CONFIG_APRS_RX')
 edit(u,'if(i==0) { ui_toast("Enable and select channels in CPS"); return; }','if(i==0) { ui_push(SCR_TEAM_PIN,0); return; }')
 edit(u,' if(i==5) { ui_push(SCR_TEAM_PIN,0);return; }\n','')
 edit(u,'ui_svc_aprs_set_cfg(&c);ui_toast("Direct APRS ready");return;','ui_svc_aprs_set_cfg(&c);ui_toast(ui_svc_aprs_send_now()?"Team joined; position queued":"Team ready; no position sent");return;')
 # No TX on FRS/GMRS: existing amateur RF check remains; avoid pin activation when class not built.
 # Pin name is distinct from station names and never mistaken for a message recipient.
