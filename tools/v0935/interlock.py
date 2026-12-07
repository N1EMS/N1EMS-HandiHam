from pathlib import Path
def apply(root):
 def edit(file,a,b):
  p=root/file;s=p.read_text()
  if s.count(a)!=1: raise RuntimeError(f'{file}: {a[:80]}')
  p.write_text(s.replace(a,b))
 r='core/radio/radio_sm.c'
 edit('core/radio/radio.h',' bool pager_on;',' bool pager_on, bpw_enabled, bpw_listening;')
 edit(r,'bpw_enabled=bpw_key(0x20,0)==1;','bpw_enabled=bpw_key(0x20,0)==1;\n sm->view.bpw_enabled=bpw_enabled;\n changed(sm);')
 edit(r,'if (bpw_enabled && req->type==RREQ_DUAL) return;','if (bpw_enabled && req->type==RREQ_DUAL && (((uint32_t)req->arg | req->arg2) & RADIO_DUAL_SEL)) {\n  sm->view.dual_stops++; changed(sm); return;\n }')
 edit(r,'if (bpw_enabled && dual_running(sm)) scan_stop(sm,true,now_ms);','''if (bpw_enabled && dual_running(sm) && !sm->ptt && sm->view.state!=RS_TX) {
#if CONFIG_SCAN
  scan_stop_asked(sm,true,now_ms);
#endif
 }''')
 edit(r,'now-bpw_last<2000u','now-bpw_last<(sm->view.ch.mode==RADIO_MODE_DMR?450u:200u)')
 edit(r,'now-bpw_start>=700u','now-bpw_start>=900u')
 edit(r,'bpw_active=false;\n bpw_last=now;','bpw_active=false;\n sm->view.bpw_listening=false;\n bpw_last=now;')
 # Configure the decoder once, through the normal tested tune path.
 edit(r,'pager_caps[0] = cap; pager_all = all;','''pager_caps[0] = cap; pager_all = all;
        if (bpw_active) {
            cap=0; baud=bpw_baud==2400?2400:1200; valid=true; pager_all=bpw_all;
            for(unsigned i=0;i<10;i++) {
                pager_caps[i]=bpw_cap[i]<=2097151u?bpw_cap[i]:UINT32_MAX;
                pager_alerts[i]=bpw_alert[i]<=9?bpw_alert[i]:0;
            }
#if CONFIG_BEEP
            pager_gain=bpw_gain<=100?bpw_gain:100;
            pager_repeat=bpw_repeat;
#endif
        }''')
 p=root/r;s=p.read_text();a=s.index(' bool tuned=tune(sm,now);',s.index('static bool bpw_tick')); b=s.index(' bpw_start=now;',a)
 s=s[:a]+''' bpw_active=true;
 bool tuned=tune(sm,now);
 bpw_active=tuned && pager.active;
 sm->view=bpw_foreground;
 sm->view.bpw_listening=bpw_active;
'''+s[b:];p.write_text(s)
 # Prevent queued and persistent UI re-arms, not just manual start.
 u='core/ui/ui_dual.c'
 edit(u,'\t// Another task (the debug link) stopped the watch or selected the other channel: asked for, as a key would be','''#if CONFIG_AIR
 if (v->bpw_enabled) {
  bool redraw=d->on;
  if (d->on) stop(false);
  if (resume) {
   resume=false;
   int32_t code=ui_svc_setting_get(UI_SET_DUAL_B);
   if (code & UI_DUAL_ON) ui_svc_setting_set(UI_SET_DUAL_B,code & UI_DUAL_CODE);
  }
  return redraw;
 }
#endif
\t// Another task (the debug link) stopped the watch or selected the other channel: asked for, as a key would be''')
 edit('core/ui/ui_svc_radio.c','\tstatic zone_t z;\t// static: not on the UI task\'s stack\n\tradio_dual_ref_t r[2];','''#if CONFIG_AIR
 if (ui_svc_view.bpw_enabled) return false;
#endif
\tstatic zone_t z;\t// static: not on the UI task's stack
\tradio_dual_ref_t r[2];''')
 edit('core/ui/ui_screens.c','    int y = ui_draw_top(v, s, v->vfo ? "VFO" : NULL, v->vfo || s->home_no_zone ? NULL : v->zone_name) + 2;','''    const char *prefix = v->vfo ? "VFO" : NULL;
#if CONFIG_AIR
    if (v->bpw_enabled) prefix = v->bpw_listening ? "BPW RX" : "BPW";
#endif
    int y = ui_draw_top(v, s, prefix, v->vfo || s->home_no_zone ? NULL : v->zone_name) + 2;''')
 # A settings update can arrive outside radio_sm_request; restore before it can retune.
 p=root/r;s=p.read_text()
 a='void radio_sm_set_settings('
 i=s.index(a); j=s.index('{',i)
 # Only add if this is the definition (source has no earlier prototype).
 s=s[:j+1]+'''
#if CONFIG_AIR
 bpw_restore(sm,now_ms);
#endif
'''+s[j+1:]
 # bpw_restore definition is later than settings function: forward declaration.
 s=s.replace('static bool bpw_active, bpw_enabled, bpw_restore_failed;','static bool bpw_active, bpw_enabled, bpw_restore_failed;\nstatic void bpw_restore(radio_sm_t *, uint32_t);')
 p.write_text(s)
 edit(r,' bpw_foreground=sm->view;','''#if CONFIG_DMR
 if (sm->view.ch.mode==RADIO_MODE_DMR && (sm->view.dmr.state==RDMR_RX || sm->view.dmr.state==RDMR_RX_OTHER || sm->view.dmr.reply_active || parked(&sm->view.ch))) return false;
#endif
#if CONFIG_VOX
 if (sm->view.vox_on) return false;
#endif
 bpw_foreground=sm->view;''')
