# Validation and release status

The maintainer reported that v0.9.35 was working and the audio prompts acceptable on their DM32-UV. Personal DAPNET RIC paging was configured; do not treat this as certification of all RF modes or conditions.

Clean pinned-source reconstruction and the complete firmware patch sequence were verified in the publication environment. Host checks in development: voice-bank decode duration and word/token coverage (105 clips per bank, 6/5/4 kHz); 49 logical input actions and 82 screen definitions audited; CPS patch and JavaScript syntax checks; menu order mapping checked. The public source profile has empty CAP/RIC defaults and the removed mode is excluded from the CPS registry. The public packaging wrapper has not been cross-compiled in the preparation environment; validate it on the maintainer's Ubuntu machine before attaching a BIN to a GitHub release.

Release gate: compile with mandatory stack-check; verify BIN size and SHA256; flash via the proven workflow; confirm boot, channels/zones, voice, FM, POCSAG, BPW, A/B, selective call, CPS read/write with a saved codeplug, and restore procedure. Verify browser flasher independently before advertising support. Hardware tests for all inherited modes, regulatory conformity and life-safety certification are not established.
