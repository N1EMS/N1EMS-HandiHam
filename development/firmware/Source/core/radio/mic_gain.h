// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
// Microphone gain (Settings > Talk & listen > Mic gain; docs/spec/radio-features.md 3.6): a step 0..10, 2 dB a step,
// 5 = the board's own levels. A board with hal_radio_t.mic_gain gets the step as a dB offset for FM and DMR (the
// modem's microphone gain); otherwise DMR scales the mic samples before the vocoder (ambeVoiceSetMicGain) and FM
// isn't changed.
//
// Threading: any task. Both paths only store a value; the next transmission takes it. RAM only: the UI stores the
// setting (settings_t.mic_gain) and applies it at start-up.
#ifndef RADIO_MIC_GAIN_H
#define RADIO_MIC_GAIN_H

#include <stdint.h>
#include <stdbool.h>
#include "board.h"
#include "config.h"

// DM32 R8: keep the stored R7 steps 0..10 byte-for-byte, and extend the top.
// The menu displays step 10 as 0; no settings-layout migration is necessary.
#ifndef HH_MIC_CENTERED
#define HH_MIC_CENTERED 0
#endif
#if HH_MIC_CENTERED
#define MIC_GAIN_STEPS 14u
#define MIC_GAIN_DEFAULT 10u
#define MIC_GAIN_DISPLAY_ZERO 10
#else
#define MIC_GAIN_STEPS 10u
#define MIC_GAIN_DEFAULT 5u
#define MIC_GAIN_DISPLAY_ZERO 0
#endif
#define MIC_GAIN_UNITY		5u	// the board's levels
#define MIC_GAIN_STEP_DB	2

// The dB offset of a step (clamped to 0..10): -10..+10
static inline int8_t mic_gain_offset_db(uint8_t step)
{
	return (int8_t)(((int)(step > MIC_GAIN_STEPS ? MIC_GAIN_STEPS : step) - (int)MIC_GAIN_UNITY) * MIC_GAIN_STEP_DB);
}

// For centered legacy gain controls, preserve their existing digital scaling.
// Negative displayed steps additionally lower the input gain before capture;
// AGC and nonnegative steps retain the board's reference input setting.
static inline int8_t mic_gain_input_offset_db(uint8_t step, bool agc)
{
#if HH_MIC_CENTERED
	if (agc || step >= MIC_GAIN_DISPLAY_ZERO)
		return 0;
	return (int8_t)(((int)step - MIC_GAIN_DISPLAY_ZERO) * MIC_GAIN_STEP_DB);
#else
	(void)agc;
	return mic_gain_offset_db(step);
#endif
}

// The board sets the gain in its audio path (FM and DMR)
static inline bool mic_gain_on_board(void)
{
	return board.radio != NULL && board.radio->mic_gain != NULL;
}

// Centered controls keep their legacy software scale even when a board
// additionally provides input attenuation for headroom.
static inline bool mic_gain_uses_software(void)
{
	return HH_MIC_CENTERED || !mic_gain_on_board();
}

// The setting does something in this build on this radio
static inline bool mic_gain_available(void)
{
	return CONFIG_DMR || mic_gain_on_board();
}

// Extra manual digital voice gain, independent of the board input level and RF deviation.
void radio_set_tx_trim_db(int32_t db);
uint16_t radio_tx_trim_factor_q8(void);
void radio_set_mic_gain(uint8_t step);
// Keep the manual setting for D-STAR while the DMR vocoder handles AGC.
void radio_set_mic_gain_with_agc(uint8_t step, bool agc);
// The effective step for the board and DMR (MIC_GAIN_UNITY while AGC is enabled).
uint8_t radio_mic_gain(void);
#if CONFIG_DSTAR
uint8_t radio_dstar_mic_gain(void);
#endif

#endif
