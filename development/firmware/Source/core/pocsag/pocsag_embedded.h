#ifndef HH_POCSAG_EMBEDDED_H
#define HH_POCSAG_EMBEDDED_H
#include "hal_baseband.h"
#include "pocsag_rx.h"
typedef struct {
 pocsag_rx_t rx;
 const hal_baseband_t *bb;
 bool active, clock_valid;
 uint32_t next_us, gaps, samples;
 int16_t buffer[160];
} hh_pager_t;
/* Zero initialize once. Caller must own exclusive radio access, stop DMR,
 tune RF and inhibit TX before starting. All calls on same task. */
extern const char *hh_pager_status;
bool hh_pager_start(hh_pager_t *,const hal_baseband_t *,uint32_t baud,int16_t threshold,uint32_t cap,bool all,pocsag_cb,void *);
unsigned hh_pager_poll(hh_pager_t *);
void hh_pager_stop(hh_pager_t *);
#endif
