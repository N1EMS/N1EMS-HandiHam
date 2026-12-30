// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include <assert.h>
#include <stdio.h>
#include "sim/ui_sim.h"
#include "ui/ui_svc_aprs.h"
static void run(const char *script)
{
	char err[256];
	if (!sim_run(script,err,sizeof err)) {
		fprintf(stderr,"%s: %s\n",script,err);
		assert(0);
	}
}
int main(void)
{
	const sim_geom_t *g=sim_geom_find("240x320i10x5");
	sim_reset(g,SIM_MAP_K);
	aprs_cfg_t c;
	ui_svc_aprs_cfg(&c); c.dmr_dst=310999; ui_svc_aprs_set_cfg(&c);
	run("ok 2 expect:shows=New_APRS_via_DMR down ok expect:screen=compose expect:shows=To_callsign");
	run("down ok expect:sent=0"); // empty recipient must not queue anything
	run("up ok 6 6 long:1 3 3 6 7 7 7 7 ok expect:screen=compose expect:shows=N1EMS");
	run("down ok expect:sent=1 expect:txid=310999 expect:text=N1EMS_OK");
	sim_reset(g,SIM_MAP_K);
	run("dlmode:fm ok 2 expect:hides=New_APRS_via_DMR expect:shows=New_APRS_message");
	sim_reset(g,SIM_MAP_K);
	run("dlmode:dstar ok 2 expect:shows=D-STAR_TX_message expect:shows=D-STAR_RX_message down down ok expect:screen=dstar-rx");
	puts("HandiHam messaging menu flows passed");
}
