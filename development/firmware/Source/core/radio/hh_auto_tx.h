// SPDX-License-Identifier: MIT
// HandiHam: foreground auto-transmit policy. Manual PTT unchanged.
#ifndef HH_AUTO_TX_H
#define HH_AUTO_TX_H
#include <stdint.h>
#include <stdbool.h>
static inline bool hh_amateur_hz(uint32_t hz)
{
    return (hz >= 144000000u && hz <= 148000000u) ||
           (hz >= 222000000u && hz <= 225000000u) ||
           (hz >= 420000000u && hz <= 450000000u) ||
           (hz >= 902000000u && hz <= 928000000u);
}
static inline bool hh_auto_aprs_allowed(bool rx_only, uint32_t rx, uint32_t tx)
{
    return !rx_only && hh_amateur_hz(rx) && hh_amateur_hz(tx);
}
static inline bool hh_auto_vox_allowed(bool rx_only, bool channel_vox, uint32_t rx, uint32_t tx)
{
    // Outside amateur bands, require explicit channel opt-in even with global VOX.
    return !rx_only && (channel_vox || (hh_amateur_hz(rx) && hh_amateur_hz(tx)));
}
#endif
