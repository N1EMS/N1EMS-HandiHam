HandiHam v0.9.31 experimental cumulative Ubuntu update
Requires existing DM32-HandyHam and v0.9.21+ baseline.
Builds BIN and SHA256 to the Windows Public folder (historical installer); restarts CPS after 5 seconds.
No automatic flash. Preserve the working recovery BIN.

FRS 22, GMRS 30 receive frequencies, MURS 5: RX tone picker, scan,
manual selection, session priority shortcut. Existing BPW/FM/WX/marine
are preserved. Convenience services receive only.

TeamTrack: CPS Radio > enable and choose up to 10 stored amateur
simplex channels. Write codeplug. Coordinate an appropriate simplex
frequency with team members. Select that channel on each radio.
Tools > TeamTrack > Join channel team: configures direct APRS on this
frequency, enables receive and queues a position. Set valid individual
amateur callsigns and fresh GPS/host position first. Automatic reports
default off; enable explicitly for 60-second reporting. Voice priority
is handled by existing APRS carrier sense and PTT abort.

Tools > TeamTrack > Drop labeled pin: FOUND SUBJECT, EMERGENCY,
HAZARD, RENDEZVOUS, SEARCH POINT, AREA CLEARED. Hold OK for the first
two; ordinary labels send on select. Broadcast is a standard APRS item
and creates an independent fixed-position entry in TeamTrack's received
position cache. No recipient selection required. Pins and stations
show distance, bearing and age; pin details show coordinates. The
cache is finite and volatile. No delivery guarantee or auto-repeat.
Directed location alerts and position requests remain available.
No emergency-service certification, no dedicated satellite messaging
or SAME decoder. Amateur APRS is public: avoid private subject data.

Source patch application, Python and CPS JavaScript syntax, channel
frequency assertions and APRS item encode/decode round-trip passed.
Local firmware compilation and RF/hardware verification still required.

v0.9.28 NOAA receive correction: direct channel selection listens with
open squelch after tuning; Best Station scans all seven frequencies
with audio muted, then opens the selected strongest signal. Analog
utility seeking uses the same noise threshold as normal FM reception,
not the board carrier flag. Enter utilities during RX, not TX.
TeamTrack now reports the exact channel eligibility failure on Join
and Drop Pin, without removing the CPS permission or simplex checks.

v0.9.28: CAP cards for both channel POCSAG and BPW. Number fields,
ten exclusive alert sound choices and individual repeat checkboxes.
Volume remains shared across all CAP codes, as before. Old codeplugs
retain their existing tone and common repeat setting. New alert bytes
use bit 7 for per-CAP repeat override, bit 6 for repeat, low four bits
for tone; flash this firmware BEFORE writing CPS settings using new
CAP panels. Unmatched CAPs use the shared legacy repeat setting.
Source patch, JS syntax, old/new encode/decode, host tests passed.

v0.9.29 English accessibility overhaul.
Full mode announces logical input actions, focused menu labels and values,
screen titles and volume changes. Common words use whole-word recordings;
unrecognized names and text are spelled (not unrestricted natural TTS).
All prior RIC collapse, paging, NOAA, TeamTrack changes remain included.
Fast navigation coalesces to the final focus; current transmission, received
voice and paging alerts retain priority. PIN and encryption key text is
intentionally never spoken. PTT and tone burst are spoken only after release.
Custom-drawn screens have title/action fallback; not a complete screen reader.
Clear bank: 100 clips, 6 kHz ADPCM; compact bank: 70 clips, 4 kHz ADPCM.
The build retries the compact bank only on detected flash-size overflow.
The compact bank retains all original 60 prompts and spells more words.
The new voices are synthesized by Flite US SLT, not a human recording.
Run Settings > Sound > Voice prompts > Full for expanded navigation.
Source audit: 49 logical input actions, 83 screen definitions; 170 decoded
clips tested for duration, nonzero audio, token mapping and bounds.
This is NOT a completed hardware test. To verify on DM32:
1. Set Full, test Off/Essential/Standard/Full spoken correctly.
2. Tap every keypad key, side key, long press, knob step and volume turn.
3. Open every accessible menu, move focus, change value, return and repeat.
4. Verify all mode names, channels, zones, frequencies, TG and ID.
5. Confirm PTT, incoming audio and pager alerts aren't interrupted.
6. Test fast scrolling, dual watch, NOAA and BPW; verify no stalled audio.
7. Verify no PIN or encryption key digits are spoken.

v0.9.30: stack safety repair. Restores the original radio request size,
moves speech text and menu item buffers to static storage, separates
speech work from the draw call stack, reserves 256 more bytes for UI
stack, and keeps the build's stack-check mandatory. Voice features
and CPS remain cumulative. Target stack check runs on the local build.

v0.9.31 Public Safety profile. Kawaii decorative UI disabled; M17,
cross-band/SFR, orbital pass tracking, Morse generation, APRS Internet
gateway disabled. Radiosonde decoder and menu removed. GPS, direct RF
APRS, YSF, broadcast FM, NOAA, paging, and light/dark/red night themes
retained. No separate animation implementation was found in core UI;
Kawaii decorative rendering is excluded. Voice bank now 130 clips at
8 kHz; capacity fallback is the previous 100-clip 6 kHz bank, not 4 kHz.
Unknown words still use spelling fallback. RF and physical audio tests pending.

v0.9.32: Public Safety menu and CPS reconciliation.
Tools now lists visible entries using one shared order table, with Scan,
Weather, TeamTrack, Position/GPS, RF APRS, FM broadcast, Marine, FRS, GMRS
and MURS first, followed by applicable technical and maintenance tools.
Rows not supported by the build or hardware remain omitted. Numeric Tools
shortcuts follow the new visible order, not old internal enum IDs.
Existing Messages still contains the pager inbox. Codeplug and feature
IDs are unchanged. Removed modes are not offered for new channels;
unsupported channel records produce Problems warnings.
SFR configuration controls are omitted. YSF, POCSAG and selective call
remain offered as appropriate. All prior release changes remain included.
Tested on clean archived source: menu order includes each of the 27 IDs
once; same table drives count and row selection; CPS patches repeat
safely, JavaScript syntax and mode availability checks pass. 49 logical
actions, 82 screen definitions and both speech banks passed source/host
checks. Target build and stack-check run on your Ubuntu machine, not
bypassed. No automatic flash; the completed BIN and SHA256 go into
Windows Public. CPS server restarts after five seconds.

Installer correction: both legacy and current CPS mode registry filter
layouts are recognized. Tested the original site-overlay and served CPS
together, including repeated installation and JavaScript syntax checks.

v0.9.33: flash-capacity correction for English prompts. The preferred
bank is 88 words/digits/letters at 6 kHz (117,004 encoded audio bytes).
The voice is pitch-preserving, slightly faster with shorter silence.
If flash is full, automatically retry the 85-clip 5 kHz bank, then the
70-clip 4 kHz bank. All 60 original core tokens are preserved in each.
Explicit FLASH percentage/byte overflow detection, mandatory target
stack-check, no size-limit bypass, no auto-flash. The CPS overlay fix
and Public Safety menu order remain cumulative. Ordinary menu words
within the bank are spoken, not spelled. Unknown names still spell.
An OpenGD77-style separate external voice pack is not implemented in
this release: it requires a reserved, verified DM32 data-flash region
and CPS voice-pack write path (no overlap with codeplug or ID database).

v0.9.34: Recent/Recents and common inbox operations spoken as whole
words, including in the minimum bank. Inbox focus speaks the message
number and unread/read state rather than automatically spelling the
message preview. Full message screen announces a friendly title; the
full text remains visible. This release does not implement unrestricted
on-radio TTS for arbitrary received messages. A separate voice pack
increases fixed words but is not itself a general TTS engine.
Host decoding and token tests: 96/93/80 clips, Recent and Recents one
token each, Message 1 Unread three tokens, Full message two tokens.

v0.9.35: operator-first vocabulary. All three banks contain identical
105 clip IDs (60 core clips, 45 everyday words). The fallback changes
sample rate, not which menu words are available. Zones, Channels,
Contacts, Messages, Recent, Tools, Settings, Sound, Display, Voice,
Prompts and common navigation controls are whole words in all banks.
Callsign spelling and number announcements remain. No new arbitrary
message TTS or multi-bank selective-call implementation in this release.
Host menu token checks and decoding checks passed for all three banks.
Encoded audio sizes: 140770, 117275, 93762 bytes. Target build and
stack check remain mandatory. 
