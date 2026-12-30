# HandiHam CPS RC2.4 — Windows (public preview)

Released December 29, 2026.

- [Windows installer](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/cps-rc2.4/HandiHam-CPS-RC2.4-Setup.exe)
- [Complete CPS build source ZIP](https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/cps-rc2.4/HandiHam-CPS-RC2.4-Source.zip)
- [SHA-256 checksums](SHA256SUMS)

RC2.4 provides Windows radio read, write and firmware flash, BIN open/save, typed channel editor fields, per-channel subscriber IDs, analog tones, P25/DMR details, talkgroup banks, zone and receive-group ordered membership editors, paging banks, APRS and the remaining implemented RC2 mode data. Unknown settings are preserved where supported. Some full web editor features (including trunked system entries and encryption keyring) are not implemented; see the included README and WEB-PARITY.md.

The public edition leaves absent RIC slots disabled rather than preloading an owner's RIC. Configure your own. It does not contain a private codeplug. Automatic backups are saved in Windows Documents / HandiHam Backups.

The installer is unsigned. Offline backend, codeplug and firmware protocol tests and the installer payload hash passed. Windows GUI runtime and physical radio operation have not been verified on this build. The source ZIP contains the current payload, build tests, packer, runtime and launcher template; the redundant former payload copy and private fixture-specific tests were omitted. Build in Ubuntu/WSL with `bash Build-RC2.4.sh`.

Firmware source and instructions: [RC2 FastScan / Pager Priority](../dm32-rc2-fastscan/README.md).

Experimental software; make backups before writing, use only authorized frequencies, and do not rely on unverified equipment for life safety.
