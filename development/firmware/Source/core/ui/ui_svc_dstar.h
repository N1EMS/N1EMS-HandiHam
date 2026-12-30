// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 lyra XE1POC (changes)
// The last received D-STAR metadata and the current position used to measure its range.
#ifndef UI_SVC_DSTAR_H
#define UI_SVC_DSTAR_H

#include "config.h"
#if CONFIG_DSTAR
#include "dstar/radio_dstar.h"

enum { UI_DSTAR_POS_NONE, UI_DSTAR_POS_GPS, UI_DSTAR_POS_HOST, UI_DSTAR_POS_FIXED };

typedef struct {
	radio_dstar_received_t rx;
	int32_t own_lat_e7, own_lon_e7;
	uint32_t distance_m, now_ms;
	uint8_t own_source;
	bool distance_valid;
} ui_dstar_received_t;

void ui_svc_dstar_received(ui_dstar_received_t *out);
#endif
#endif
