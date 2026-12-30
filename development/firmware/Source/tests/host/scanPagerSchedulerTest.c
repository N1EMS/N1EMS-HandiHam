// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include "radio/scan.h"
#include "pocsag/pocsag_watch.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static bool usable(uint16_t pos, void *ctx){(void)ctx;return pos!=1;}
static void run(unsigned kind, unsigned dwell, uint32_t start)
{
 scan_t s={0};
 scan_cfg_t c={.settle_ms=25,.dwell_ms=dwell,.probe_ms=450,.sync_ms=1500,
               .carrier_hold_ms=150,.resume=SCAN_RESUME_CARRIER,.priority=true};
 scan_begin(&s,kind,&c,start);
 assert(scan_poll(&s,start+dwell-1,false,false,false)==SCAN_ACT_NONE);
 assert(scan_poll(&s,start+dwell,false,false,false)==SCAN_ACT_NEXT);
 assert(scan_can_page_at_boundary(&s,SCAN_PH_LISTEN,false,false,false));
 assert(!scan_can_page_at_boundary(&s,SCAN_PH_LISTEN,true,false,false));
 assert(!scan_can_page_at_boundary(&s,SCAN_PH_LISTEN,false,true,false));
 assert(!scan_can_page_at_boundary(&s,SCAN_PH_LISTEN,false,false,true));
 assert(!scan_can_page_at_boundary(&s,SCAN_PH_PROBE,false,false,false));
 assert(!scan_can_page_at_boundary(&s,SCAN_PH_HOLD,false,false,false));
 assert(!scan_can_page_at_boundary(&s,SCAN_PH_RESUME,false,false,false));
 assert(!scan_can_page_at_boundary(&s,SCAN_PH_PAUSED,false,false,false));
 s.peeking=true;assert(!scan_can_page_at_boundary(&s,SCAN_PH_LISTEN,false,false,false));s.peeking=false;
 s.returning_from_peek=true;assert(!scan_can_page_at_boundary(&s,SCAN_PH_LISTEN,false,false,false));s.returning_from_peek=false;
 assert(scan_next_pos(&s,4,usable,NULL)==2);
 scan_tuned(&s,start+dwell);
 uint32_t steps=s.steps, pos=s.sweep_pos, priority=s.since_priority;
 s.quiet_samples=2;s.heard=true;s.synced=true;s.stop_min_ok=true;
 // Pager has occupied the one RF chain; the next voice stop still needs a full dwell.
 uint32_t restored=start+dwell+600;
 scan_resume_dwell(&s,restored);
 assert(s.steps==steps&&s.sweep_pos==pos&&s.since_priority==priority);
 assert(!s.heard&&!s.synced&&!s.quiet_samples&&!s.stop_min_ok);
 assert(scan_poll(&s,restored+dwell-1,false,false,false)==SCAN_ACT_NONE);
 assert(scan_poll(&s,restored+dwell,false,false,false)==SCAN_ACT_NEXT);
 assert(scan_next_pos(&s,4,usable,NULL)==3);
 // Strong/unsynchronized digital carriers keep their full probe/late-entry time.
 scan_tuned(&s,restored+dwell);
 assert(scan_poll(&s,restored+2*dwell,false,true,false)==SCAN_ACT_NONE);
 assert(s.phase==SCAN_PH_PROBE);
 assert(!scan_can_page_at_boundary(&s,s.phase,false,false,false));
}
int main(void)
{
 for(unsigned dwell=25;dwell<=75;dwell+=25){
  run(SCAN_ZONE,dwell,1000);
  run(SCAN_VFO,dwell,UINT32_MAX-200);
 }
 scan_t d={.kind=SCAN_DUAL};
 assert(!scan_can_page_at_boundary(&d,SCAN_PH_LISTEN,false,false,false));
 // Predetermined wake phases and elapsed slots, including timer wrap.
 for(unsigned i=0;i<3;i++){
  uint32_t baud=(uint32_t[]){512,1200,2400}[i], t=UINT32_MAX-100;
  uint32_t period=pocsag_watch_interval(baud), probe=pocsag_watch_probe_ms(baud);
  pocsag_watch_clock_t w;
  pocsag_watch_reset(&w,baud,t);
  assert(!pocsag_watch_due(&w,t+period-1));
  assert(pocsag_watch_due(&w,t+period));
  pocsag_watch_begin(&w,baud,t+period+10);
  assert(w.next_ms==t+2*period);
  uint32_t start=w.started_ms;
  assert(!pocsag_watch_done(&w,baud,start+probe-1,false,false,0));
  assert(pocsag_watch_done(&w,baud,start+probe,false,false,0));
  // A preamble near the end of a probe gets a complete acquisition window.
  pocsag_watch_begin(&w,baud,t+2*period);
  start=w.started_ms;
  assert(!pocsag_watch_done(&w,baud,start+probe-1,true,false,0));
  uint32_t acquired=start+probe-1+(576000u+baud-1u)/baud;
  assert(!pocsag_watch_done(&w,baud,acquired,false,false,0));
  uint32_t sync_time=acquired+32u*1000u/baud;
  assert(!pocsag_watch_done(&w,baud,sync_time,false,true,1));
  uint32_t batch=(544000u+baud-1u)/baud;
  // A live sequence of sync words keeps ownership, even past the old 12s cap.
  for(unsigned n=2;n<=50;n++){
   assert(!pocsag_watch_done(&w,baud,sync_time+batch-1,false,true,n-1));
   sync_time+=batch;
   assert(!pocsag_watch_done(&w,baud,sync_time,false,true,n));
  }
  assert(pocsag_watch_done(&w,baud,sync_time+pocsag_watch_sync_limit(baud),false,true,50));
  assert(pocsag_watch_done(&w,baud,sync_time+batch,false,false,50));
  pocsag_watch_skip_elapsed(&w,baud,sync_time+batch);
  assert(!pocsag_watch_due(&w,sync_time+batch));
 }
 puts("PASS scanner/pager scheduler: quiet-only probe, 25/50/75 ms fresh dwell, priority/order preserved, digital carrier protection, dual exclusion and tick wrap.");
 return 0;
}
