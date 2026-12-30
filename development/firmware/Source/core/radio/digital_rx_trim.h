// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 lyra XE1POC (changes)
#ifndef RFOUNDRY_DIGITAL_RX_TRIM_H
#define RFOUNDRY_DIGITAL_RX_TRIM_H

#include <stdint.h>
#include "config.h"

#define DIGITAL_RX_TRIM_MAX 3
#define DIGITAL_RX_BOOST_MAX 2
#define DIGITAL_RX_TRIM_DB 6
// Stored step 6 is "Auto up" (a gain that rises only for a quiet voice) and 7 is "Auto level" (a gain that also falls
// for a loud one, so every talker plays at one level); see digital_rx_trim.c. The settings list and the debug link
// carry them as these out-of-range dB values, so no real level can collide with them
#define DIGITAL_RX_AUTO_STEP (DIGITAL_RX_TRIM_MAX + DIGITAL_RX_BOOST_MAX + 1)
#define DIGITAL_RX_AUTO_LEVEL_STEP (DIGITAL_RX_AUTO_STEP + 1)
#define DIGITAL_RX_AUTO_VALUE 127
#define DIGITAL_RX_AUTO_LEVEL_VALUE 126

#if CONFIG_DIGITAL_RX_TRIM
static inline uint8_t digital_rx_trim_step(uint8_t stored)
{
	return stored <= DIGITAL_RX_AUTO_LEVEL_STEP ? stored : 0;
}

static inline int8_t digital_rx_trim_db(uint8_t stored)
{
	uint8_t step = digital_rx_trim_step(stored);
	if (step == DIGITAL_RX_AUTO_STEP)
		return DIGITAL_RX_AUTO_VALUE;
	if (step == DIGITAL_RX_AUTO_LEVEL_STEP)
		return DIGITAL_RX_AUTO_LEVEL_VALUE;
	return (int8_t)((step <= DIGITAL_RX_TRIM_MAX ? -(int)step : step - DIGITAL_RX_TRIM_MAX) * DIGITAL_RX_TRIM_DB);
}

static inline int8_t digital_eq_db(int db)
{
	return db >= -12 && db <= 12 && db % 3 == 0 ? (int8_t)db : 0;
}
void digital_rx_eq_set(int bass, int treble);
void digital_rx_trim_set(uint8_t step);
// Apply to one decoded receive block before any UI sounds are mixed into it.
void digital_rx_trim_apply(int16_t *speaker);
// The gain an Auto setting last applied, Q8 (256 = unity); 256 in every other setting. For tests and diagnostics
uint16_t digital_rx_trim_auto_gain(void);
#else
static inline void digital_rx_trim_apply(int16_t *speaker)
{
	(void)speaker;
}
#endif
#endif
