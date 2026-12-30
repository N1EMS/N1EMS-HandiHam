// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#ifndef HH_UI_SYSTEMS_H
#define HH_UI_SYSTEMS_H
#include <stdint.h>
#include <stdbool.h>
#include "codeplug/codeplug.h"
#define HH_SYSTEMS 10u
#define HH_SYSTEM_NAME 15u
#define HH_BANK_MEMBERS 64u
// Zero means unfiltered. UI task only; independent names and call targets.
unsigned hh_system_channel(uint16_t channel);
const char *hh_system_name(unsigned system);
bool hh_system_assign(uint16_t channel,unsigned system);
bool hh_system_rename(unsigned system,const char *name);
bool hh_system_has(unsigned system,uint32_t id,bool group);
bool hh_system_active(unsigned system);
unsigned hh_system_next(unsigned system);
unsigned hh_system_add(void);
unsigned hh_system_count(unsigned system);
bool hh_system_member(unsigned system,unsigned index,contact_t *out);
const char *hh_system_target_name(unsigned system,uint32_t id,bool group);
#endif
