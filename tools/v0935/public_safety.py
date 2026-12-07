def apply(root):
 def edit(rel,a,b):
  p=root/rel;s=p.read_text();assert s.count(a)==1,(rel,a[:80],s.count(a));p.write_text(s.replace(a,b))
 p=root/'core/aprs/aprs_ax25.c';s=p.read_text()
 a=s.index('bool aprs_sonde_snapshot(');b=s.index('\nbool aprs_scope_snapshot',a)
 s=s[:a]+'''bool aprs_sonde_snapshot(imet_view_t *out, uint32_t *hz, bool *active)
{
 if(out) memset(out,0,sizeof *out);
 if(hz) *hz=0;
 if(active) *active=false;
 return false;
}
'''+s[b:]
 s=s.replace('\taprs_s.sonde_running = false;\n','')
 a=s.index('\tbool sonde = r->sonde_rx');b=s.index('\tif (!want)',a)
 s=s[:a]+'''\tbool want = r->fm_rx && r->rx_hz != 0 &&
\t\t     r->rx_hz == aprs_rx_freq() && (own || rx_by_stream());
'''+s[b:]
 a=s.index('\t\tif (sonde) {');b=s.index('\t\tif (aprs_s.rx_running && own)',a)
 s=s[:a]+'''\t\taprs_s.rx_running = afsk_demod_init(&aprs_s.demod, own ? h->rx_rate_hz : 8000u, demod_frame, NULL);
'''+s[b:]
 s=s.replace('\t\tLOCK();\n\t\taprs_s.sonde_running = sonde && aprs_s.rx_running;\n\t\tUNLOCK();\n','')
 a=s.index('\t\t\tif (sonde) {');b=s.index('\n\t\t}',a)
 s=s[:a]+'\t\t\taprs_rx_audio(aprs_s.rxbuf, k, now_ms);'+s[b:]
 assert 'imet_feed(' not in s and 'imet_init(' not in s
 p.write_text(s)
 edit('core/aprs/aprs_int.h','\timet_decoder_t sonde;\n\tuint32_t sonde_hz;\n\tbool sonde_running;\n','')
 edit('core/radio/radio_sm.c','''#if CONFIG_APRS_RX
\tr.sonde_rx = r.fm_rx && sm->view.ch.rx_only && !sm->view.scan &&
\t\tr.rx_hz >= 400150000u && r.rx_hz <= 406000000u;
\tif (r.sonde_rx)
\t\tr.can_rf = false;\t// do not interrupt the sonde with an automatic APRS beacon
#endif''','')
 p=root/'core/ui/ui_aprs.c';s=p.read_text()
 s=s.replace('return 3u + frame_addresses','return 2u + frame_addresses')
 s=s.replace('''\tif (i == 2u) {
\t\tsb_str(&l, TR(SONDE_TITLE, "Weather sonde"));
\t\treturn;
\t}
\ti -= 3u;''','\ti -= 2u;')
 s=s.replace('\telse if (i == 2u) ui_push(SCR_APRS_SONDE, 0);\n','')
 s=s.replace('(ui_frame()->scr == SCR_APRS_SCOPE || ui_frame()->scr == SCR_APRS_SONDE)','(ui_frame()->scr == SCR_APRS_SCOPE)')
 a=s.index('static void sonde_decimal(');b=s.index('\n#endif',a);s=s[:a]+s[b:]
 p.write_text(s)
 edit('core/ui/ui_menus.c',', ui_aprs_sonde_screen;',';')
 edit('core/ui/ui_menus.c','\t[SCR_APRS_SONDE] = &ui_aprs_sonde_screen,\n','')
 edit('core/ui/ui_nav.h',', SCR_APRS_SONDE,',',')
 # Explicit defaults as well as build options, so the profile cannot accidentally enable removed features.
 p=root/'core/config.h';s=p.read_text()
 for name in ('UI_KAWAII','APRS_IGATE','M17','SFR','SFR_DUALPATH_RX','SFR_CWID','SATELLITE_TLE','CW'):
  import re
  s,n=re.subn(r'(#define CONFIG_'+name+r'\s+)[^\n]+',r'\g<1>0',s)
 p.write_text(s)
