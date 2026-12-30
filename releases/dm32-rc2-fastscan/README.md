# HandiHam DM32UV RC2 — FastScan and Pager Priority (public preview)

Released December 29, 2026. The owner supplied a locally built DM32 application BIN following the source publication. Both the binary and full public source are available.

## Download firmware BIN

- **[HandiHam-DM32-RC2-FastScan.bin](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/HandiHam-DM32-RC2-FastScan.bin)** (789,732 bytes)
- [Matching SHA-256 sidecar](HandiHam-DM32-RC2-FastScan.sha256)

Firmware identity: `HHRC2-dirty`. Static validation using CPS RC2.4 confirmed DM32 board identity, expected application header, size below the codec boundary, and codec-preserving upgrade plan. No flash or radio test was performed during publication. Back up first and use the codec-preserving CPS/flasher. This is a raw application, not stock firmware or a full flash image.

The uploaded binary is the owner's exact build, not a reproducibly rebuilt binary from the public source. It may retain the original default paging RIC; the public source has unset RIC slots disabled. Configure your own paging RICs or intentional All Call before enabling paging. Existing programmed settings remain user-controlled. Target stack-check logs and physical reception/transmission results were not supplied.

## Build in Ubuntu / WSL

1. [Download the public updater](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/Update-HandiHam-DM32-RC2-FastScan.sh).
2. In Ubuntu / WSL, change to its download directory and run:

   ```bash
   bash Update-HandiHam-DM32-RC2-FastScan.sh
   ```

The updater downloads the two source parts only when the complete archive is absent, joins them, verifies the ZIP SHA-256, extracts to a new directory, runs the host tests, and builds with the installed C-SKY GCC/newlib toolchain. It does not flash a radio. If a compiler is missing, install the dependencies and run the included `Source/tools/build-csky-toolchain.sh` in the extracted tree. The source contains the full RadioFoundry fork, tests, build scripts and original upstream license/attribution.

### Manual download

The archive is split solely to accommodate the publication connection's size limit.

- [Source part 001](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip.001)
- [Source part 002](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip.002)
- [Build script](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/Build-HandiHam-DM32-RC2-FastScan.sh)
- [SHA-256 checksums](SHA256SUMS)

If downloading manually, keep both parts together and join them using:

```bash
cat HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip.001 HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip.002 > HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip
sha256sum -c SHA256SUMS --ignore-missing
```

The updater also supports `--test-only`. Output is `HandiHam-DM32-RC2-FastScan.bin` plus a build log and hash, in Windows Public when available or the extracted source's Output folder. Use the existing codec-preserving flasher and preserve backups.

## Changes

- Priority: manual PTT, dispatch reply window (at least five seconds after PTT release, extended on received activity), acquired paging synchronization, then ordinary scan.
- Fixed monotonic wake cadence, quiet-boundary background probes, synchronization hold across valid consecutive batches, and decoder timestamp tolerance correction.
- Preserved 25 ms empty-channel dwell, DMR-specific dwell and the RC2 codeplug format and firmware identity.
- Dedicated POCSAG remains receive-only.
- Public edition starts with unset RIC slots disabled. Configure your own RICs or intentional All Call. Existing programmed RICs are preserved.

## Verification and limitations

35 integrated host radio-state checks passed. POCSAG host decoder tests passed at 512/1200/2400 baud, both polarities, plus clock jitter, missing sample block, bank, dual-watch and scheduling tests. Physical RF reception, real DAPNET reception, target flash/link and timing are not confirmed. The DM32 has a single RF receiver; overlapping voice and paging can be missed. This is experimental amateur-radio firmware, not certified public-safety equipment or a sole life-safety pager. Transmit only on channels you are authorized to use.

No stock firmware, proprietary codec, personal codeplug, radio backups, or real subscriber IDs are included in the public source package. Upstream notices and dependencies retained.
