// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "aprs/dmr_message.h"
int main(void)
{
	char b[APRS_DMR_MESSAGE_MAX + 1], txt[69];
	assert(aprs_dmr_message("n1ems-7", "Test", b, sizeof b));
	assert(strcmp(b, "N1EMS-7 Test") == 0);
	assert(aprs_dmr_message("n1ems-00", "Test", b, sizeof b));
	assert(strcmp(b, "N1EMS Test") == 0);
	memset(txt,'a',67); txt[67]=0;
	assert(aprs_dmr_message("ABC123-15",txt,b,sizeof b));
	assert(strlen(b)==APRS_DMR_MESSAGE_MAX);
	assert(!aprs_dmr_message("ABC123-15",txt,b,sizeof b-1));
	txt[67]='a';txt[68]=0;
	assert(!aprs_dmr_message("N1EMS",txt,b,sizeof b));
	assert(!aprs_dmr_message("N1EMS-16","test",b,sizeof b));
	assert(!aprs_dmr_message("N1EMS-","test",b,sizeof b));
	assert(!aprs_dmr_message("N1 EMS","test",b,sizeof b));
	assert(!aprs_dmr_message("N1EMS","",b,sizeof b));
	assert(!aprs_dmr_message("N1EMS","test\n",b,sizeof b));
	assert(!aprs_dmr_message("N1EMS","test{1",b,sizeof b));
	assert(!aprs_dmr_message(NULL,"test",b,sizeof b));
	puts("APRS DMR gateway payload tests passed (15 assertions)");
}
