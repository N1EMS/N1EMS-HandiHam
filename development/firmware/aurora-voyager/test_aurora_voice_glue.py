#!/usr/bin/env python3
"""Run stock Aurora AMBE glue tests with explicit host-only dependencies.
No stock codec is linked: fake codec in donor test exactly as intended.
"""
from pathlib import Path
import subprocess,sys,tempfile
STUB = r'''
#include <stdint.h>
#include "debuglink/hh_audio.h"
#include "radio/mic_gain.h"
/* The host test has no PC audio session. The real radio hook passes microphone
 * samples unchanged in precisely this state. Default trim is unity. */
const int16_t *hh_audio_mic(const int16_t *mic) { return mic; }
void hh_audio_rx(const int16_t *spk) { (void)spk; }
uint16_t radio_tx_trim_factor_q8(void) { return 256; }
'''
def run(root):
    root=root.resolve()
    core=root/'core'
    tests=root/'tests/host'
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp)
        (tmp/'stub.c').write_text(STUB)
        common=['cc','-std=gnu99','-Wall','-Wextra','-Wno-unused-parameter','-g',
                '-I'+str(core),'-I'+str(root/'drivers'),'-I'+str(root/'hal'),
                '-I'+str(tests/'out/gen'),'-D__attribute__(x)=',
                str(tmp/'stub.c'),str(core/'dmr/ambe/ambeVoice.c'),
                str(core/'dmr/ambe/ambeFec.c'),str(core/'radio/sigtone.c'),
                str(core/'radio/beep.c')]
        for name,flags,extra,test in [
            ('voice',[],[],'ambeVoiceTest.c'),
            ('capture',['-DCONFIG_VOICE_CAPTURE=1'],[],'ambeVoiceTest.c'),
            ('rxtrim',['-DCONFIG_DIGITAL_RX_TRIM=1'],[str(core/'radio/digital_rx_trim.c')],'ambeVoiceTest.c'),
            ('nxdn',['-DCONFIG_NXDN=1'],[],'ambeNxdnPlayoutTest.c')]:
            cmd=[arg for arg in common if not (name=='nxdn' and arg==str(tmp/'stub.c'))]+flags+extra+[str(tests/test),'-o',str(tmp/name)]
            subprocess.run(cmd,check=True)
            subprocess.run([str(tmp/name)],check=True)
if __name__=='__main__':run(Path(sys.argv[1]))
