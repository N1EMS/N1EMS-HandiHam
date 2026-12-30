// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026 lyra XE1POC
// Tone response, continuity and transient headroom before the microphone limiter.
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "dstar/tx_eq.h"
#include "radio/mic_gain_pcm.h"

static unsigned checks, failures;
#define CHECK(c) do { checks++; if (!(c)) { failures++; printf("FAIL %u: %s\n", __LINE__, #c); } } while (0)
#define BLOCK 160u

static void test_normal_and_reset(void)
{
	int16_t in[BLOCK], out[BLOCK], first[BLOCK], split[BLOCK];
	for (unsigned i = 0; i < BLOCK; i++)
		in[i] = (int16_t)(i * 397u - 31760u);
	dstar_tx_eq_t eq;
	for (unsigned mode = 0; mode <= UINT8_MAX; mode++) {
		dstar_tx_eq_reset(&eq, (uint8_t)mode);
		if (mode > DSTAR_TX_EQ_NORMAL && mode < DSTAR_TX_EQ_COUNT)
			continue;
		dstar_tx_eq_process(&eq, in, out, BLOCK);
		CHECK(eq.mode == DSTAR_TX_EQ_NORMAL && memcmp(in, out, sizeof in) == 0);
	}
	for (unsigned mode = DSTAR_TX_EQ_LOW_CUT; mode < DSTAR_TX_EQ_COUNT; mode++) {
		dstar_tx_eq_reset(&eq, (uint8_t)mode);
		dstar_tx_eq_process(&eq, in, first, BLOCK);
		dstar_tx_eq_process(&eq, in, out, BLOCK);
		dstar_tx_eq_reset(&eq, (uint8_t)mode);
		dstar_tx_eq_process(&eq, in, out, BLOCK);
		CHECK(memcmp(first, out, sizeof first) == 0);
		dstar_tx_eq_reset(&eq, (uint8_t)mode);
		dstar_tx_eq_process(&eq, in, split, 37);
		dstar_tx_eq_process(&eq, in + 37, split + 37, BLOCK - 37);
		CHECK(memcmp(first, split, sizeof first) == 0);
		memcpy(out, in, sizeof in);
		dstar_tx_eq_reset(&eq, (uint8_t)mode);
		dstar_tx_eq_process(&eq, out, out, BLOCK);
		CHECK(memcmp(first, out, sizeof first) == 0);
	}
}

static double response(uint8_t mode, unsigned hz)
{
	dstar_tx_eq_t eq;
	dstar_tx_eq_reset(&eq, mode);
	double in_energy = 0, out_energy = 0;
	for (unsigned b = 0; b < 50; b++) {
		int16_t in[BLOCK], out[BLOCK];
		for (unsigned i = 0; i < BLOCK; i++)
			in[i] = (int16_t)lround(4000 * sin(2 * M_PI * hz * (b * BLOCK + i) / 8000));
		dstar_tx_eq_process(&eq, in, out, BLOCK);
		uint16_t gain = mic_gain_limit_q8(out, BLOCK, dstar_tx_eq_compensate_gain(256));
		CHECK(gain == 512);
		if (b < 10)
			continue;
		for (unsigned i = 0; i < BLOCK; i++) {
			double y = (int32_t)out[i] * gain / 256;
			in_energy += (double)in[i] * in[i];
			out_energy += y * y;
		}
	}
	return sqrt(out_energy / in_energy);
}

static void test_response(void)
{
	// Independent transfer-function values, calculated at 8 kHz with Python's complex arithmetic.
	static const unsigned hz[] = { 100, 300, 600, 1500, 3000 };
	static const double expected[2][5] = {
		{ .520700, .637338, .799889, .959204, .996599 },
		{ .298178, .507690, .741471, .948731, .995747 },
	};
	for (unsigned mode = DSTAR_TX_EQ_LOW_CUT; mode < DSTAR_TX_EQ_COUNT; mode++)
		for (unsigned f = 0; f < sizeof hz / sizeof hz[0]; f++) {
			double gain = response((uint8_t)mode, hz[f]);
			CHECK(fabs(gain - expected[mode - 1][f]) < .002);
		}
}

static void test_headroom(void)
{
	uint32_t rng = 1;
	bool limited = false;
	CHECK(dstar_tx_eq_compensate_gain(UINT16_MAX) == UINT16_MAX);
	for (unsigned mode = DSTAR_TX_EQ_LOW_CUT; mode < DSTAR_TX_EQ_COUNT; mode++) {
		dstar_tx_eq_t eq;
		dstar_tx_eq_reset(&eq, (uint8_t)mode);
		for (unsigned block = 0; block < 1000; block++) {
			int16_t in[BLOCK], out[BLOCK];
			for (unsigned i = 0; i < BLOCK; i++) {
				rng = rng * 1664525u + 1013904223u;
				in[i] = block < 2 ? (block == 0 ? INT16_MIN : INT16_MAX) :
					block < 4 ? (i & 1 ? INT16_MIN : INT16_MAX) : (int16_t)(rng >> 16);
			}
			dstar_tx_eq_process(&eq, in, out, BLOCK);
			CHECK(eq.low_q8 >= -8388608 && eq.low_q8 <= 8388352);
			uint16_t requested = dstar_tx_eq_compensate_gain((uint16_t)(2u * mic_gain_step_q8(10)));
			uint16_t gain = mic_gain_limit_q8(out, BLOCK, requested);
			limited |= gain < requested;
			for (unsigned i = 0; i < BLOCK; i++) {
				CHECK(out[i] >= -28672 && out[i] <= 28672);
				int32_t y = (int32_t)out[i] * gain / 256;
				CHECK(y >= INT16_MIN && y <= INT16_MAX);
			}
		}
		int16_t zero[BLOCK] = {0}, out[BLOCK];
		dstar_tx_eq_process(&eq, zero, out, BLOCK);
		CHECK(out[BLOCK - 1] == 0);
	}
	CHECK(limited);
}

int main(void)
{
	test_normal_and_reset();
	test_response();
	test_headroom();
	printf("dstarTxEqTest: %u checks, %s\n", checks, failures ? "FAILED" : "PASSED");
	return failures != 0;
}
