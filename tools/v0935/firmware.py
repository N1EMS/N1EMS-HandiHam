from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(file, pairs):
 p=root/file; s=p.read_text()
 for a,b in pairs:
  if s.count(a)!=1: raise RuntimeError(f'{file}: anchor mismatch {a[:90]}')
  s=s.replace(a,b)
 p.write_text(s)
edit('core/radio/radio_sm.c', [
 ('case RREQ_VFO: case RREQ_ZONE: case RREQ_ZONE_POS: case RREQ_CH_STEP:\n   break;', 'case RREQ_VFO: case RREQ_ZONE: case RREQ_ZONE_POS: case RREQ_CH_STEP:\n#if CONFIG_DUAL_WATCH\n  case RREQ_DUAL:\n#endif\n   break;'),
 ('case RADIO_MODE_POCSAG: b=BEEP_HH_POCSAG; break;', 'case RADIO_MODE_POCSAG: beep_speech("POCSAG", 255); return;'),
 ('else if (hh_pending == BEEP_HH_ZONE) beep_speech(sm->view.zone_name,20);','else if (hh_pending == BEEP_HH_ZONE) beep_speech(sm->view.zone_name,20);'),
 ('else beep_play(hh_pending, 75, false);','else if (hh_pending == BEEP_HH_POWER || hh_pending == BEEP_HH_SQUELCH) {\n                    unsigned n=hh_pending==BEEP_HH_POWER?sm->view.power:sm->view.squelch;\n                    char d[4]; unsigned i=3; d[i]=0; do { d[--i]=(char)(\'0\'+n%10); n/=10; } while(n && i);\n                    beep_speech(d+i, (unsigned)(hh_pending-BEEP_HH_FM));\n                } else beep_play(hh_pending, 75, false);')])
edit('core/radio/mic_gain.c', [('ambeVoiceSetMicGain(hw ? (uint8_t)MIC_GAIN_UNITY : step);','/* Experimental digital boost above unity; existing PCM peak limiter remains active. */\n\tambeVoiceSetMicGain(hw && step < MIC_GAIN_UNITY ? (uint8_t)MIC_GAIN_UNITY : step);')])
p=root/'core/ui/ui_screens.c'; s=p.read_text(); a=s.index('    uint8_t lit = rssi_bars(dbm);',s.index('void factory_signal')); b=s.index('\n}',a); s=s[:a]+'''    unsigned lit = rssi_bars(dbm);
    (void)on;
    gfx_fill(x,y,w,h,off);
    gfx_hline(x,y,w,fg); gfx_hline(x,y+h-1,w,fg);
    gfx_vline(x,y,h,fg); gfx_vline(x+w-1,y,h,fg);
    const color_t colors[4]={RGB565(0,220,0),RGB565(255,220,0),RGB565(255,140,0),RGB565(255,40,40)};
    if(w>2 && h>2) for(unsigned i=0;i<lit;i++) {
        int l=(w-2)*i/4, r=(w-2)*(i+1)/4;
        if(r>l) gfx_fill(x+1+l,y+1,r-l,h-2,colors[i]);
    }'''+s[b:]; p.write_text(s)
edit('core/ui/ui_screens.c', [('int sw = bh + 4;', 'int sw = bh + 8;'), ('gfx_icon_bars(rx, by - 1, sw, bh + 1, 4, rssi_bars(v->rssi_dbm), sfg, filled ? ui_col.idle : ui_col.line);','factory_signal(rx, by - 1, sw, bh + 1, v->rssi_dbm, sfg, sfg, filled ? ui_col.idle : ui_col.line);')])
for name in ('ui.c','ui_menus.c'):
 p=root/'core/ui'/name; p.write_text(p.read_text().replace('0x0911','0x0914'))

# Keep manual selection independent of stale asynchronous receiver reports.
edit('core/ui/ui_dual.c', [
 ('if (sel_asked && v->dual_sel != d->sel) {', 'if (sel_asked && v->dual_sel != d->sel && now - started_ms >= START_GRACE_MS) {'),
 ('ui_dual_ref_t *r = &ref[d->sel];\n\tif (r->vfo)', 'ui_dual_ref_t *r = &ref[d->sel];\n\td->back_to = UI_DUAL_NONE;\n\tif (r->vfo)'),
 ('if (!ref_same(&next, &ref[!d->sel]))\n\t\t\tbreak;', 'if (!ref_same(&next, &ref[!d->sel]) && radio_dual_channel_eligible(z.channels[next.pos]))\n\t\t\tbreak;'),
 ('if (ref_same(&next, r)) {', 'if (ref_same(&next, r) || ref_same(&next, &ref[!d->sel]) || !radio_dual_channel_eligible(z.channels[next.pos])) {')])

# Short release changes channel; a hold changes zone once, ignoring repeats.
edit('core/ui/ui_dual.c', [(
 """		if (ui_st.updown == 1)	// Settings > Keys > Up/Down: Zone
			ui_dual_zone_step(ev->action == ACT_NAV_UP ? 1 : -1);
		else
			step_selected(ev->action == ACT_NAV_UP ? 1 : -1);""",
 """		if (ev->gesture == GESTURE_LONG)
			ui_dual_zone_step(ev->action == ACT_NAV_UP ? 1 : -1);
		else if (press)
			step_selected(ev->action == ACT_NAV_UP ? 1 : -1);"""),
 ('while (r.pos < z.count && ref_same(&r, &ref[!d->sel]))',
  'while (r.pos < z.count && (ref_same(&r, &ref[!d->sel]) || !radio_dual_channel_eligible(z.channels[r.pos])))'),
 ('if (n < 2 && !ref[d->sel].vfo) {', 'if (n == 0 || (n < 2 && !ref[d->sel].vfo)) {')])
from pathlib import Path
import sys
root=Path(sys.argv[1])
def edit(p,a,b):
 s=p.read_text(); assert s.count(a)==1,(p,a); p.write_text(s.replace(a,b))
p=root/'core/ui/ui_screens.c'
s=p.read_text(); a=s.index('static __attribute__((noinline)) void factory_signal'); b=s.index('\n}',a)+2
s=s[:a]+s[b:]; a=s.index('\t\tint sw = bh + 8;'); b=s.index('\n\t}',a); s=s[:a]+s[b:]; p.write_text(s)
anchor='static void draw_meter(int x, int y, int w, int h, int16_t dbm)'
edit(p,anchor,'''static void hh_thin_meter(int x, int y, int w, int16_t dbm)
{
    int lit = dbm < -120 || dbm >= 0 ? 0 : (dbm + 120) * w / 60;
    if (lit > w) lit = w;
    const color_t colors[4] = {RGB565(0,220,0), RGB565(255,220,0), RGB565(255,140,0), RGB565(255,40,40)};
    gfx_fill(x,y,w,4,ui_col.line);
    for (int i=0;i<4;i++) {
        int l=i*w/4, r=(i+1)*w/4;
        if (r>lit) r=lit;
        if (r>l) gfx_fill(x+l,y,r-l,4,colors[i]);
    }
}

'''+anchor)
edit(p,'    uint32_t hz = tx ? radio_tx_frequency(v) : v->ch.rx_hz;\n    int next = s->entry ? y : factory_frequency', '    hh_thin_meter(2,y,w-4,receiving ? v->rssi_dbm : 0); y += 6;\n    uint32_t hz = tx ? radio_tx_frequency(v) : v->ch.rx_hz;\n    int next = s->entry ? y : factory_frequency')
edit(p,'    draw_meter(0, y + sm->h / 4, w - tw - sm->w, sm->h / 2, dbm ? dbm : -140);','    /* RSSI bar is now beneath the channel name. */')
edit(p,'    gfx_text(sm, x, y, fit, ui_col.fg); y += sm->h + 1;\n    sb_init(&b, buf, sizeof buf);','    gfx_text(sm, x, y, fit, ui_col.fg); y += sm->h + 1;\n    hh_thin_meter(2,y,w-4,!tx && (rx || p->busy) ? p->rssi_dbm : 0); y += 5;\n    sb_init(&b, buf, sizeof buf);')
edit(p,'    draw_meter(0, my + 1, w - right - 4, sm->h - 2, dbm ? dbm : -140);','    /* RSSI bar is now beneath the channel name. */')
p=root/'core/radio/radio_sm.c'
edit(p,'static bool pager_repeat, pager_pending, pager_repeating;','static bool pager_repeat, pager_pending, pager_repeating, pager_initial_audio;')
edit(p,'\tscan_t *sc = &sm->scan;\n#if CONFIG_AIR && CONFIG_DUAL_WATCH\n if (sc->kind == SCAN_DUAL', '''\tscan_t *sc = &sm->scan;
#if CONFIG_AIR && CONFIG_DUAL_WATCH && CONFIG_BEEP
 if (pager_initial_audio && !beep_busy()) pager_initial_audio = false;
 if (sc->kind == SCAN_DUAL && (pager_initial_audio || (pager_pending && !beep_busy() && !beep_shared_now() && sm->view.state == RS_IDLE))) {
  scan_publish(sm);
  return;
 }
#endif
#if CONFIG_AIR && CONFIG_DUAL_WATCH
 if (sc->kind == SCAN_DUAL''')
edit(p,'        beep_play((beep_t)(BEEP_PAGER_1 + pager_last_alert), pager_repeat_gain, false);','        pager_initial_audio = pager_pending;\n        beep_play((beep_t)(BEEP_PAGER_1 + pager_last_alert), pager_repeat_gain, false);')
for name in ('ui.c','ui_menus.c'):
 p=root/'core/ui'/name; p.write_text(p.read_text().replace('0x0914','0x0915'))

for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0915","0x0921"))
# Symmetric priority visits: bypass reply-hold only for FM or idle DMR.
p=root/'core/radio/radio_sm.c'
a=' if (sc->kind == SCAN_DUAL && sm->view.ch.mode == RADIO_MODE_POCSAG) {'
edit(p,a,''' if (sc->kind == SCAN_DUAL && !sm->view.monitor && sm->view.ch.mode != RADIO_MODE_POCSAG) {
  bool eligible = sm->view.ch.mode == RADIO_MODE_FM;
#if CONFIG_DMR
  eligible = eligible || (sm->view.ch.mode == RADIO_MODE_DMR && sm->view.dmr.state != RDMR_RX && sm->view.dmr.state != RDMR_RX_OTHER);
#endif
  static zone_t hh_zone;
  channel_t hh_ch;
  if (eligible && now_ms - sc->tuned_ms >= 300u &&
      dual_read(sm, &sm->dual[!sm->dual_at], &hh_zone, &hh_ch) && hh_ch.mode == RADIO_MODE_POCSAG) {
   scan_step(sm, now_ms);
   return;
  }
 }
'''+a)
# Do not let the secondary receiver optimization strand a pager on the wrong pane.
a='\tif (board.rx2 == NULL || !rx2_settings(sm, (uint8_t)!sm->dual_sel, &t) || !board.rx2->tune(&t)) {'
edit(p,a,'''#if CONFIG_AIR
 static zone_t hh_zone;
 channel_t hh_ch;
 for (unsigned i = 0; i < 2; ++i) {
  if (dual_read(sm, &sm->dual[i], &hh_zone, &hh_ch) && hh_ch.mode == RADIO_MODE_POCSAG) {
   rx2_release(sm);
   return false;
  }
 }
#endif
'''+a)

from bpw import apply
# Public firmware ships with all paging addresses unset (out-of-range sentinel).
apply(root)
assert "bpw_cap[i]=bpw_key(0x30+i,2097152u);" in (root/"core/radio/radio_sm.c").read_text()
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0921","0x0922"))
from interlock import apply as interlock
interlock(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0922","0x0923"))
from utilities import apply as utilities
utilities(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0923","0x0924"))
from services import apply as services
services(root)
from teamtrack import apply as teamtrack
teamtrack(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0924","0x0925"))
from pins import apply as pins
pins(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0925","0x0926"))
from noaa import apply as noaa
noaa(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0926","0x0927"))
from pager_panels import firmware as pager_panels
pager_panels(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0927","0x0928"))
from voice import apply as voice
voice(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0928","0x0929"))
from voice_stack import apply as voice_stack
voice_stack(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0929","0x0930"))
from public_safety import apply as public_safety
public_safety(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0930","0x0931"))

from reconcile import firmware as reconcile
reconcile(root)
for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0931","0x0932"))

for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0932","0x0933"))

for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0933","0x0934"))

for name in ("ui.c","ui_menus.c"):
 p=root/"core/ui"/name; p.write_text(p.read_text().replace("0x0934","0x0935"))
