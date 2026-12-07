# HandiHam v0.9.35

First candidate public source rollup of the owner-tested v0.9.35 baseline.

- Equal vocabulary in all three voice banks: Zones, Channels, Contacts, Messages, Recent, Tools, Settings and common operational controls are spoken as whole words.
- Cumulative POCSAG, BPW, dual-watch, selective call, TeamTrack, FM/weather tools, RSSI, alert and CPS improvements.
- Public Safety profile removes M17, SFR/cross-band, orbital pass tracking, radiosonde, APRS Internet gateway, Morse generation and Kawaii decoration from the build.
- Publication wrapper uses portable output paths, validates image maximum 901120 bytes and requires stack-check.
- Obsolete initial voice audio file hunks omitted; current Flite-generated banks are retained with their source generator and notices.

Not yet included: multi-bank selective calling on a single channel, unrestricted received-message text-to-speech, a dedicated separately uploaded voice pack, or verified browser-based flashing.
