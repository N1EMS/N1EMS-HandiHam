from pathlib import Path
def apply(root):
 def edit(file,a,b):
  p=root/file;s=p.read_text()
  if s.count(a)!=1: raise RuntimeError(f'{file}: {a[:100]}')
  p.write_text(s.replace(a,b))
 h='core/radio/hh_listen.h'; r='core/radio/radio_sm.c'; u='core/ui/ui_menus.c'
 edit(h,'HH_EXIT, HH_FM, HH_WX, HH_MARINE','HH_EXIT, HH_FM, HH_WX, HH_MARINE, HH_FRS, HH_GMRS, HH_MURS')
 edit(h,'HH_CH16, HH_SELECT=100','HH_CH16, HH_TONE_NEXT, HH_TONE_PREV, HH_PRIORITY, HH_SAVE_PRIORITY, HH_SELECT=100')
 edit(h,'#endif','''/* FCC 95.563, 95.1763, 95.2763: receive only. */
static inline uint32_t hh_service_hz(unsigned k,unsigned i)
{
 if(k==HH_WX) return hh_wx_hz[i];
 if(k==HH_MARINE) return hh_marine_hz[i];
 if(k==HH_MURS) { static const uint32_t f[]={151820000u,151880000u,151940000u,154570000u,154600000u}; return f[i]; }
 if(i<7) return 462562500u+i*25000u;
 if(i<14) return 467562500u+(i-7)*25000u;
 if(i<22) return 462550000u+(i-14)*25000u;
 return 467550000u+(i-22)*25000u;
}
static inline unsigned hh_service_n(unsigned k)
{
 return k==HH_WX?HH_WX_N:k==HH_MARINE?HH_MARINE_N:k==HH_FRS?22:k==HH_GMRS?30:k==HH_MURS?5:206;
}
static inline const char *hh_service_name(unsigned k)
{
 return k==HH_FM?"Broadcast FM":k==HH_WX?"NOAA Weather":k==HH_MARINE?"Marine (RX)":k==HH_FRS?"FRS (RX)":k==HH_GMRS?"GMRS (RX)":"MURS (RX)";
}
#endif''')
 edit(r,'static uint8_t hh_best_index;','''static uint8_t hh_best_index;
static uint8_t hh_priority[HH_MURS+1];
static uint16_t hh_tone_index;
''')
 edit(r,' if(hh_kind==HH_WX) hh_freq=hh_wx_hz[hh_index];\n if(hh_kind==HH_MARINE) hh_freq=hh_marine_hz[hh_index];',' if(hh_kind!=HH_FM) hh_freq=hh_service_hz(hh_kind,hh_index);')
 edit(r,' sm->view.ch.bw=RADIO_BW_25K;',''' sm->view.ch.bw=(hh_kind==HH_FRS || (hh_kind==HH_GMRS && hh_index<14) || (hh_kind==HH_MURS && hh_index<3))?RADIO_BW_12K5:RADIO_BW_25K;
 if(hh_kind>=HH_FRS) sm->view.ch.rx_tone=tones_picker(hh_tone_index);''')
 edit(r,'int n=hh_kind==HH_WX?HH_WX_N:HH_MARINE_N;','int n=(int)hh_service_n(hh_kind);')
 edit(r,'if(kind>HH_MARINE) return;','if(kind>HH_MURS) return;')
 edit(r,'kind==HH_WX?hh_wx_hz[0]:hh_marine_hz[9]','hh_service_hz(kind,0)')
 edit(r,'hh_freq=99500000u;hh_scan=0;','hh_freq=99500000u;hh_scan=0;hh_tone_index=0;')
 edit(r,'hh_remaining=kind==HH_FM?206:kind==HH_WX?HH_WX_N:HH_MARINE_N;','hh_remaining=hh_service_n(kind);')
 edit(r,' else if(action>=HH_SELECT && kind!=HH_FM && action-HH_SELECT<(kind==HH_WX?HH_WX_N:HH_MARINE_N)) {',''' else if(action==HH_TONE_NEXT && kind>=HH_FRS) { hh_tone_index=(hh_tone_index+1)%TONES_PICKER_COUNT; hh_listen_tune(sm,now); }
 else if(action==HH_TONE_PREV && kind>=HH_FRS) { hh_tone_index=(hh_tone_index+TONES_PICKER_COUNT-1)%TONES_PICKER_COUNT; hh_listen_tune(sm,now); }
 else if(action==HH_SAVE_PRIORITY && kind>=HH_FRS) { hh_priority[kind]=hh_index; }
 else if(action==HH_PRIORITY && kind>=HH_FRS) { hh_index=hh_priority[kind]; hh_listen_tune(sm,now); }
 else if(action>=HH_SELECT && kind!=HH_FM && action-HH_SELECT<hh_service_n(kind)) {''')
 edit(r,'bool heard=hh_kind==HH_FM ? st.rssi_dbm>-100 : st.carrier;','bool heard=hh_kind==HH_FM ? st.rssi_dbm>-100 : st.carrier && (sm->view.ch.rx_tone.type==TONE_NONE || st.tone_ok);')
 edit(u,'return listen_kind()==HH_FM?"Broadcast FM":listen_kind()==HH_WX?"NOAA Weather":"Marine (RX)";','return hh_service_name(listen_kind());')
 edit(u,'return listen_kind()==HH_FM?6:listen_kind()==HH_WX?4+HH_WX_N:4+HH_MARINE_N;','return listen_kind()==HH_FM?6:(listen_kind()>=HH_FRS?6:4)+hh_service_n(listen_kind());')
 edit(u,'str_copy(it->label,sizeof it->label,kind==HH_WX?"Stop scan":"Channel 16");','str_copy(it->label,sizeof it->label,kind==HH_WX?"Stop scan":kind==HH_MARINE?"Channel 16":"Priority channel");')
 edit(u,' } else {\n  unsigned n=i-4; sbuf_t label;',''' } else if(kind>=HH_FRS && i==4) {
  str_copy(it->label,sizeof it->label,"RX tone (hold: previous)");
  sb_tone(&b,&v->ch.rx_tone);
 } else if(kind>=HH_FRS && i==5) {
  str_copy(it->label,sizeof it->label,"Save priority");
 } else {
  unsigned n=i-(kind>=HH_FRS?6:4); sbuf_t label;''')
 edit(u,'sb_u32(&label,kind==HH_WX?n+1:hh_marine_ch[n],1);','''if(kind==HH_GMRS && n>=22) { sb_str(&label,"Input "); sb_u32(&label,n-7,1); }
  else sb_u32(&label,kind==HH_MARINE?hh_marine_ch[n]:n+1,1);''')
 edit(u,'sb_freq(&b,kind==HH_WX?hh_wx_hz[n]:hh_marine_hz[n]);','sb_freq(&b,hh_service_hz(kind,n));')
 edit(u,'else if(i==3) radio_req_hh_listen(kind,kind==HH_WX?HH_STOP:HH_CH16);\n else radio_req_hh_listen(kind,HH_SELECT+i-4);','''else if(i==3) radio_req_hh_listen(kind,kind==HH_WX?HH_STOP:kind==HH_MARINE?HH_CH16:HH_PRIORITY);
 else if(kind>=HH_FRS && i==4) radio_req_hh_listen(kind,hold?HH_TONE_PREV:HH_TONE_NEXT);
 else if(kind>=HH_FRS && i==5) radio_req_hh_listen(kind,HH_SAVE_PRIORITY);
 else radio_req_hh_listen(kind,HH_SELECT+i-(kind>=HH_FRS?6:4));''')
 edit(u,'T_HH_FM, T_HH_WX, T_HH_MARINE, T_COUNT','T_HH_FM, T_HH_WX, T_HH_MARINE, T_HH_FRS, T_HH_GMRS, T_HH_MURS, T_TEAMTRACK, T_COUNT')
 edit(u,'if(i==T_HH_WX || i==T_HH_MARINE) return true;','if(i>=T_HH_WX && i<=T_HH_MURS) return true;\n if(i==T_TEAMTRACK) return CONFIG_APRS && CONFIG_APRS_RX;')
 edit(u,'i==T_HH_FM?"Broadcast FM":i==T_HH_WX?"NOAA Weather":"Marine (RX)"','i==T_TEAMTRACK?"TeamTrack":hh_service_name(i-T_HH_FM+HH_FM)')
 edit(u,'case T_HH_FM: case T_HH_WX: case T_HH_MARINE:','''case T_TEAMTRACK: ui_push(SCR_TEAMTRACK,0); return;
 case T_HH_FM: case T_HH_WX: case T_HH_MARINE: case T_HH_FRS: case T_HH_GMRS: case T_HH_MURS:''')
 edit(u,'tool==T_HH_FM?HH_FM:tool==T_HH_WX?HH_WX:HH_MARINE','tool-T_HH_FM+HH_FM')
