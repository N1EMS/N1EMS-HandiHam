// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include <stdio.h>
#include "radio/mic_gain.h"
#include "radio/mic_gain_pcm.h"
#include "modem/hrc7000/hrc7000.h"

static int failures;
#define CHECK(c) do { if (!(c)) { printf("FAIL line %d: %s\n", __LINE__, #c); failures++; } } while (0)
static int8_t offset;
static uint8_t digital;
static void hook(int8_t db) { offset = db; }
void ambeVoiceSetMicGain(uint8_t step) { digital = step; }
static hal_radio_t radio = { .mic_gain = hook };
const board_t board = { .radio = &radio };

int main(void)
{
    CHECK(MIC_GAIN_DEFAULT == 10 && MIC_GAIN_DISPLAY_ZERO == 10);
    CHECK(mic_gain_on_board() && mic_gain_uses_software());
    for (uint8_t i = 0; i <= MIC_GAIN_STEPS; i++) {
        radio_set_mic_gain(i);
        CHECK(digital == i);
        CHECK(offset == (i < 10 ? 2 * ((int)i - 10) : 0));
        CHECK(hrc7000_mic_db(11, offset) <= 11);
        uint8_t expected = i >= 10 ? 11 : i <= 4 ? 0 : (uint8_t)(2 * i - 9);
        CHECK(hrc7000_mic_db(11, offset) == expected);
    }
    radio_set_mic_gain(255);
    CHECK(digital == MIC_GAIN_STEPS && offset == 0);
    radio_set_mic_gain(10);
    CHECK(offset == 0 && mic_gain_step_q8(digital) == 1615);
    radio_set_mic_gain(8);
    CHECK(offset == -4 && mic_gain_step_q8(digital) == 511);
    radio_set_mic_gain_with_agc(8, true);
    CHECK(offset == 0 && digital == MIC_GAIN_UNITY && mic_gain_step_q8(digital) == 256);
    radio_set_mic_gain_with_agc(8, false);
    CHECK(offset == -4 && digital == 8);
    if (failures) return 1;
    puts("micInputHeadroomTest: all passed (15 settings, saturation bounds, AGC, R12 digital gain)");
    return 0;
}
