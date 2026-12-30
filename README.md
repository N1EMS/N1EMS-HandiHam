# HandiHam by N1EMS — DM-32UV Public Safety / Accessibility Edition

**v0.9.35 · Experimental amateur-radio firmware · Owner-tested development baseline**

HandiHam is an accessibility-focused downstream fork for the Baofeng DM-32UV. It is derived from [DM32-nxdn-p25 by lyra XE1POC](https://github.com/donttellmeimcute/DM32-nxdn-p25), which builds on [RadioFoundry](https://github.com/RadioFoundry/RadioFoundry) and [Open25-DM32](https://github.com/tylerwatt12/Open25-DM32). The embedded RadioFoundry source is pinned to `e89121e97a314f0ddd0475f848713ba10710d7db`. Upstream history remains intact; the original README is available in the parent repository. The source-license record is preserved in `docs/`.

## Current development and automated builds

- [Development workflow and source layout](development/README.md)
- [RC2 GitHub Actions builds](https://github.com/N1EMS/N1EMS-HandiHam/actions/workflows/rc2-builds.yml)

The RC2 workflow seeds a directly browseable source tree from the checksummed public source archives on its first successful main-branch run. After that, edit the source under `development/firmware` or `development/cps` rather than changing release archives. Firmware, CPS and web build artifacts are generated on source commits and pull requests. Candidates remain separate from hardware-verified releases.

## RC2 FastScan / Pager Priority + CPS RC2.4 — December 29, 2026 (public preview)

- **[Download HandiHam CPS RC2.4 for Windows](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/cps-rc2.4/HandiHam-CPS-RC2.4-Setup.exe)**
- [CPS RC2.4 source and installation notes](releases/cps-rc2.4/README.md)
- **[Download RC2 FastScan DM32 application firmware BIN](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/HandiHam-DM32-RC2-FastScan.bin)**
- [RC2 FastScan firmware source and build instructions](releases/dm32-rc2-fastscan/README.md)
- [Firmware source updater / build script](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/Update-HandiHam-DM32-RC2-FastScan.sh)

RC2 adds paging synchronization priority, manual PTT takeover, a protected dispatch reply window, and background paging during quiet scanning. The public source leaves unset paging RICs disabled. An owner-supplied prebuilt DM32 application BIN is available; it may retain the earlier default RIC, so configure your own paging settings before enabling. The BIN passed static DM32 header, board, version and codec-boundary validation; host tests passed on the source, but physical RF and life-safety performance are unverified. CPS RC2.4 is also a preview (offline tests passed; Windows GUI and radio hardware unverified).

## Experimental R15 — December 25, 2026

- [DM32 R15 application firmware BIN](releases/dm32-r15/HandiHam-DM32-Dual-Watch-Paging-R15.bin)
- [R15 firmware and cumulative source overlay, tests, exact R14 rollback and notices](releases/dm32-r15/HandiHam-DM32-R15-Firmware-and-Source.zip)
- [R15 standalone offline web flasher ZIP](releases/dm32-r15/HandiHam-DM32-R15-Offline-Web-Flasher.zip)
- [R15 local web-flasher updater (R12–R14 installations)](releases/dm32-r15/Update-HandiHam-DM32-Dual-Watch-Paging-R15.sh)
- [R15 installation, limitations and SHA-256 checksums](releases/dm32-r15/README.md)

R15 is an experimental single-receiver dual-watch paging improvement, not a critical paging guarantee. Backup first; use the existing codec-preserving flasher. No proprietary codec, personal codeplug or calibration data is included. The older v0.9.35 section below describes the previous source release.

## HandiHam Console — standalone Windows x64 (experimental)

- [Console-only Windows executable](releases/console-0.10.69/HandiHam-Console-Windows-0.10.69-Setup.exe)
- [Console setup and limitations](releases/console-0.10.69/README.md)

Direct USB radio control and monitoring; no embedded hotspot engine or DMRGateway. Separate from the hotspot product, with separate Windows settings and desktop shortcut. Offline backend and payload integrity tested; Windows GUI launch and RF operation have not been verified.

## Purpose

A practical radio for blind and low-vision operators, radio amateurs, and volunteer communications. This is not a certified public-safety radio or a substitute for approved life-safety equipment.

- English voice guidance: 105 core and everyday operator clips at three selectable build-time sample rates. Off, Essential, Standard and Full prompt levels. Unknown words may still be spelled; unrestricted message text-to-speech is not implemented.
- POCSAG receive, CAP/RIC settings, per-address alert selection and repeat, inbox and background pager watch (BPW). Use either BPW or dual watch; it does not guarantee continuous reception of simultaneous traffic.
- Selective calling: six configurable banks, two-tone, five-tone and long-tone all-call. Select **one** bank per channel in this release.
- FM, commercial FM receive, NOAA weather, marine and convenience FRS/GMRS/MURS receive tools; conventional digital modes inherited from the parent (DMR, P25, NXDN, YSF, D-STAR and experimental dPMR).
- TeamTrack direct RF APRS position and labeled pin functions; GPS and location utilities.
- Light, dark, high contrast and red night themes; practical tools ordered before technical utilities.
- Web CPS for programming codeplugs, with accessible labels, collapsed RIC fields and matched firmware options.

## Download / build

### Offline CPS — v0.9.35 R2

**[Download the owner-tested Offline CPS ZIP](https://n1ems.github.io/N1EMS-HandiHam/downloads/HandiHam-v0935-Offline-CPS-R2.zip)** · [GitHub download file](https://github.com/N1EMS/N1EMS-HandiHam/blob/gh-pages/downloads/HandiHam-v0935-Offline-CPS-R2.zip) · [SHA-256](https://github.com/N1EMS/N1EMS-HandiHam/blob/gh-pages/downloads/HandiHam-v0935-Offline-CPS-R2.zip.sha256)

Extract the entire archive. On Windows, run `Start-HandiHam.cmd`; on macOS or Linux (Python 3 required), run the corresponding launcher. Test Radio Connection, then Read from Radio in Chrome or Edge. Includes standard serial transfer, accessible status messages and local POCSAG hotspot testing. No Internet connection or new firmware flash is required for normal offline CPS operation after download.

[Web CPS](https://n1ems.github.io/N1EMS-HandiHam/codeplug/) · [Firmware and downloads](https://n1ems.github.io/N1EMS-HandiHam/flash/)


**[Open the HandiHam v0.9.35 source branch](https://github.com/N1EMS/N1EMS-HandiHam/tree/handiham-v0935).** This default branch preserves the original upstream baseline; use the HandiHam branch for the build and CPS below.

This source release contains no ready-to-flash binary, stock firmware, calibration dump, proprietary codec image, user codeplug or private hotspot settings.

Use Ubuntu or WSL with the upstream native C-SKY toolchain. Clone the HandiHam branch:

```bash
git clone --branch handiham-v0935 https://github.com/N1EMS/N1EMS-HandiHam.git
cd N1EMS-HandiHam
```

From that checkout:

```bash
python3 tools/release_handiham.py --jobs 4
```

If the cross compiler lives elsewhere:
```bash
python3 tools/release_handiham.py --cross /path/to/csky-elf- --jobs 4
```

The CPS site generator also requires `markdown-it-py==3.0.0`, `mdurl==0.1.2`, and `resvg_py==0.5.0` (install into your build Python environment). The builder fetches the pinned RadioFoundry source, applies the archived patch sequence and v0.9.35 changes, and runs **all and stack-check**. It retries a smaller voice bank only on detected flash overflow. Expected output: `dist/HandiHam-N1EMS-v0.9.35.bin` and its SHA256. No automatic flash. The build also produces `dist/cps/`. Start it locally:

```bash
python3 -m http.server 8000 --bind 127.0.0.1 --directory dist/cps
```

Open http://127.0.0.1:8000/codeplug/ in a supported browser. Use the same release's CPS and BIN. For installation, use the proven compiled-BIN workflow, follow the parent recovery documentation, and keep a complete backup of calibration and codeplug. Browser flashing is experimental and not hardware-verified in this fork release. The local installer page is at http://127.0.0.1:8000/flash/; do not flash from it until a matching release manifest and hardware test are available.

See [release notes](https://github.com/N1EMS/N1EMS-HandiHam/blob/handiham-v0935/CHANGELOG.md), [test status](https://github.com/N1EMS/N1EMS-HandiHam/blob/handiham-v0935/docs/handiham-validation.md), and [license/attribution](https://github.com/N1EMS/N1EMS-HandiHam/blob/handiham-v0935/docs/handiham-attribution.md).

## Safety and scope

Receive and transmit only as authorized; use independently certified equipment for mission-critical duty. Convenience receive tools do not confer transmit authorization. Test paging, voice, and channel behavior before operational reliance. No promise of uninterrupted paging while receiving a different channel.

## Contributing

Please include radio model, firmware version, a reproducible procedure, and whether a report is from actual radio hardware. Never submit a raw calibration dump, real codeplug, hotspot credentials, private pages, or stock firmware. The maintainers welcome accessibility and reproducibility feedback.
