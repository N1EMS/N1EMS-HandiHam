# HandiHam CPS RC2.2: actual web-source parity audit

Reference: RC2 firmware tree, `site/static/js/editor/app.js`, `views.js`,
`modesview.js`, `grid.js`, `csvpart.js`, `qdmrpart.js`, `contactspart.js`,
`site/static/js/codeplug/records.js`, and `docs/dev/codeplug-editor.md`.
Native UI: PowerShell 5.1 Windows Forms, Python codec and serial backend.
No HTML/browser engine is used.

| Web feature | Native RC2.2 status |
|---|---|
| Radio callsign/DMR, P25 ID, boot text | Present; IDs separate |
| Radio hang times, ARS/IP gateway, audio alerts settings | Implemented |
| Startup image/color | Not exposed |
| Radio-wide per-mode settings and keyring | Partial; not exposed in full |
| Channels, Zones, Contacts, RX lists, DTMF, APRS | Native tables + record details; DTMF newly implemented |
| VFO editor | Not exposed; live VFO A preserved |
| Conventional modes and parameters | Partial; many mode-specific parameters retained but not editable |
| Full trunked systems and entries editor | Not exposed; existing opaque tagged records retained |
| HandiHam TG banks | Present |
| 512/1200/2400 POCSAG, RIC banks, labels, sound, all-call | Present on supported firmware |
| 2-tone / 5-tone / all-call and TeamTrack | Present |
| Table add/delete/duplication/movement/renumber | Implemented for supported records; protected/unknown records refused |
| Multi-select, keyboard, context menu, find, bulk edit | Implemented; native keyboard and screen reader yet to test |
| Undo/redo | Record operations; uncommitted grid edit batch undone together |
| Search/filter/sort UX identical to web | Partial: find-next and physical slot ordering |
| Full validation Problems tab | Not exposed; validation at operations/save/write |
| CSV / qdmr YAML import/export, stock converters | Not exposed |
| DMR ID database and RadioID tools | Not exposed |
| Radio programming | Live read/write + offline read/merge/back up |
| Firmware flash | Existing codec-preserving DM32 workflow retained |
| Complete visual/function parity | NOT achieved; this is a corrective build |

The offline regression suite validates codeplug bytes and reference cleanup,
not the Windows UI or the operation of a physical radio. Do not represent
RC2.2 as a finished feature-for-feature copy.

## RC2.3 scope
The 39 current native channel fields are now accessible through sections in
the record-details dialog; actual Tait conversion fields and conventional
P25 squelch are editable. Named contact and list pickers and full standard
CTCSS/DCS choices use the source format. This remains a targeted improvement,
not a new trunked-system editor or complete advanced mode/keyring parity.

## RC2.4 scope
Zones and conventional RX group lists use the web editor's member-selection
workflow: named dual lists, filter, multi-select, add/remove, ordered move,
save/cancel, and named table display. Native Windows form, independent
of the web serial/flasher UI. Full advanced systems parity is not claimed.
