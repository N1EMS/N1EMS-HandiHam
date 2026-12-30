HANDIHAM CPS — RC2.5 (startup personalization)
Native Windows Forms application for Baofeng DM-32UV, HandiHam R15 (HHPAGER15), R16 (HHMSG16), RC1 (HHRC1), and RC2 (HHRC2).
Copyright 2026 Jason M. Valley (HandiHam project); based on RadioFoundry.
Windows 10/11 x64, .NET Framework/Windows PowerShell 5.1 (built in), USB serial
programming cable and Windows driver. No browser, local server, WSL or network.

1. If desired, build/install RC2 separately using the verified codec-preserving
   installer; save the original factory firmware, stock codeplug and calibration.
2. Double-click HandiHam-CPS-RC2.5-Setup.exe. The package verifies its
   embedded SHA-256, installs a per-user launcher and makes a desktop shortcut.
   It is not Authenticode-signed. Check the published SHA-256 before running.
3. Switch on the radio normally (not in bootloader mode), connect the
   USB programming cable and select its COM port. Click Read radio (Ctrl+R).
4. Edit the grids. Slot values are actual 1-based firmware record numbers.
   Enter the applicant's own callsign/DMR ID. Add rows in free slots.
   Use the record action bar or Edit menu to add, duplicate, delete,
   move, renumber, and undo records. Fixed banks retain their physical slots.
   Unsupported records and fallback references are protected. Tab and F2 edit cells.
5. Save BIN (Ctrl+S) for an offline copy. Write radio (Ctrl+W) reads the destination automatically when
   an offline BIN is open, retaining the loaded edits. It verifies the firmware identity, rereads
   the radio, writes a timestamped backup to Documents\HandiHam Backups,
   refuses a changed baseline, writes protected-range-checked changed
   sectors using the HandiHam CPS protocol, and verifies each sector and final read.
   Never unplug during write. Keep the original backups private.
6. Background Paging baud drop-down includes 512 / 1200 / 2400 bps.
   Dedicated POCSAG memory channels support 512 / 1200 / 2400 in RC1.
   512 in dedicated memories is refused on R15/R16; 512 background works.
   All call (any RIC) is the Monitor all setting; in RC1 tone-only pages
   generate an ordinary alert and inbox entry. No automatic rate detection. Set your own receive frequency and
   RIC before enabling; public RC2 defaults every unset RIC slot to
   disabled (2097152). Default receive frequency is 439.9875 MHz.
7. Talkgroup Banks use slot 1–10 and memberships like
   G:91:Worldwide; P:123456:My Friend. Assign bank number on DMR channel.
   The firmware shares a 4 KB settings sector with other features, so all
   banks combined may not fit at maximum capacity. CPS refuses overflow.
8. APRS profiles, zones, contacts and receive groups are native grids.
   P25, NXDN, YSF and D-STAR conventional tags have principal mode fields.
   Unknown settings, mode-specific extensions and legacy bank records are
   kept unchanged. Raw stock CPS format, DMR ID database, trunking system
   editor, firmware flashing, full per-channel multi-RIC options, restore
   of another radio's codeplug and every advanced mode field are NOT exposed
   in RC1. No stock calibration or codeplug is bundled.
9. Candidate status: model tests on Linux, cross-check with the source web
   editor model, packaging verification. The user confirmed the preceding Windows installer launched and connected
   to R15, where the old identity gate rejected it. This candidate fixes the
   gate, but physical read/write testing has not yet been completed. Treat this as a first test build,
   not as a production replacement for every setting in the web CPS.

Keyboard: Ctrl+N new offline, Ctrl+O open, Ctrl+S save, Ctrl+R read,
Ctrl+W write, Ctrl+keypad + / - text size. All user interface is local
Windows Forms, using the embedded CPython/pySerial transport. Files are not
uploaded anywhere. To remove, delete the HandiHam CPS shortcut and
%LOCALAPPDATA%\HandiHam CPS. Leave your backup directory intact.

Open-source notices: see LICENSE, AUTHORS, CONTRIBUTORS and runtime/LICENSE.txt.
The Windows bootstrap originates in HandiHam Connect. Its script is replaced
with a CPS-specific installer; it may retain the original PE icon/metadata.


RC2 adds firmware-dependent expanded paging banks; upgrade to RC2 before writing an expanded codeplug. Read your
radio, then save the automatically created backup before editing.
Paging RICs now show an Enabled dropdown, Sound dropdown (the radio's
ten alert patterns), and a separate Repeat dropdown (Default/Yes/No).
Default uses the background repeat setting. The preview button plays a
PC approximation of the firmware's exact tone frequencies and durations.
For example, legacy alert bytes 194, 129, 133 decode to sound 3 repeat Yes,
sound 2 repeat No, and sound 6 repeat No. Unchanged bytes are preserved.
Disabled RICs are blank and Enabled=No rather than showing the sentinel.

Selective Call contains six banks. Set Type to 2-tone or 5-tone,
enter the corresponding two or five comma-separated frequencies in Hz
and durations in ms, and enable RX or TX as appropriate. Frequency is
300.0–3000.0 Hz, duration 40–5000 ms, adjacent identical frequencies
are not supported. Set Gate audio=Yes for selective squelch. For timeout
reset, enter a positive second count. For long all-call, enter frequency
and 6–30 seconds; choose the all-call sound separately. All-call TX is
opt-in, enabled only when TX is also enabled. This is distinct from
POCSAG any-RIC All Call.

Assign one or multiple bank slots on Channels, Mode=SelCall,
SelCall banks=1,2 (example), SelCall TX bank=0 for no tone transmission.
For receive-only, set RX only=Yes. To transmit, explicitly enable TX on
the assigned bank, choose it as TX bank, and set RX only=No. A new or
converted FM record has a safe receive-only base. Existing per-channel
inline records are visible and editable under Inline SelCall; an old
inline version is preserved exactly until edited. Unsupported formats
are not silently converted. Shared bank opaque tails are preserved.
RF receive/transmit and the Windows GUI still require actual-radio
testing. Selective-call firmware code is unchanged. Targeted tests compile the exact
RC1 firmware selective-call parser and verify the CPS bytes; no physical
RF test is claimed. No new firmware BIN is included.

TeamTrack: enable on the Radio tab. In the TeamTrack tab choose up to
ten stored, transmit-enabled amateur simplex FM memories from the
channel dropdowns. This corresponds exactly to firmware key 0x50 and
allowlist keys 0x51–0x5A. The CPS will not initiate APRS transmissions.
When TeamTrack is enabled, the firmware limits direct APRS transmissions
to an allowed channel with matching custom RF frequency, no path, and
the normal radio transmit guards. Reboot if necessary after verified
codeplug write; use the radio's TeamTrack > Join channel team option.
No broader claim of full live web CPS parity: current deployed web source
may include additional features not captured by the archived firmware tree.


RC1.2: RadioFoundry-style firmware flasher for DM32. Select COM port,
Flash firmware, then normal upgrade or verified-stock bootloader recovery.
Normal upgrade uses the upstream RAM stub to CRC-check backups of program
flash, stock data/calibration, and HandiHam codeplug, then writes only
changed application sectors, keeping the bootloader and AMBE codec.
The bootloader path requires the user's verified original stock firmware
for codec reconstruction; it erases the application and codec slot, then
writes the new application and rebuilt codec. It requires a preexisting
backup; it does NOT perform stock-codeplug migration. Neither route writes
stock calibration or data flash. Both refuse unsuitable images and verify
the board and codec after reboot; known HandiHam versions must match.
Use a charged battery and do not unplug. If flashing fails after write
begins, follow the bootloader recovery route and retain the backups.
The DM32 transport and protected-range decisions passed simulation/host
tests, not physical flashing with this new Windows application.
The original upstream F4-stub test has one unrelated environment failure
because the packaged source is outside a git tree. F4 is not used by DM32.

Original caduceus radio logo is embedded at 10 icon sizes from 16 to 256
pixels, used in the EXE resource, Windows shortcut and application icon.

RC2 paging:
Select Background Paging and choose one frequency and 512, 1200 or 2400.
Bank 1/2/3 toggles independently enable the corresponding 20 entries.
Paging RICs contains 60 rows with fixed slot/bank, Enabled, RIC, Label,
Sound, Repeat. Labels are optional and up to 15 printable ASCII chars.
A tone-only page will show its label in the radio inbox. Normal text pages
retain their original text. Monitor all bypasses the RIC selection.
A dedicated POCSAG channel can set Use RIC banks=Yes, otherwise its
existing local RIC list remains. No new restricted receive frequency
or RIC is preprogrammed. The previous ten slots migrate to Bank 1.
The shared 4 KB KV sector needs roughly 1.2 KB for the expanded bank
record and may be full in heavily configured radios. Writes refuse
overflow and expanded records on non-RC2 firmware. Use RC2 CPS to edit,
not an older or unaudited web editor.
Host and interoperability tests passed; Windows GUI/physical RF/target
C-SKY compile and flash remain unverified. The Ubuntu build package is
separate. No firmware BIN is bundled.

RC2.1 CPS-only update: existing RC2 firmware supports independent DMR and
P25 source IDs. Radio tab: enter the radio's assigned decimal P25 Unit ID
(1–16777214) independently from the DMR ID (1–16776415). Blank or zero
P25 ID explicitly falls back to DMR, as the firmware already does.
The existing 0x0A02 P25 mode settings record is written little-endian;
other fields/tail bytes and unrelated codeplug keys are preserved.
Channels tab: DMR/P25 subscriber ID override (blank/0 uses default;
P25 trunking may use system-specific ID before the radio-wide ID).
Restart the radio after writing to clear any RAM-only session override.
No new firmware necessary. RC2 paging banks/flash/etc unchanged.
Only enter your own assigned/authorized IDs. Test on an authorized
amateur channel; physical RF and Windows GUI remain unverified.

RC2.4 — OFFLINE PROGRAMMING AND RECORD MANAGEMENT
- Native tab order: Radio, Channels, Zones, Contacts, RX Groups, DTMF,
  APRS, paging, TeamTrack, SelCall and talkgroup banks.
- Select records with Ctrl/Shift or row headers. The Edit menu also has
  Ctrl+Insert, Ctrl+D, Ctrl+Delete, Alt+Up/Down, Ctrl+Shift+R, Ctrl+Z/Y,
  Ctrl+B. Delete is structural only when not editing a text cell.
- The record action bar adds edit-details, insert, duplicate, delete,
  move, renumber, undo/redo, bulk-edit and find-next. Undo covers committed
  structural changes; an uncommitted cell-edit batch is undone together.
  Fixed tables retain their physical slots; references to protected
  fallback or unknown records must be reassigned before deletion.
- Offline BIN write: read and back up the destination first, merge
  programming records, retain destination callsign, global DMR/P25 IDs,
  boot text and unrelated device bytes. Per-channel overrides are part of
  source programming. Confirm before writing, then reread and verify.
- Unknown firmware build IDs are still refused. A device advertising
  e0cece6c is not confirmed to be RC2. Upgrade with the verified DM32
  RC2 image before writing RC2-only data.
- New DTMF contacts, radio hang and ARS/IP/tone settings, channel TOT,
  scan skips, VOX, squelch and selected flags. P25 NAC marker handling fixed.
- This is not full web CPS parity. See WEB-PARITY.md in the source ZIP.
  Native Windows GUI/physical cable/RF testing not performed here.

RC2.4 conversion-editor revision:
- Select a channel, then Edit details or Ctrl+Enter. Five keyboard-accessible
  pages expose all 39 currently decoded channel columns, without horizontal
  scrolling. Radio settings have their own identity and settings pages.
- RX and TX CTCSS/DCS are independent editable pickers with all firmware
  standard tones and normal/inverted DCS values, plus custom text.
- P25 RX/TX NAC are hexadecimal; RX F7E is allowed, TX F7E/F7F and RX F7F
  are rejected. Conventional P25 squelch is independently editable.
- The Digital page separates the decimal subscriber ID from the destination
  contact. Contact dropdown shows contact slot, name, type and ID; receive
  group, talkgroup bank and APRS selectors show named records.
- Source-derived values in the converted codeplug are not hardcoded into CPS.
  The IDs, tones, frequencies, RX-only flags and contacts can be changed,
  cleared or saved to a new BIN. The existing firmware protections remain.
- Offline conversion regression: independent editing and byte-identical
  unchanged round-trip verified with a private fixture not distributed.
  Windows GUI and physical-radio tests not performed.
- All existing editor fields are displayed; this does not implement the
  remaining full web-editor parity items (such as trunked system records,
  system entries, complete advanced mode parameters and encryption keyring).

RC2.4 zone and RX group editor:
- Like the web editor, the table now displays ordered named memberships,
  not raw numeric slot strings. Underlying slot numbers are stored unchanged.
- Select a zone or RX group, press Ctrl+Enter or click Edit members, or
  double-click its row. Filter available items, use extended multi-selection,
  Add selected, Remove selected, Move up, Move down and Save members.
  Ctrl or Shift selects multiple items; Alt+A/R/U/D controls the actions.
- Existing missing references appear with their slot; unsupported extended
  P25 group records remain protected. Standard receive group choices are
  Group contacts, as in the web editor. Limits follow codeplug geometry:
  16 or 80 for zones; 32 for receive groups.
- New zone/group records open the member editor. Cancelling removes the
  unfinished new row. Save BIN or Write radio commits the staged changes.
- Actual conversion membership tests verify add/remove/reorder, unchanged
  other records, refused invalid references, and binary round trip.
- Windows GUI execution and physical radio testing remain outstanding.

RC2.5 — STARTUP PERSONALIZATION
On the Radio tab choose Startup image and text (Ctrl+Shift+I).
The editor provides two boot text lines (16 printable characters each), PNG/JPEG/BMP
import, automatic aspect-fit conversion to the DM32 128 x 128 16-color format,
a 64 x 64 fallback, quantized preview and Restore logo / text.
The firmware displays the custom image instead of the default logo and text.
Apply stages changes; Save BIN or Write radio commits them. The existing
read/backup/write/verify flow also includes the documented color image region on
RC2. Unrelated settings and unknown image formats are preserved. Offline import
asks whether to copy startup personalization or retain the destination.
