// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 lyra XE1POC (changes)
#include "config.h"
#if CONFIG_DSTAR
#include <string.h>
#include "ui_svc_dstar.h"
#include "hal_time.h"
#if CONFIG_POSITION
#include "position/position.h"
#include "aprs/aprs_fmt.h"
#endif

void ui_svc_dstar_received(ui_dstar_received_t *out)
{
	memset(out, 0, sizeof *out);
	(void)radio_dstar_received(&out->rx);
	// Read the clock after the metadata: a modem update may be newer than the UI's last tick.
	out->now_ms = hal_millis();
#if CONFIG_POSITION
	position_fix_t own;
	switch (position_fix(&own, out->now_ms)) {
	case POSITION_SRC_GPS: out->own_source = UI_DSTAR_POS_GPS; break;
	case POSITION_SRC_HOST: out->own_source = UI_DSTAR_POS_HOST; break;
	case POSITION_SRC_FIXED: out->own_source = UI_DSTAR_POS_FIXED; break;
	default: return;
	}
	out->own_lat_e7 = own.lat;
	out->own_lon_e7 = own.lon;
	if (out->rx.has_position) {
		out->distance_m = aprs_distance_m(own.lat, own.lon, out->rx.lat_e7, out->rx.lon_e7);
		out->distance_valid = true;
	}
#endif
}
#endif
