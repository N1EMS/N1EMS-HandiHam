// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#ifndef HH_POCSAG_CONFIG_H
#define HH_POCSAG_CONFIG_H
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
// RC1 extends the existing flags byte using previously reserved bit 5.
// Bit 1 remains the 2400 marker; both rate bits set is invalid.
enum {
    POCSAG_CFG_ALL = 0x01u,
    POCSAG_CFG_2400 = 0x02u,
    POCSAG_CFG_512 = 0x20u,
    POCSAG_CFG_BANKS = 0x40u,
    POCSAG_CFG_RATE_MASK = 0x22u,
};
static inline uint32_t pocsag_config_baud(unsigned flags)
{
    switch (flags & POCSAG_CFG_RATE_MASK) {
    case 0: return 1200u;
    case POCSAG_CFG_2400: return 2400u;
    case POCSAG_CFG_512: return 512u;
    default: return 0;
    }
}
static inline bool pocsag_config_valid(unsigned flags, int len)
{
    // Short format has no alert controls. Long retains repeat and gain.
    return (len == 5 || len == 51) &&
           (flags & (len == 5 ? ~0x63u : ~0x7fu)) == 0 &&
           pocsag_config_baud(flags) != 0;
}
// A zero-payload page completed by a good codeword is a real tone-only
// page. A zero-bit callback on signal loss/corruption is not a page.
static inline bool pocsag_tone_page(unsigned bits, bool truncated)
{
    return bits == 0 && !truncated;
}
#endif
