#!/usr/bin/env python3
"""Fail closed if Voyager modifies any Aurora DMR, audio, or modem source.
No codec bytes are copied or bundled by this verification.
"""
from pathlib import Path
import hashlib,json,re,sys,tempfile,unittest
REQUIRED=('boards/dm32/radio_dm32.c','drivers/modem/hrc7000/hrc7000.c',
          'platform/hrc7000/audio_pcm.c','core/dmr/ambe/ambeVoice.c')
DIRECTORIES=('core/dmr','platform/hrc7000','drivers/modem/hrc7000')
OPTIONAL=('core/audio','drivers/audio','core/voice','core/codec','core/ambe','core/p25','core/nxdn','core/ysf','core/dstar','core/air','drivers/vocoder')
SUFFIXES={'.c','.h','.s','.S','.inc','.mk','.cpp','.hpp'}
def files(root):
    paths=set(REQUIRED)
    for folder in DIRECTORIES:
        if not (root/folder).is_dir():raise ValueError('Missing Aurora audio directory: '+folder)
    for folder in DIRECTORIES+OPTIONAL:
        d=root/folder
        if d.is_dir():paths.update(p.relative_to(root).as_posix() for p in d.rglob('*') if p.is_file() and p.suffix in SUFFIXES)
    # Include board-level audio, GPIO, amp and radio helpers; exclude UI/branding.
    d=root/'boards/dm32'
    paths.update(p.relative_to(root).as_posix() for p in d.rglob('*') if p.is_file() and p.suffix in SUFFIXES)
    for name in ("core/radio/mic_gain.c","core/radio/mic_gain.h","core/radio/mic_gain_pcm.h","core/radio/digital_rx_trim.c","core/ui/ui_svc_radio.c","core/debuglink/hh_audio_impl.h","core/debuglink/hh_audio_codec.h","core/debuglink/hh_audio.h"):
        if (root/name).is_file(): paths.add(name)
    return paths
RADIO='core/radio/radio_sm.c'
TX_FUNCTIONS=('dmr_load_channel','dmr_configure','dmr_begin','dmr_end',
              'dmr_follow','dmr_ptt_down','ptt_down','ptt_release','ptt_up')
def tx_functions(text):
    found={}
    for n in TX_FUNCTIONS:
        # Include the full implementation; ignore forward declarations.
        matches=re.findall(r'^static [^;{}\n]+\b'+re.escape(n)+r'\([^;{}]*\)\s*\n\{.*?^\}',text,re.M|re.S)
        if len(matches)!=1:raise ValueError('Expected one full Aurora function: '+n)
        found[n]=matches[0]
    return found
def verify_radio(donor,work):
    a=tx_functions((donor/RADIO).read_text());b=tx_functions((work/RADIO).read_text())
    if a!=b:raise ValueError('Aurora PTT or DMR TX state-machine function changed: '+str([k for k in a if a[k]!=b[k]]))
    return {k:hashlib.sha256(v.encode()).hexdigest() for k,v in a.items()}
def verify(donor,work):
    a,b=files(donor),files(work)
    if a!=b:raise ValueError('Aurora audio source set changed: '+str(sorted(a^b)))
    hashes={}
    for name in sorted(a):
        x,y=donor/name,work/name
        if not x.is_file() or not y.is_file():raise ValueError('Missing audio source: '+name)
        before=x.read_bytes();after=y.read_bytes()
        if before!=after:raise ValueError('Aurora source changed: '+name)
        if b'hrc7000_voyager_mic_unmute' in after:raise ValueError('Earlier Voyager ADC override present: '+name)
        hashes[name]=hashlib.sha256(before).hexdigest()
    return hashes
class AudioSourceGate(unittest.TestCase):
    def test_guard(self):
        with tempfile.TemporaryDirectory() as temp:
            dirs=[Path(temp)/i for i in ('donor','work')]
            for d in dirs:
                for n in REQUIRED:
                    p=d/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text('/* Aurora */\n')
            self.assertEqual(len(verify(*dirs)),len(REQUIRED))
            (dirs[1]/REQUIRED[0]).write_text('changed')
            with self.assertRaisesRegex(ValueError,'Aurora source changed'):verify(*dirs)
            (dirs[1]/REQUIRED[0]).write_text('/* Aurora */\n')
            (dirs[1]/'core/dmr/new.c').write_text('new')
            with self.assertRaisesRegex(ValueError,'source set changed'):verify(*dirs)
    def test_tx_function_gate(self):
        sample='\n'.join('static void '+n+'(void)\n{\n    return;\n}' for n in TX_FUNCTIONS)
        self.assertEqual(set(tx_functions(sample)),set(TX_FUNCTIONS))
        with self.assertRaises(ValueError):tx_functions(sample.replace('static void dmr_ptt_down','static void lost_ptt_down'))
    def test_no_override(self):
        path=Path(__file__).parent/'patch_voyager10.py'
        self.assertNotIn('hrc7000_voyager_mic_unmute',path.read_text())
if __name__=='__main__':
    if len(sys.argv)!=4:raise SystemExit('usage: test_audio_route.py DONOR WORK REPORT')
    hashes=verify(Path(sys.argv[1]),Path(sys.argv[2]))
    tx=verify_radio(Path(sys.argv[1]),Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps({'source':'local Aurora donor','files':hashes,'tx_functions':tx},indent=2)+'\n')
    print(f'PASS: {len(hashes)} original Aurora board/modem/DMR/audio source files match byte-for-byte.')
