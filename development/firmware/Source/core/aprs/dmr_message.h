// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#ifndef HH_APRS_DMR_MESSAGE_H
#define HH_APRS_DMR_MESSAGE_H
#include <stdbool.h>
#include <stddef.h>
#include <string.h>
#include "aprs/aprs_fmt.h"

// Gateway payload: canonical destination, one ASCII space, up to 67 printable message bytes.
#define APRS_DMR_MESSAGE_MAX (APRS_ADDRESSEE_LEN + 1 + APRS_MSG_TEXT_MAX)
static inline bool aprs_dmr_message(const char *to, const char *text, char *out, size_t cap)
{
	if (!to || !text || !out || cap == 0)
		return false;
	size_t n = strlen(to), m = strlen(text);
	if (!n || n > APRS_ADDRESSEE_LEN || !m || m > APRS_MSG_TEXT_MAX || n + m + 2 > cap)
		return false;
	size_t call = 0;
	for (; call < n && to[call] != '-'; call++) {
		char c = to[call];
		if (c >= 'a' && c <= 'z') c -= 'a' - 'A';
		if (call >= AX25_CALL_LEN || !((c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9')))
			return false;
		out[call] = c;
	}
	if (!call) return false;
	if (call < n) {
		size_t digits = n - call - 1;
		unsigned ssid = 0;
		if (!digits || digits > 2) return false;
		for (size_t j = call + 1; j < n; j++) {
			if (to[j] < '0' || to[j] > '9') return false;
			ssid = ssid * 10u + (unsigned)(to[j] - '0');
		}
		if (ssid > 15) return false;
		if (ssid) {
			out[call++] = '-';
			if (ssid >= 10) out[call++] = '1';
			out[call++] = (char)('0' + ssid % 10);
		}
	}
	out[call++] = ' ';
	for (size_t j = 0; j < m; j++) {
		unsigned char c = (unsigned char)text[j];
		if (c < 32 || c > 126 || c == '{' || c == '|' || c == '~') return false;
		out[call++] = (char)c;
	}
	out[call] = 0;
	return true;
}
#endif
