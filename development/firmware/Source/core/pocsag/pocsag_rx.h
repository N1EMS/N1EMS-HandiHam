#ifndef HH_POCSAG_RX_H
#define HH_POCSAG_RX_H
#include "pocsag.h"
typedef struct {
 pocsag_t decoder;
 uint32_t rate, baud, phase;
 int16_t threshold;
 bool seen, level;
} pocsag_rx_t;
bool pocsag_rx_init(pocsag_rx_t *,uint32_t rate,uint32_t baud,int16_t threshold,uint32_t cap,bool all,pocsag_cb,void *);
void pocsag_rx_samples(pocsag_rx_t *,const int16_t *,unsigned);
void pocsag_rx_gap(pocsag_rx_t *);
#endif
