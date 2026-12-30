// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
// No RF, paging engine, persistent storage or GPS needed for framebuffer regression.
#include "ui/ui_systems.h"
#include "codeplug/codeplug_kv.h"
#include "radio/radio.h"
#include "position/position.h"
#include "pocsag/pocsag_inbox.h"
#include "aprs/aprs.h"
#include <stddef.h>
const char *hh_pager_status = "Pager idle";
int codeplug_kv_get(uint16_t key, void *buf, uint16_t max) { (void)key; (void)buf; (void)max; return -1; }
bool codeplug_kv_set(uint16_t key, const void *buf, uint16_t len) { (void)key; (void)buf; (void)len; return false; }
uint8_t codeplug_kv_serial(void) { return 0; }
bool hh_clock_gps(uint32_t *hms, uint32_t now) { (void)hms; (void)now; return false; }
uint32_t hh_clock_page_sample(uint32_t *secs, uint32_t *stamp) { (void)secs; (void)stamp; return 0; }
uint16_t hh_inbox_count(void) { return 0; }
uint16_t hh_inbox_unread(void) { return 0; }
bool hh_inbox_get(uint16_t index, hh_page_t *p) { (void)index; (void)p; return false; }
bool hh_inbox_get_id(uint32_t id, hh_page_t *p) { (void)id; (void)p; return false; }
bool hh_inbox_read(uint32_t id) { (void)id; return false; }
bool hh_inbox_delete(uint32_t id) { (void)id; return false; }
void radio_req_hh_listen(uint8_t kind, uint32_t action) { (void)kind; (void)action; }
bool aprs_send_team_pin(const char *label) { (void)label; return false; }
