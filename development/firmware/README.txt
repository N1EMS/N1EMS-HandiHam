HANDIHAM AURORA DM32UV — RC2 FASTSCAN + PAGER PRIORITY
Copyright 2026 Jason M. Valley (HandiHam changes).
Based on the saved RC2 RadioFoundry fork; original LICENSE, AUTHORS, SPDX
headers, notices and source retained. No proprietary codec or stock BIN.

Components:
- Corrected the embedded POCSAG sample timestamp tolerance (4 ms instead
  of 125 us). True missing 32 ms sample blocks still reset the decoder.
- Fixed monotonic start-to-start wake cadence, with missed wake slots
  coalesced: 512 baud 500 ms / 100 ms probe; 1200 baud 220 ms / 60 ms;
  2400 baud 100 ms / 45 ms. A detected preamble gets the full sync
  acquisition window. Sync has priority through consecutive 544-bit
  batches; no arbitrary 12 s cutoff. Next-sync watchdog releases a stalled
  decoder. All Call listens through every frame; no frame sleeping.
- Background Paging is serviced at quiet zone/VFO scan boundaries. No
  interruption of active voice, digital acquisition or priority peeks.
  Voice scanning pauses during page sync; the next voice stop is restored
  and gets its complete dwell. Dedicated pager dual watch also holds on
  sync with a next-sync watchdog.
- Manual PTT outranks even valid paging sync and returns to the selected
  voice channel (zone-scan start channel while searching, dual selected
  pane, or current manually selected channel) before keying. A protected
  dispatch-reply window begins on release: minimum 5 seconds, extended
  through received traffic and transmit tails; longer explicitly configured
  reply/dual delay values are honored. Automatic paging and dual switching
  yield during this window. Deliberate channel selection can supersede it.
  Failed foreground RF restoration prevents transmit; no automatic TX or
  queued PTT, and all dedicated POCSAG channels are still receive-only.
- Zone scans read the selected codeplug record once whenever possible.
  The existing reliable 25 ms empty-channel dwell, 50 ms DMR minimum
  and 75 ms uncertain DMR fallback are retained. Actual channel speed is
  not measured on hardware. Use Tools > Scan > Zone scan speed:
  Empty-channel dwell = 25 ms, Resume after call = 0 s (or 0.5 s).
  Saved radio settings are not forcibly changed.
- An invalid optional RIC bank does not defeat configured All Call.
  Selective RIC filtering still refuses malformed banks.
- Existing RC2.4 CPS compatibility retained (HHRC2-dirty ID), unchanged
  codeplug schema, saved paging frequencies, IDs, modes, and transmit settings.
  Public edition: absent RIC slots default to disabled (2097152);
  configure your own RICs or All Call. No saved RIC is removed.
  The ID intentionally stays RC2 to satisfy the CPS exact-version guard.

BUILD / TEST
Extract ZIP in Ubuntu/WSL. Inside the extracted folder:
  bash Build-HandiHam-DM32-RC2-FastScan.sh --test-only
  bash Build-HandiHam-DM32-RC2-FastScan.sh
The build requires an existing C-SKY GCC/newlib compiler (CK803S), make,
native C compiler, Python 3 and binutils. Specify CROSS=/path/to/csky-elf-
if required. Use the original included Source/tools/build-csky-toolchain.sh
if the toolchain must be installed (requires apt/network/disk space).
Successful build and stack check exports HandiHam-DM32-RC2-FastScan.bin,
its SHA256 and the build log to /mnt/c/Users/Public if available, otherwise
Output/ beside this file. OUT_DIR can override that location.
Use only the newly built output from a successful command; no flashing is
performed by these scripts. Back up the current radio codeplug and working
application. Use the established codec-preserving DM32 flasher; never flash
the bootloader, calibration or proprietary codec area.

TEST STATUS
See Tests.txt. The simulator verifies timing and radio-state behavior;
the C-SKY compiler is not installed in the preparation environment, so
the target image, target link/stack checks, physical RF paging, sensitivity,
actual scan rates and no-unwanted-TX tests on a real radio remain unverified.
POCSAG is asynchronous; without preamble, the receiver cannot know when a
new transmission will occur. The DM32's shared RF chain cannot hear page
sync while tuned to a voice frequency. During a received batch All Call
keeps the tap awake and voice scan waits. Other RF activity may delay the
next wake slot; this is not a mission-critical guaranteed paging receiver.
