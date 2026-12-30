// SPDX-License-Identifier: MIT
import { test } from "node:test";
import assert from "node:assert/strict";
import { empty, encode, decode, newChannel, newContact } from "../static/js/codeplug/model.js";
import { exportTable, importTable } from "../static/js/codeplug/csv.js";
import { LIST_COUNTS } from "../static/js/codeplug/records.js";
import { setKind } from "../static/js/codeplug/channelmodes.js";

test("members 33 to 64 round-trip without altering the adjacent legacy list", () => {
	const m = empty();
	for (let i = 1; i <= 64; i++) m.contacts.push(newContact({ name: "TG" + i, id: i, type: "group" }));
	m.rxLists.push({ number: 1, name: "County", contacts: m.contacts.slice() },
		{ number: 2, name: "Neighbor", contacts: [m.contacts[0]] });
	for (const n of [32, 33, 64, 32]) {
		m.rxLists[0].contacts = m.contacts.slice(0, n);
		const image = encode(m), out = decode(image);
		assert.equal(image.bytes[LIST_COUNTS], 33);
		assert.deepEqual(out.rxLists[0].contacts.map(c => c.id), m.contacts.slice(0, n).map(c => c.id));
		assert.deepEqual(out.rxLists[1].contacts.map(c => c.id), [1]);
		m.base = image;
	}
});

test("CRC reject modes survive a CPS write and reread", () => {
	const m = empty();
	m.channels.push(newChannel({ name: "DMR", mode: "dmr", rxHz: 438000000, txHz: 438000000 }));
	for (const mode of [0, 1, 2, 0]) {
		m.channels[0].crcRejects = mode;
		const image = encode(m);
		assert.equal(decode(image).channels[0].crcRejects, mode);
		m.base = image;
	}
});

test("dPMR memories round-trip with transmit disabled", () => {
	const m = empty();
	const ch = newChannel({ name: "dPMR", rxHz: 446150000 });
	m.channels.push(ch);
	setKind(m, ch, 10);
	const saved = decode(encode(m)).channels[0];
	assert.equal(saved.kind, 10);
	assert.equal(saved.rxOnly, true);
	assert.equal(saved.tagTx, false);
});

test("CSV preserves all CRC modes, existing values in partial files and dPMR memories", () => {
	const m = empty();
	for (let i = 0; i < 3; i++)
		m.channels.push(newChannel({ name: "DMR" + i, mode: "dmr", crcRejects: i }));
	const d = newChannel({ name: "dPMR" });
	m.channels.push(d);
	setKind(m, d, 10);
	const dest = empty();
	assert.deepEqual(importTable(dest, exportTable(m, "channels"), "channels").problems, []);
	assert.deepEqual(dest.channels.slice(0, 3).map(c => c.crcRejects), [0, 1, 2]);
	assert.equal(dest.channels[3].kind, 10);
	assert.equal(dest.channels[3].rxOnly, true);
	assert.deepEqual(importTable(dest, "Name,Mode,RX Frequency\nDMR2,DMR,446.1\n", "channels").problems, []);
	assert.equal(dest.channels.find(c => c.name === "DMR2").crcRejects, 2);
});
