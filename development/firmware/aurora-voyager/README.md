<!-- SPDX-License-Identifier: MIT -->
<!-- Copyright (c) 2027 Jason M. Valley (HandiHam) -->
# Aurora-to-Voyager port (development)
This port starts from the user-confirmed RC2P-PagerScan application. It uses the
same compiler as the RC2P CI run and stops unless the complete baseline SHA-256
matches the original. It applies Voyager's display, paging-storage and
three-priority scan changes only after that gate. The complete Aurora RF,
modem, PCM, AMBE and PTT source paths remain unchanged; the earlier encoder
restart is not included.

The new Voyager CPS Beta27 is required. The port advertises the compatible
HHV-B16/RC2W protocol identity, not a new codeplug layout. The filename and
SHA-256 distinguish this development candidate from previous firmware.
The native Aurora transmit screen and timing are retained. Extra pager and
profile work is deferred during RF activity. The rest of Voyager's existing
features and keys are retained. No bootloader, codec, calibration, or radio
write is produced by this build. No automatic publication or release.

A successful build and host suite do not prove on-air audio. Do not deploy in
a service or emergency role without physical qualification; restore the
original RC2P image if the radio fails a bench check.
