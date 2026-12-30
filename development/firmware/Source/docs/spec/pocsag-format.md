<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Jason M. Valley (HandiHam changes) -->

# POCSAG message format overrides

The two address function bits do not universally identify the message
encoding. A transmitter may send seven-bit text on function zero.
The existing decoder interprets function zero as numeric; all other
functions as alphanumeric, unless an explicit override exists.

The optional radio-wide settings key 0x00DF contains version byte 1,
followed by at most 60 four-byte records. The first three bytes carry
the 21-bit CAP address, little-endian; the upper three bits must be
zero. The fourth byte contains four two-bit values: bits 1:0 for F0,
3:2 for F1, 5:4 for F2, and 7:6 for F3. Values 0 through 3 are
function default, alphanumeric, numeric and tone only, respectively.
Duplicate addresses, zero-format entries or invalid lengths make
the whole record invalid; default decoding then applies. The CPS
rejects invalid records and refuses to write overrides to older firmware.

Existing RIC records, filters, paging acquisition and scheduling
are unchanged. Overrides are keyed by address and never grant permission
to receive an otherwise filtered page. Tone-only overrides require a
validly completed message. The inbox and home preview use the same
decoded message.
