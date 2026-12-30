// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#ifndef HH_POCSAG_WATCH_H
#define HH_POCSAG_WATCH_H
#include <stdbool.h>
#include <stdint.h>
// Cadence is start-to-start, not an interval added after each probe.
// 576 alternating preamble bits precede the first 32-bit sync; the cadence
// is shorter than the preamble at each speed. Actual RF settling and scan
// scheduling still require an on-air sensitivity/reception test.
static inline uint32_t pocsag_watch_interval(uint32_t baud){
 return baud==2400u?100u:baud==512u?500u:220u;
}
static inline uint32_t pocsag_watch_probe_ms(uint32_t baud){
 return baud==2400u?45u:baud==512u?100u:60u;
}
static inline uint32_t pocsag_watch_baud(uint32_t baud){
 return baud==2400u||baud==512u?baud:1200u;
}
// A batch consists of 32 sync bits and 16 x 32-bit codewords.
static inline uint32_t pocsag_watch_sync_limit(uint32_t baud){
 baud=pocsag_watch_baud(baud);
 return (544000u+baud-1u)/baud+160u;
}
typedef struct {
 uint32_t next_ms, started_ms, preamble_ms, sync_ms, syncs;
 bool preamble_seen;
} pocsag_watch_clock_t;
static inline void pocsag_watch_reset(pocsag_watch_clock_t *c,uint32_t baud,uint32_t now){
 *c=(pocsag_watch_clock_t){.next_ms=now+pocsag_watch_interval(baud)};
}
static inline bool pocsag_watch_due(const pocsag_watch_clock_t *c,uint32_t now){
 return (int32_t)(now-c->next_ms)>=0;
}
// Keep a fixed monotonic phase; missed slots are coalesced, never replayed.
static inline void pocsag_watch_skip_elapsed(pocsag_watch_clock_t *c,uint32_t baud,uint32_t now){
 if(pocsag_watch_due(c,now)){
  uint32_t period=pocsag_watch_interval(baud);
  c->next_ms+=((now-c->next_ms)/period+1u)*period;
 }
}
static inline void pocsag_watch_begin(pocsag_watch_clock_t *c,uint32_t baud,uint32_t now){
 pocsag_watch_skip_elapsed(c,baud,now);
 c->started_ms=now;c->preamble_seen=false;c->syncs=0;c->sync_ms=now;
}
static inline bool pocsag_watch_done(pocsag_watch_clock_t *c,uint32_t baud,uint32_t now,
                                      bool preamble,bool locked,uint32_t syncs){
 if(syncs!=c->syncs){c->syncs=syncs;c->sync_ms=now;}
 // Valid sync takes priority: stay across as many consecutive batches as
 // arrive. If the tap stalls, the next sync deadline plus margin releases it.
 if(locked) return now-c->sync_ms>=pocsag_watch_sync_limit(baud);
 if(syncs) return true; // the decoder lost the next expected sync
 if(preamble && !c->preamble_seen){c->preamble_seen=true;c->preamble_ms=now;}
 if(c->preamble_seen){
  baud=pocsag_watch_baud(baud);
  return now-c->preamble_ms>=(608000u+baud-1u)/baud+160u;
 }
 return now-c->started_ms>=pocsag_watch_probe_ms(baud);
}
// A dedicated dual-watch pager visit has a longer empty dwell than a
// background probe. Once a preamble appears, allow a full preamble plus
// sync from that observation, not from the start of the visit.
static inline bool pocsag_visit_hold(uint32_t baud, uint32_t age, uint32_t empty_dwell,
                                   bool locked, bool had_sync, bool carrier,
                                   bool preamble, uint32_t preamble_age)
{
 if (locked) return true;
 if (had_sync) return false;
 if (age < empty_dwell) return true;
 if (baud != 2400u && baud != 512u) baud = 1200u;
 const uint32_t acquire = (608000u + baud - 1u) / baud + 160u;
 // The carrier or a spurious alternating pattern must not hold forever.
 if (age >= 2500u) return false;
 return (preamble && preamble_age < acquire) ||
        (carrier && age < empty_dwell + acquire);
}
static inline bool pocsag_dual_hold(uint32_t baud, uint32_t age,
                                   bool locked, bool had_sync, bool carrier,
                                   bool preamble, uint32_t preamble_age)
{
 return pocsag_visit_hold(baud,age,650u,locked,had_sync,carrier,preamble,preamble_age);
}
#endif
