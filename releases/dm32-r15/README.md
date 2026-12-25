HandiHam DM32 R15 — Dual Watch Paging
Build: HHPAGER15-dirty. Based on RadioFoundry, MIT licensed.

This is a corrective firmware build, not a change to DAPNET or WPSD.
Reconstructed the R14 source by applying the retrieved R13 and R14 overlays
to the retained R12 tree whose compiled image matched the delivered R12 exactly.
The reconstructed R14 compiled successfully, matching its supplied size
(791032 bytes) but differing by 660 byte positions; exact binary reproduction
was not established. R15 retains the R14 NXDN/audio changes in the source.

Changes:
- Remove four core/UI paths that refuse or cancel A/B dual watch merely
  because the separate Background Paging (BPW) setting is enabled. BPW
  remains suspended while A/B owns RF; it resumes after dual watch ends.
- Drain queued POCSAG samples before a scan retune decision; measure the
  acquisition window from successful pager startup. Extend the visit when
  a real preamble is detected and retain the receiver while decoder sync holds.
  Noise/preamble-only visits are bounded. Resume normal A/B when sync ends.
- Check the other pane for a pager channel, including a pager VFO, and give
  it an earlier idle visit without forcing an active FM/DMR/air-mode call off.
- Retain the dedicated paging decoder, capcode configuration, separate
  background pager scheduling, existing deliberate PTT routing, transmit-
  deny checks for pager channels, and all TX guard code. Do not rely on
  this change to authorize any unattended TX.

Installation:
Back up your codeplug and calibration and keep a confirmed working R14
app BIN. Use the existing local web flasher. Either load the supplied
R15 raw application BIN with the verified existing codec-preservation
procedure, or run:
  bash Update-HandiHam-DM32-Dual-Watch-Paging-R15.sh
Then refresh the browser, select DM32 and Load HandiHam R15.
Updater supports verified R12, R13 or R14 local flasher manifests.
It only updates local web-flasher files, not the radio.
The radio retains its existing codeplug and codec if the normal flashing
procedure is followed; no codeplug data or proprietary codec is embedded.

Test: select an ordinary voice channel as A and the working 439.9875 MHz
POCSAG channel as B. B must hold your assigned RIC and baud rate. Start
dual watch with voice selected; send a personal page during idle A/B.
Verify that it alerts and that A/B resumes. Repeat with several send times,
then confirm normal PTT only on the selected voice channel.
The DM32 alternates its receiver; pages during other traffic or TX may
be missed. BPW is NOT an independent third watch frequency in A/B.
Dedicated POCSAG remains unchanged.

Rollback: flash the exact original R14 BIN in Rollback/ using your existing
codec-preserving flasher, not the reconstructed R14 build. The updater
also preserves the previous local web files in tools/r15-pager-backups.

Verification: C-SKY DM32 application compiled, 790964/901120 flash bytes,
208176/211456 RAM bytes; static task-stack check passed. Host POCSAG
regression fed synthetic late preambles, sync, address and "HI" payload
at 512/1200/2400 baud; all three decoded, sync loss released the watch,
and noise dwell remained bounded. R14 NXDN queue regression (97 checks),
engine (277), protocol (28926) passed. Local updater tested on an R14
fixture: byte-identical extraction, repeat-safe, no actual flash.
Documentation links checked. Older source warnings remain. No physical
DM32, live RF, sensitivity, PTT or interruption timing verification was
available. Full configuration matrix and full UI suite were not run.
Do not use for critical paging until an on-air test passes.

Source-Overlay contains cumulative R13/R14/R15 changed files relative
to the exact R12 source tree. Original RadioFoundry and third-party
notices retained; no proprietary AMBE codec or bootloader included.

## Offline flasher

HandiHam R15 independent local web flasher and CPS. Requires Python 3 and Chrome/Edge. Run Start-Flasher.cmd on Windows or bash Start-Flasher.sh on Linux/macOS, then open http://localhost:8765/flash/index.html?reporting=0. Select Install firmware, DM32, Load HandiHam R15. Use the normal verified codec-preserving backup and flashing steps. This does not include the old recovery file, proprietary codec, codeplug or calibration. Use minimum RF power and verify paging on air. Backend may offer network-dependent upstream features; the local R15 BIN does not require the build service. MIT licenses/attribution included. No physical radio verification.

SHA-256: 7b2783a498ec7df36fd6e585577748ea985bc311c7c4c9c0c228d4b1f401610e  deliver/HandiHam-DM32-R15-Offline-Web-Flasher.zip

Manifest hash and board verification passed. Browser runtime unavailable in build environment; no physical flash tested. Some feature catalog descriptions are generic downstream labels.

## SHA-256

730a5557c1d384b123fc17798f3bcf11689c5e5f5b3df4ba91c69b8f6d927cfb  HandiHam-DM32-Dual-Watch-Paging-R15.bin
6deabe56ea33eb1fa13a4bf2992286bf07501db1b9e308ee17dc60a43269d722  Update-HandiHam-DM32-Dual-Watch-Paging-R15.sh
f29f70102ed26d3d51c17384c39511b7c0484f24f32635e9e2dfe94e1867d72b  Rollback/HandiHam-DM32-NXDN-RX-R14.bin
