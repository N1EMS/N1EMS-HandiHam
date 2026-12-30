// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 lyra XE1POC (changes)
// NXDN conventional channels in the codeplug (docs/spec/nxdn-codeplug.md): the codec from the stored bytes to a plain
// struct the radio core sets the NXDN engine up from. Bytes in, values out: no engine here. Built with CONFIG_NXDN
#ifndef RFOUNDRY_NXDN_CODEPLUG_H
#define RFOUNDRY_NXDN_CODEPLUG_H

#include "codeplug/codeplug_kv.h"
#include <stdint.h>
#include <stdbool.h>
#include "codeplug/codeplug.h"
#include "codeplug/codeplug_modes.h"

#define NXDN_CP_RAN_MAX		63u
#define NXDN_CP_TX_RAN_SET	0x80u	// a stored TX RAN holds a value (clear: the default)
#define NXDN_CP_TX_RAN_DEFAULT	1u	// the TX RAN where the RX RAN is "every RAN"
#define NXDN_CP_GROUP_DEFAULT	1u	// the group of a trunked channel with no contact, or of a contact ID out of range
#define NXDN_CP_ID_ALL		0xFFFFu	// the all-call contact's group (every group, every unit)
#define NXDN_CP_UNIT_MAX	65519u	// the IDs above are special (TS 1-B)

// A conventional channel's parameter block (2)
#define NXDN_CP_CONV_LEN	5u	// the conventional part (nxdn_conv_encode)
#define NXDN_CP_SAVE_LEN	6u	// what the radio writes: and byte 5 (trunking); 6-11 (the plan) are the editor's, kept
#define NXDN_CP_TRUNK_LEN	12u
#define NXDN_CP_4800		0x04u	// byte 0: 4800 bit/s, else 9600
#define NXDN_CP_ENC_AES		0x01u	// byte 3: AES-256 (docs/spec/air-encryption.md): sent encrypted, heard decrypted; byte 4
					// the key id (6 bits) of a key of the keyring (codeplug_traffic_key, system 0xFF)
#define NXDN_CP_KID_MAX		63u
#define NXDN_CP_ENC_SCRAMBLER	0x02u	// kind 8 only: byte 3 selects scrambling, byte 4 is the key ID
#define NXDN_CP_SEED_MAX		32767u
#define NXDN_CP_TRUNK		0x01u	// byte 5: Type-C trunked, the RX frequency is the control channel (nxdn-trunking.md)
#define NXDN_CP_TRUNK_ALL	0x02u	// ... every group call of the site is followed
#define NXDN_CP_SPACING_UNIT	125u	// bytes 10-11: the channel plan's spacing in 125 Hz
enum { NXDN_SQUELCH_RAN, NXDN_SQUELCH_SELECTIVE };
typedef struct {
	bool rate9600;
	uint8_t rx_ran;		// 0: every RAN
	uint8_t tx_ran;
	uint8_t squelch;	// NXDN_SQUELCH_*
	bool aes;		// AES-256 on this channel
	bool scramble;		// NXDN voice scrambling (a separate channel kind)
	uint8_t kid;		// its key id (0-63)
	bool trunk;		// Type-C trunked: the RX frequency is the site's control channel
	bool trunk_all;		// ... every group followed, else the channel's group (and calls to us)
	uint32_t plan_base_hz;	// channel numbers without DFA: base + number x spacing; 0 none (bytes 6-9)
	uint32_t plan_spacing_hz;
} nxdn_conv_t;

static inline bool nxdn_cp_kind(uint8_t kind)
{
	return kind == CODEPLUG_KIND_NXDN || kind == CODEPLUG_KIND_NXDN_SCRAMBLER;
}

// Snapshot the installed two-byte seeds before starting the modem. Zero marks an unavailable key.
void nxdn_scrambler_keyring(uint16_t keys[NXDN_CP_KID_MAX + 1u]);

// Decode len bytes of a block (a short one, or none, takes the defaults); never fails: a value out of range is read as
// its default
void nxdn_conv_decode(const uint8_t *b, int len, nxdn_conv_t *out);
// The block for c (NXDN_CP_CONV_LEN bytes): a TX RAN equal to its default is stored as "default"
void nxdn_conv_encode(const nxdn_conv_t *c, uint8_t out[NXDN_CP_CONV_LEN]);
// The radio-wide unit ID from the kind's record (len bytes, -1 = none): when unset or out of range the DMR ID where it
// fits, else 1
uint16_t nxdn_unit_id_decode(const uint8_t *b, int len, uint32_t dmr_id);
uint16_t nxdn_radio_unit_id(void);

// What a conventional call is set up from: the channel's block, our unit ID and the talk target
typedef struct {
	nxdn_conv_t conv;
	uint16_t unit_id;
	uint16_t target;	// group or unit
	bool target_unit;	// target is a unit (a private contact)
} nxdn_conv_cfg_t;
// Channel number's set-up from its tag, the radio-wide record and its record ch (read by codeplug_channel); false when
// it isn't a live NXDN channel
bool nxdn_conv_load(uint16_t number, const channel_t *ch, nxdn_conv_cfg_t *out);

// A trunked channel's voice channel table, typed on the radio (Tools, Trunk table): a channel number of the site (the
// outbound frequency number with DFA) and the frequency it receives on. The follower looks a granted number up here
// before DFA and the plan; transmit stays DFA's inbound number, else the control channel's duplex offset. One record
// per channel: CODEPLUG_KEY_NXDN_CHMAP + channel - 1 (channel 0: the VFO's), entries of 6 octets: number (2) and RX Hz
// (4), little endian, in number order
#define NXDN_CHMAP_MAX		48u
#define NXDN_CHMAP_ENTRY	6u
typedef struct {
	uint16_t number;
	uint32_t rx_hz;
} nxdn_chmap_t;

static inline uint16_t nxdn_chmap_key(uint16_t channel)
{
	return channel == 0 ? (uint16_t)(CODEPLUG_KEY_NXDN_CHMAP + 0x400u) : (uint16_t)(CODEPLUG_KEY_NXDN_CHMAP + channel - 1u);
}

// e[0..n) as the record's octets into buf (n x NXDN_CHMAP_ENTRY): its length
static inline uint16_t nxdn_chmap_encode(const nxdn_chmap_t *e, int n, uint8_t *buf)
{
	for (int i = 0; i < n; i++) {
		uint8_t *b = buf + i * NXDN_CHMAP_ENTRY;
		b[0] = (uint8_t)e[i].number;
		b[1] = (uint8_t)(e[i].number >> 8);
		for (int k = 0; k < 4; k++)
			b[2 + k] = (uint8_t)(e[i].rx_hz >> (8 * k));
	}
	return (uint16_t)(n * NXDN_CHMAP_ENTRY);
}

// The table of channel (0: the VFO) into e (max entries): how many
static inline int nxdn_chmap_read(uint16_t channel, nxdn_chmap_t *e, int max)
{
	uint8_t buf[NXDN_CHMAP_MAX * NXDN_CHMAP_ENTRY];
	if (channel > 1024u || max <= 0)
		return 0;
	int len = codeplug_kv_get(nxdn_chmap_key(channel), buf, sizeof buf);
	int n = 0;
	for (int o = 0; len > 0 && o + (int)NXDN_CHMAP_ENTRY <= len && n < max; o += NXDN_CHMAP_ENTRY) {
		const uint8_t *b = buf + o;
		e[n].number = (uint16_t)(b[0] | b[1] << 8);
		e[n].rx_hz = (uint32_t)b[2] | (uint32_t)b[3] << 8 | (uint32_t)b[4] << 16 | (uint32_t)b[5] << 24;
		if (e[n].rx_hz != 0)
			n++;
	}
	return n;
}
// Write ch at number as an NXDN channel (channel-modes.md 2.4): the base record in its safe stand-in shape,
// then the tag with conv's block, transmit allowed unless ch->rx_only. A channel that is NXDN already keeps its tag's
// system, fallback, other flags and what its block holds after conv's (codeplug_tag_rewrite), and under a base-own
// tag its record's own mode; else the tag is new.
// Where an NXDN channel is made from the radio's own settings (the VFO, a mode changed for now) or its block edited
bool nxdn_conv_save(uint16_t number, const channel_t *ch, const nxdn_conv_t *conv);

#endif
