// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
// Microphone gain (mic_gain.h; docs/spec/radio-features.md 3.6)
#include "radio/mic_gain.h"
#if CONFIG_DMR
#include "dmr/ambe/ambeVoice.h"
#endif
#if CONFIG_P25 && CONFIG_IMBE
#include "p25/p25Voice.h"
#endif
#if CONFIG_M17
#include "m17/m17_voice.h"
#endif

static volatile uint8_t mic_step = MIC_GAIN_DEFAULT;
static volatile uint16_t hh_tx_trim_q8=256;
void radio_set_tx_trim_db(int32_t db)
{
 static const uint16_t q8[]={128,144,162,181,203,228,256,287,322,362,406,455,511,573,643,722,810,908,1019,1143,1283,1439,1615,1812,2033};
 if (db < -6) db = -6;
 if (db > 18) db = 18;
 hh_tx_trim_q8=q8[db+6];
}
uint16_t radio_tx_trim_factor_q8(void)
{
 return hh_tx_trim_q8; // intentional: independent of vocoder AGC
}
#if CONFIG_DSTAR
static volatile uint8_t manual_step = MIC_GAIN_DEFAULT;
#endif

void radio_set_mic_gain(uint8_t step)
{
	radio_set_mic_gain_with_agc(step, false);
}

void radio_set_mic_gain_with_agc(uint8_t step, bool agc)
{
	if (step > MIC_GAIN_STEPS) {
		step = MIC_GAIN_STEPS;
	}
#if CONFIG_DSTAR
	manual_step = step;
#endif
	if (agc) {
		step = MIC_GAIN_UNITY;
	}
	mic_step = step;
	bool hw = mic_gain_on_board();
	if (hw) {
		board.radio->mic_gain(mic_gain_input_offset_db(step, agc));
	}
#if CONFIG_DMR
	// With the board's gain the samples stay as they are: scaling them too would count the step twice
	/* Experimental digital boost above unity; existing PCM peak limiter remains active. */
	ambeVoiceSetMicGain(!mic_gain_uses_software() && step < MIC_GAIN_UNITY ? (uint8_t)MIC_GAIN_UNITY : step);
#endif
#if CONFIG_P25 && CONFIG_IMBE
	p25VoiceSetMicGain(mic_gain_uses_software() ? step : (uint8_t)MIC_GAIN_UNITY);
#endif
#if CONFIG_M17
	m17VoiceSetMicGain(mic_gain_uses_software() ? step : (uint8_t)MIC_GAIN_UNITY);
#endif
}

uint8_t radio_mic_gain(void)
{
	return mic_step;
}

#if CONFIG_DSTAR
uint8_t radio_dstar_mic_gain(void)
{
	return mic_gain_uses_software() ? manual_step : MIC_GAIN_UNITY;
}
#endif
