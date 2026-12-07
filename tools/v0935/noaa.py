def apply(root):
    p=root/'core/radio/radio_sm.c'
    s=p.read_text()
    def edit(a,b):
        nonlocal s
        assert s.count(a)==1, a
        s=s.replace(a,b)
    edit('sm->view.state!=RS_IDLE || sm->view.monitor ||','(sm->view.state!=RS_IDLE && sm->view.state!=RS_RX) || sm->view.monitor ||')
    edit('  hh_saved=sm->view;\n  hh_base_mode=sm->base_mode;', '  hh_saved=sm->view;\n  hh_base_mode=sm->base_mode;\n  rx2_release(sm);')
    edit(' bool heard=hh_kind==HH_FM ? st.rssi_dbm>-100 : st.carrier && (sm->view.ch.rx_tone.type==TONE_NONE || st.tone_ok);\n sm->view.state=(hh_kind==HH_FM || heard)?RS_RX:RS_IDLE;', ''' bool heard=hh_kind==HH_FM ? st.rssi_dbm>-100 : carrier_heard(sm,st.noise) && (sm->view.ch.rx_tone.type==TONE_NONE || st.tone_ok);''')
    edit(' sm->view.hh_listen_scan=hh_scan;\n outputs(sm);changed(sm);',''' // NOAA broadcasts continuously. Manual listening must not depend on the carrier flag.
 // Keep the speaker muted during NOAA scans and while the synthesizer settles.
 bool audio_on = !sm->view.hh_listen_fault && (uint32_t)(now-hh_tuned)>=100u &&
     (hh_kind==HH_WX ? !hh_scan : (hh_kind==HH_FM || heard));
 sm->view.state=audio_on?RS_RX:RS_IDLE;
 sm->view.hh_listen_scan=hh_scan;
 outputs(sm);changed(sm);''')
    p.write_text(s)
    p=root/'core/ui/ui_menus.c'
    s=p.read_text()
    edit('if(ui_view()->state!=RS_IDLE || ui_view()->scan || ui_view()->hotspot)', 'if((ui_view()->state!=RS_IDLE && ui_view()->state!=RS_RX) || ui_view()->scan || ui_view()->hotspot)')
    p.write_text(s)
    p=root/'core/ui/ui_aprs.c'
    s=p.read_text()
    start=s.index('static bool team_allowed(void)\n{')
    end=s.index('static bool team_station(',start)
    s=s[:start]+'''static const char *team_denial(void)
{
 const radio_view_t *v=ui_view();
 if(!team_enabled()) return "Enable TeamTrack in CPS";
 if(v->vfo) return "Select a stored channel";
 if(v->ch.rx_only) return "Channel is receive only";
 if(v->ch.mode!=RADIO_MODE_FM) return "Select analog FM";
 if(v->ch.rx_hz!=v->ch.tx_hz) return "RX and TX must match";
 if(!((v->ch.rx_hz>=144000000u && v->ch.rx_hz<=148000000u) ||
      (v->ch.rx_hz>=420000000u && v->ch.rx_hz<=450000000u))) return "Select amateur channel";
 for(unsigned i=0;i<10;i++) {
  uint8_t b[8];uint32_t x;
  if(codeplug_kv_uint(b,codeplug_kv_get(0x51+i,b,sizeof b),&x) && x && x==v->channel_number) return NULL;
 }
 return "Allow channel in CPS Radio";
}
static bool team_allowed(void) { return team_denial()==NULL; }
'''+s[end:]
    s=s.replace("static bool team_allowed(void);","static bool team_allowed(void);\nstatic const char *team_denial(void);")
    s=s.replace('ui_toast("Select an allowed simplex channel")','ui_toast(team_denial())').replace('ui_toast("Select an allowed channel")','ui_toast(team_denial())')
    s=s.replace('team_allowed()?"Ready":"Not allowed"','team_allowed()?"Ready":team_denial()')
    p.write_text(s)
