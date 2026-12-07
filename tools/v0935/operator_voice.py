"""Build the same everyday-operator vocabulary in every bank, with fixed IDs 0..59."""
from pathlib import Path
import generate_voice as g
# Deliberately prefer the main menu and common navigation over rare diagnostics.
operator = """HOME MENU BACK SELECT UP DOWN LEFT RIGHT QUICK SETTINGS
CONTACTS MESSAGE MESSAGES RECENT RECENTS ZONES CHANNELS TOOLS LAST CALLER
SCAN VOLUME LOCK MONITOR MODE RECEIVE TRANSMIT DUAL WATCH WEATHER NOAA PAGER
READ UNREAD NEW EMPTY DELETE REPLY SAVE CANCEL RADIO SOUND DISPLAY VOICE PROMPTS""".split()
assert len(operator)==45 and len(set(operator))==45
g.words[:]=g.words[:60]+operator
g.spoken[:]=g.spoken[:60]+[{'NOAA':'Noah','READ':'reed'}.get(w,w.lower()) for w in operator]
for name,rate in [('clear',6000),('compact',5000),('minimum',4000)]:
 p=Path(__file__).with_name('voice_'+name+'.inc')
 g.generate(p,rate)
 p.with_suffix('.wav').unlink()
