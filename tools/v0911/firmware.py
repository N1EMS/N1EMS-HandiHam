from pathlib import Path
import sys
root=Path(sys.argv[1]); p=root/'core/radio/radio_sm.c'; s=p.read_text()
def rep(a,b):
 global s
 if s.count(a)!=1: raise RuntimeError('Anchor mismatch: '+a)
 s=s.replace(a,b)
rep('static bool scan_listens(const channel_t *ch, uint16_t number)','static bool scan_listens(const channel_t *ch, uint16_t number, bool dual)')
rep('if (ch->kind == CODEPLUG_KIND_POCSAG || ch->mode == RADIO_MODE_POCSAG || parked(ch) ||','if (ch->kind == CODEPLUG_KIND_POCSAG || ch->mode == RADIO_MODE_POCSAG)\n\t\treturn dual && CONFIG_AIR && board.baseband && ch->mode == RADIO_MODE_POCSAG && !parked(ch);\n\tif (parked(ch) ||')
for a,b in [('scan_listens(&ch, number)','scan_listens(&ch, number, true)'),('scan_listens(&ch, sm->zone.channels[pos])','scan_listens(&ch, sm->zone.channels[pos], false)'),('scan_listens(ch, z->channels[r->pos])','scan_listens(ch, z->channels[r->pos], true)'),('scan_listens(&sm->view.ch, 0)','scan_listens(&sm->view.ch, 0, false)')]: rep(a,b)
rep('if (air_mode(ch.mode)) {\n\t\treturn false;','if (air_mode(ch.mode) || ch.mode == RADIO_MODE_POCSAG) {\n\t\treturn false;')
# Dedicated paging visit before ordinary dual peek/resume logic; preserve locked batches until loss of sync.
rep('scan_t *sc = &sm->scan;\n#if CONFIG_DUAL_WATCH\n\tif (sc->kind == SCAN_DUAL && board.rx2', '''scan_t *sc = &sm->scan;
#if CONFIG_AIR && CONFIG_DUAL_WATCH
 if (sc->kind == SCAN_DUAL && sm->view.ch.mode == RADIO_MODE_POCSAG) {
  uint32_t age = now_ms - sc->tuned_ms;
  bool locked = pager.active && pager.rx.decoder.locked;
  bool carrier = scan_carrier_heard(sm, st, now_ms);
  // Allow a full 1200-baud preamble and sync; longer on carrier.
  if (sm->view.monitor || locked || age < 650u || (carrier && age < 1400u)) {
   scan_publish(sm);
   return;
  }
  sm->dual_peek = false;
  scan_step(sm, now_ms);
  return;
 }
#endif
#if CONFIG_DUAL_WATCH
\tif (sc->kind == SCAN_DUAL && board.rx2''')
p.write_text(s)
p=root/'core/ui/ui_dual.c'; s=p.read_text(); rep('static uint8_t shown_mode(const channel_t *c)\n{','static uint8_t shown_mode(const channel_t *c)\n{\n if (c->kind == CODEPLUG_KIND_POCSAG) return RADIO_MODE_POCSAG;\n if (c->kind == CODEPLUG_KIND_SELECTIVE) return RADIO_MODE_FM;'); p.write_text(s)
for name in ('ui.c','ui_menus.c'):
 p=root/'core/ui'/name; s=p.read_text(); p.write_text(s.replace('0x0910','0x0911'))
