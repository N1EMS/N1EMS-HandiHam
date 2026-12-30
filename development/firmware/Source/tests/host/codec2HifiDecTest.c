// SPDX-License-Identifier: GPL-3.0-or-later
// Copyright (c) 2026 Henri Lavikainen OH6HL
// The high-fidelity integer Codec 2 3200 decoder (core/codec2/codec2_hifi_3200_dec.c, CONFIG_M17_HIFI_DEC) against
// the floating-point reference decoder (Codec 2 built without CODEC2_FIXED_3200), frame by frame on the same bits:
// synthetic voices through the reference encoder, the engine's silence frame and random frames. Both get the same random phases (codec2_srand and the
// decoder's own generator, seeded per frame), so the waveforms are comparable: per-frame SNR and log-spectral
// distance. Also: the harmonic count L equals the reference's float computation for every Wo the decoder can see.
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "codec2/codec2.h"
#include "codec2/codec2_hifi_3200_dec.h"

void codec2_srand(unsigned long seed);	// core/codec2/sine.c

// Codec 2's allocations (-Dmalloc=codec2_malloc in its build): the C library's here
void *codec2_malloc(size_t size) { return malloc(size); }
void *codec2_calloc(size_t nmemb, size_t size) { return calloc(nmemb, size); }
void codec2_free(void *ptr) { free(ptr); }

static int fails;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d: %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)

#define FRAME 160
#define FS 8000.0

// A voice: harmonics of a gliding f0 under two moving formants and a tilt, with a syllable envelope
typedef struct {
	double f0a, f0b;	// pitch glide over the segment, Hz
	double f1a, f1b, f2a, f2b;	// formants, Hz
	double level, rate;	// peak amplitude, syllables per second
	int noise;		// 0 voiced, 1 fricative noise, 2 silence, 3 low noise
	int frames;
} segment_t;

static const segment_t segments[] = {
	{ 120, 120, 700, 700, 1200, 1200, 3000, 1.5, 0, 50 },	// m17VoiceTest's vowel
	{ 90, 150, 500, 800, 1100, 1800, 6000, 4.0, 0, 75 },	// low male glide
	{ 140, 100, 650, 400, 1700, 2300, 9000, 3.0, 0, 50 },
	{ 200, 260, 800, 600, 2200, 2600, 5000, 5.0, 0, 50 },	// female
	{ 300, 220, 900, 900, 2700, 2000, 2500, 3.5, 0, 25 },
	{ 0, 0, 0, 0, 0, 0, 1500, 6.0, 1, 25 },			// fricative
	{ 0, 0, 0, 0, 0, 0, 0, 0, 2, 15 },			// silence
	{ 110, 115, 600, 650, 1000, 1100, 20000, 0, 0, 25 },	// loud, steady
	{ 0, 0, 0, 0, 0, 0, 30, 0, 3, 15 },			// background
	{ 85, 95, 300, 350, 2200, 2100, 4000, 2.0, 0, 25 },	// very low pitch
};

static uint32_t lcg = 12345;
static double noise1(void)
{
	lcg = lcg * 1664525u + 1013904223u;
	return ((lcg >> 8) & 0xffff) / 32768.0 - 1.0;
}

static unsigned make_speech(int16_t *pcm, unsigned max_frames)
{
	unsigned n = 0;
	double ph = 0, prev = 0;

	for (unsigned s = 0; s < sizeof segments / sizeof segments[0]; s++) {
		const segment_t *g = &segments[s];
		unsigned len = g->frames * FRAME;

		for (unsigned i = 0; i < len && n < max_frames * FRAME; i++, n++) {
			double x = (double)i / len, t = i / FS, v = 0;
			double env = g->rate > 0 ? 0.35 + 0.65 * pow(sin(M_PI * g->rate * t), 2) : 1.0;

			if (g->noise == 1) {
				double w = noise1();
				v = 0.7 * (w - prev);	// a high-passed noise
				prev = w;
			} else if (g->noise == 3) {
				v = noise1();
				env = 1;
			} else if (g->noise == 0) {
				double f0 = g->f0a + (g->f0b - g->f0a) * x;
				double f1 = g->f1a + (g->f1b - g->f1a) * x, f2 = g->f2a + (g->f2b - g->f2a) * x;

				ph += 2 * M_PI * f0 / FS;
				for (int h = 1; h * f0 < 3700; h++) {
					double f = h * f0;
					double a = exp(-pow((f - f1) / 150, 2)) + 0.6 * exp(-pow((f - f2) / 250, 2)) + 0.05;

					v += a / sqrt(h) * sin(h * ph);
				}
				v *= 0.5;
			}
			pcm[n] = (int16_t)fmax(-32767, fmin(32767, g->level * env * v));
		}
	}
	return n / FRAME;
}

// Per-frame comparison: waveform SNR and log-spectral distance (Hann window, 256-point DFT, bins within 50 dB of the
// reference's peak)
static double snr_db(const int16_t *r, const int16_t *f)
{
	double s = 0, e = 0;

	for (int i = 0; i < FRAME; i++) {
		s += (double)r[i] * r[i];
		e += ((double)r[i] - f[i]) * ((double)r[i] - f[i]);
	}
	return e == 0 ? 99 : 10 * log10(s / e);
}

static double lsd_db(const int16_t *r, const int16_t *f)
{
	double pr[129], pf[129], peak = 0, sum = 0;
	int count = 0;

	for (int k = 0; k <= 128; k++) {
		double rr = 0, ri = 0, fr = 0, fi = 0;

		for (int i = 0; i < FRAME; i++) {
			double w = 0.5 - 0.5 * cos(2 * M_PI * (i + 0.5) / FRAME), c = cos(2 * M_PI * k * i / 256.0),
			       s = sin(2 * M_PI * k * i / 256.0);
			rr += w * r[i] * c;
			ri -= w * r[i] * s;
			fr += w * f[i] * c;
			fi -= w * f[i] * s;
		}
		pr[k] = rr * rr + ri * ri;
		pf[k] = fr * fr + fi * fi;
		if (pr[k] > peak)
			peak = pr[k];
	}
	for (int k = 0; k <= 128; k++) {
		double floor = peak * 1e-5;
		if (pr[k] < floor)
			continue;
		double d = 10 * log10((pr[k] + 1e-9) / (pf[k] > floor * 1e-3 ? pf[k] : floor * 1e-3));
		sum += d * d;
		count++;
	}
	return count ? sqrt(sum / count) : 0;
}

static double rms(const int16_t *p, int n)
{
	double s = 0;

	for (int i = 0; i < n; i++)
		s += (double)p[i] * p[i];
	return sqrt(s / n);
}

static int cmp_double(const void *a, const void *b)
{
	double x = *(const double *)a, y = *(const double *)b;
	return x < y ? -1 : x > y;
}

typedef struct {
	const char *name;
	unsigned frames, quiet, quiet_bad;
	double snr_med, snr_p10, snr_min, lsd_mean, lsd_p90, lsd_max, seg_snr;
} report_t;

// Decode the frames with both decoders, the same seed per frame
static report_t compare(const char *name, const uint8_t (*bits)[8], unsigned n, int16_t *out_ref, int16_t *out_fix)
{
	struct CODEC2 *ref = codec2_create(CODEC2_MODE_3200);
	static struct codec2_hifi_dec fix;
	static double snr[4096], lsd[4096];
	report_t r = { .name = name, .frames = n };
	unsigned loud = 0;

	codec2_hifi_3200_dec_init(&fix);
	for (unsigned k = 0; k < n; k++) {
		int16_t a[FRAME], b[FRAME];

		codec2_srand(k + 1);
		codec2_decode(ref, a, bits[k]);
		fix.rand = k + 1;
		codec2_hifi_3200_decode(&fix, b, bits[k]);
		if (out_ref) {
			memcpy(out_ref + k * FRAME, a, sizeof a);
			memcpy(out_fix + k * FRAME, b, sizeof b);
		}
		if (rms(a, FRAME) < 30) {
			// Near silence: the integer decoder must be as quiet (within a few LSB rms)
			double d = 0;
			for (int i = 0; i < FRAME; i++)
				d += ((double)a[i] - b[i]) * ((double)a[i] - b[i]);
			r.quiet++;
			r.quiet_bad += sqrt(d / FRAME) > 3;
			continue;
		}
		snr[loud] = snr_db(a, b);
		lsd[loud] = lsd_db(a, b);
		r.seg_snr += snr[loud];
		loud++;
	}
	codec2_destroy(ref);
	if (loud) {
		r.seg_snr /= loud;
		for (unsigned i = 0; i < loud; i++)
			r.lsd_mean += lsd[i] / loud;
		qsort(snr, loud, sizeof snr[0], cmp_double);
		qsort(lsd, loud, sizeof lsd[0], cmp_double);
		r.snr_med = snr[loud / 2];
		r.snr_p10 = snr[loud / 10];
		r.snr_min = snr[0];
		r.lsd_p90 = lsd[loud * 9 / 10];
		r.lsd_max = lsd[loud - 1];
	}
	r.frames = loud;
	printf("codec2 hifi dec: %-14s %4u frames (+%u quiet, %u louder than 3 LSB rms off): SNR median %.1f dB, "
	       "10th pct %.1f, min %.1f, segmental %.1f; LSD mean %.2f dB, 90th pct %.2f, max %.2f\n",
	       name, loud, r.quiet, r.quiet_bad, r.snr_med, r.snr_p10, r.snr_min, r.seg_snr, r.lsd_mean, r.lsd_p90,
	       r.lsd_max);
	return r;
}

// The reference's harmonic count, computed as codec2_decode_3200 and interp_Wo do it (float Wo, double PI)
static int ref_L(int i1, int i2, int interp)
{
	float wo_min = 6.283185307 / 160, wo_max = 6.283185307 / 20;
	float step = (wo_max - wo_min) / 128;
	float w1 = wo_min + step * i1, w2 = wo_min + step * i2, w = w2;
	float weight = 0.5;

	if (interp)
		w = (1.0 - weight) * w1 + weight * w2;
	return (int)(3.141592654 / w);
}

int main(int argc, char **argv)
{
	static int16_t pcm[400 * FRAME], dec_ref[1024 * FRAME], dec_fix[1024 * FRAME];
	static uint8_t bits[1024][8];
	const char *dump = argc > 1 ? argv[1] : NULL;

	// L: every quantized Wo and every voiced interpolation of two
	unsigned bad_l = 0;
	for (int i = 0; i < 128; i++)
		for (int j = 0; j < 128; j++) {
			int wo = (2 * (128 + 7 * i) + 2 * (128 + 7 * j)) / 2, l = 20479 / wo;
			bad_l += l != ref_L(i, j, 1);
		}
	for (int j = 0; j < 128; j++) {
		int l = 20479 / (2 * (128 + 7 * j));
		bad_l += l != ref_L(0, j, 0);
	}
	printf("codec2 hifi dec: harmonic count differs from the float reference for %u of %u Wo values\n", bad_l,
	       128 * 129);
	CHECK(bad_l == 0);

	// Synthetic voices through the reference (floating-point) encoder
	unsigned n = make_speech(pcm, 400);
	struct CODEC2 *enc = codec2_create(CODEC2_MODE_3200);
	for (unsigned k = 0; k < n; k++)
		codec2_encode(enc, bits[k], pcm + k * FRAME);
	codec2_destroy(enc);
	report_t speech = compare("speech", (const uint8_t (*)[8])bits, n, dec_ref, dec_fix);
	if (dump) {
		FILE *f = fopen(dump, "wb");
		if (f) {
			fwrite(pcm, sizeof(int16_t), n * FRAME, f);
			fwrite(dec_ref, sizeof(int16_t), n * FRAME, f);
			fwrite(dec_fix, sizeof(int16_t), n * FRAME, f);
			fclose(f);
		}
	}
	CHECK(speech.frames > 250 && speech.quiet_bad == 0);
	// Measured: SNR median 56 dB, 10th percentile 53, LSD mean 0.06 dB (the worst frames are postfilter decisions at
	// the threshold, which change one harmonic's phase to a random one)
	CHECK(speech.snr_med > 45 && speech.snr_p10 > 35 && speech.lsd_mean < 0.3 && speech.lsd_p90 < 0.5);

	// The engine's filler frame (M17_C2_SILENCE) repeated: decodes as near silence in both
	{
		static const uint8_t silence[8] = { 0x01, 0x00, 0x09, 0x43, 0x9C, 0xE4, 0x21, 0x08 };
		for (unsigned k = 0; k < 50; k++)
			memcpy(bits[k], silence, 8);
		report_t sil = compare("silence", (const uint8_t (*)[8])bits, 50, dec_ref, dec_fix);
		CHECK(sil.quiet == 50 && sil.quiet_bad == 0);
		CHECK(rms(dec_fix + 10 * FRAME, 40 * FRAME) < 30 && rms(dec_ref + 10 * FRAME, 40 * FRAME) < 30);
	}

	// Random frames: every parameter value, unstable LPC filters, ear protection
	{
		uint32_t x = 1;
		for (unsigned k = 0; k < 1024; k++)
			for (int i = 0; i < 8; i++) {
				x = x * 1103515245u + 12345u;
				bits[k][i] = (uint8_t)(x >> 16);
			}
		report_t rnd = compare("random bits", (const uint8_t (*)[8])bits, 1024, dec_ref, dec_fix);
		// Measured: SNR median 52 dB, 10th percentile 43, LSD mean 0.10 dB. The worst are LPC filters with a zero on
		// the unit circle, where the phase is undefined and float noise decides it
		CHECK(rnd.snr_med > 40 && rnd.snr_p10 > 30 && rnd.lsd_mean < 0.3);
	}

	// Host time, for scale
	{
		static struct codec2_hifi_dec fix;
		int16_t out[FRAME];
		clock_t t0 = clock();

		codec2_hifi_3200_dec_init(&fix);
		for (unsigned r = 0; r < 20; r++)
			for (unsigned k = 0; k < n; k++)
				codec2_hifi_3200_decode(&fix, out, bits[k]);
		printf("codec2 hifi dec: host time %.1f us per 20 ms frame\n",
		       (double)(clock() - t0) / CLOCKS_PER_SEC * 1e6 / (20 * n));
	}
	printf("codec2HifiDecTest: %s\n", fails ? "FAILED" : "all passed");
	return fails != 0;
}
