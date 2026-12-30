<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2026 Jason M. Valley (HandiHam) -->
# HandiHam current development

This is the RC2 FastScan / Pager Priority and CPS RC2.4 public development line. The existing repository history, older integration patches, prior binaries and older build workflows are retained.

## Source layout

The first successful main-branch [RC2 workflow run](https://github.com/N1EMS/N1EMS-HandiHam/actions/workflows/rc2-builds.yml) verifies the published source archives, extracts them into the following directories, and commits the files. It refuses to overwrite an existing or partially initialized tree.

| Directory | Purpose |
| --- | --- |
| `development/firmware/Source/` | Complete RadioFoundry/HandiHam DM32 firmware, build system, drivers, tests, documentation and license notices |
| `development/firmware/Source/site/` | Web CPS and flasher source |
| `development/cps/` | Windows CPS source, Python backend, PowerShell UI, packer and offline tests |

After the first run the live source directories, not the frozen release ZIPs, are the development baseline. The public source has unset pager RICs disabled. Set your own RICs before enabling paging.

The importer uses the source archive SHA-256 digests and preserves executable bits and notices. It also makes a narrow web generator integration fix: the feature registry reads literal FEATURES += additions in the existing RC2 makefile as well as the initial list. No firmware runtime or CPS behavior is changed by that fix. It may also be run manually in a clone with `python3 tools/import_rc2_sources.py`; then use normal Git review and commit. The importer never flashes hardware.

## Automated builds

[Open Actions → HandiHam RC2 - firmware, CPS and web flasher](https://github.com/N1EMS/N1EMS-HandiHam/actions/workflows/rc2-builds.yml).

The workflow runs on changes to the current firmware or CPS source, pull requests touching those paths, and manual dispatch. A fresh C-SKY compiler/newlib build may take a substantial amount of time; subsequent builds use the toolchain cache.

In a completed run, open Artifacts to download:

- `HandiHam-DM32-RC2-firmware-<run-id>`: raw application BIN, SHA-256, build log and source commit. Firmware host tests and mandatory target stack checks gate the artifact.
- `HandiHam-CPS-RC2.4-Windows-<run-id>`: Windows installer, SHA-256 and exact source commit. Offline tests and embedded package integrity gate the installer.
- `HandiHam-web-CPS-and-flasher-<run-id>`: built web site and source commit. Web tests gate the artifact.

The artifacts expire after 30 days. They are experimental candidates, not automatically promoted to a stable firmware release or deployed to the live web site. The web candidate does not automatically install an unverified firmware image. No automatic physical radio flashing is performed. Target compilation and passing host tests do not verify RF performance or public safety suitability.

## Local development

```bash
# If necessary, seed a fresh checkout once.
python3 tools/import_rc2_sources.py

# Host tests only, then full target build with C-SKY GCC installed.
bash development/firmware/Build-HandiHam-DM32-RC2-FastScan.sh --test-only
bash development/firmware/Build-HandiHam-DM32-RC2-FastScan.sh

# CPS backend tests and Windows installer.
bash development/cps/Build-RC2.4.sh
```

Keep private codeplugs, subscriber IDs, backups, stock firmware, proprietary codec images and keys outside Git. Preserve the upstream source headers and licensing. Hardware testing remains opt-in and requires the owner's authorization.
