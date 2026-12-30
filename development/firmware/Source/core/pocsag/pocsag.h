#ifndef HH_POCSAG_H
#define HH_POCSAG_H
#include <stdint.h>
#include <stdbool.h>
#define POCSAG_MAX_BITS 1120
/* Callback receives packed message bits, first received bit in bit 7. */
typedef void (*pocsag_cb)(void *,uint32_t,unsigned,const uint8_t *,unsigned,bool);
typedef struct {
 uint32_t shift, cap, filter, corrected, rejected, syncs;
 unsigned count, slot, bits, function;
 unsigned preamble_run;
 bool preamble_seen, preamble_level, preamble_valid;
 bool locked, inverted, active, all, truncated;
 uint8_t data[POCSAG_MAX_BITS/8];
 pocsag_cb cb; void *ctx;
} pocsag_t;
void pocsag_init(pocsag_t *,uint32_t,bool,pocsag_cb,void *);
void pocsag_bit(pocsag_t *,unsigned);
void pocsag_gap(pocsag_t *);
int pocsag_correct(uint32_t *);
unsigned pocsag_text(const uint8_t *,unsigned,bool,char *,unsigned);
#endif
