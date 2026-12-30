<!-- SPDX-License-Identifier: LGPL-2.1-only -->
<!-- Copyright (c) 2026 Henri Lavikainen OH6HL (changes) -->

# Codec 2 (vendored, 3200 bit/s only)

The voice codec of M17 (`CONFIG_M17`, core/m17). A copy of the files of upstream Codec 2 that the 3200 bit/s mode
needs, nothing else. LGPL-2.1: the license is `COPYING`, each file keeps its own notice. This directory is built only
with `CONFIG_M17=y`, with the third-party flags (no warnings checked), and can be dropped as a unit.

| Item | Value |
|---|---|
| Upstream | https://github.com/drowe67/codec2 |
| Commit | 310777b1c6f1af0bc7c72f5b32f80f6fd9136962 (2026-03-17), version 1.2.0 |
| Files | copied from `src/`, line endings LF; `codec2.c` and `codec2_internal.h` also carry the fixed-TX integration below |
| `codebookd.c` | generated: `generate_codebook lsp_cbd src/codebook/dlsp1.txt ... dlsp10.txt` (the input paths in its comments shortened) |
| `version.h` | `cmake/version.h.in` with the version filled in; reached as `<codec2/version.h>` through `-Icore` |

Build flags (Makefile, tests/host/Makefile): `-DCODEC2_MODE_EN_DEFAULT=0 -DCODEC2_MODE_3200_EN=1` (only the 3200
mode), `-DCODEC2_FIXED_3200=1`, `-D__EMBEDDED__ -DNDEBUG`, and
`-Dmalloc=codec2_malloc -Dcalloc=codec2_calloc -Dfree=codec2_free`, so every allocation (codec2.c, nlp.c,
kiss_fft.c) goes to the arena of core/m17/m17_voice.c. All of them happen in `codec2_create`; at 512 points the FFTs
need no temporary buffers. The other modes' code is referenced from `codec2.c` and `quantise.c` but never called:
the link needs `--gc-sections` with `-ffunction-sections` (the firmware's flags; the host test builds this directory
with them too).

With `CODEC2_FIXED_3200`, `codec2_fixed_3200.c` replaces only the 3200-bit/s encoder. It uses integer LPC/LSP
analysis, pitch, energy and LSPD quantization to emit the standard 64-bit Codec 2 3200 frame; the upstream floating-
point decoder is unchanged, so M17 receive and bitstream interoperability keep the reference implementation. The
encoder is not bit-exact with upstream: pitch and voicing decisions can differ. `m17VoiceTest` checks reference
decode level, silence, a known 120 Hz pitch, and rejects floating-point or libm dependencies in the fixed encoder's
object.

With `CODEC2_HIFI_3200_DEC` as well (`CONFIG_M17_HIFI_DEC`, the default with M17), `codec2_hifi_3200_dec.c`
replaces the decoder of `codec2_fixed_3200.c`, which is then left out. It follows the upstream decoder step by step
(LSP decoding and interpolation, `lsp_to_lpc`, `aks_to_M2` with the LPC post filter, `apply_lpc_correction`, phase
synthesis, `postfilter`, `synthesise`, `ear_protection`) in integers: log2 spectra in Q16, Wo in exact 1/40960 turns,
11-tap DFTs for the 512-point FFTs, a sum of sinusoids for the inverse FFT, and the reference's float rounding redone
in integers where a harmonic's bin is an exact half. Its state, inside `struct CODEC2`, holds RAM copies of its lookup
tables (11 KB), so the inner loops don't read scattered words from execute-in-place flash. `codec2_srand` (`sine.c`)
lets `codec2HifiDecTest` give it and the floating-point decoder the same random phases. docs/spec/m17.md 6.1 compares
the two decoders.

Not checked on the CK803S: instruction count, execution time, audible microphone quality or on-air interoperability.
Host verification does not prove the 15 ms radio budget. See docs/spec/m17.md.
