#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2027 Jason M. Valley (HandiHam)
# Aurora first. Compile the original donor with the same CI toolchain and
# verify its actual image before applying any presentation/storage features.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
donor="${AURORA_SOURCE:-$here/../Source}"
dest="${OUT_DIR:-/mnt/c/Users/dbvin/Downloads}"
mode="${1:-}"
[[ $# -le 1 && ( -z "$mode" || "$mode" == --host-only ) ]]
test -f "$donor/boards/dm32/memory.ld"
mkdir -p "$dest"
dest="$(cd "$dest" && pwd)"
work="$(mktemp -d "${BUILD_ROOT:-/tmp}/aurora-voyager.XXXXXX")"
echo "Build directory: $work"
mkdir -p "$work/baseline" "$work/port"
# Do not copy hardware dumps or separately installed codecs/artifacts.
(cd "$donor" && tar --exclude='./build' --exclude='./.git' --exclude='./codecs' --exclude='./dist' -cf - .) | (cd "$work/baseline" && tar -xf -)
(cd "$work/baseline" && tar -cf - .) | (cd "$work/port" && tar -xf -)
expected=86214f698865ebe377845be0ada18830c60026037752a8712776794f416bd5e2
off="AIR_RAW BACKLIGHT_TEST CW DIAG DMR_REPLAY HOTSPOT_M17 HOTSPOT_SPLIT LANG_DEFAULT_ES LANG_DEFAULT_FR LANG_DEFAULT_IT LANG_DEFAULT_ZH LANG_FR LANG_IT LANG_ZH M17 M17_HIFI_DEC MONITOR_SCAN NET_APRSIS NET_HTTP NET_HTTP_GZIP NET_RIGCTL NET_USRP NET_WEBCTL RX_EXT_ON SATELLITE_TLE SFR SFR_CWID SFR_DUALPATH_RX SNMP UI_KAWAII USB_SERIAL_REQUEST VIBRATE VOICE_CAPTURE ZONE_SHARE"
args=()
for f in $off; do args+=("CONFIG_$f=n"); done
if [[ "$mode" != --host-only ]]; then
  if [[ -z "${CROSS:-}" ]]; then
    if [[ -x "$HOME/toolchains/csky-elf/bin/csky-elf-gcc" ]]; then CROSS="$HOME/toolchains/csky-elf/bin/csky-elf-"
    elif command -v csky-elf-gcc >/dev/null; then CROSS=csky-elf-
    else echo 'STOP: use the original CI compiler, not a different local toolchain.'; exit 2; fi
  fi
  [[ "$("${CROSS}gcc" -dumpmachine)" == csky-elf && "$("${CROSS}gcc" -dumpfullversion -dumpversion)" == 14.2.0 ]]
  "${CROSS}gcc" --version
  "${CROSS}ld" --version | head -1
  libc="$("${CROSS}gcc" -mcpu=ck803s -print-file-name=libc.a)"
  test -f "$libc"
  sha256sum "$libc" | tee "$dest/newlib.sha256"
  export TZ=UTC SOURCE_DATE_EPOCH=1798637656
  common=(BOARD=dm32 CROSS="$CROSS" BUILD=build/verified RELEASE= TCP_CONNS=2 CONFIG_FM=y CONFIG_MDC1200=y CONFIG_APRS_IGATE=y CONFIG_DSTAR=y CONFIG_APRS=y CONFIG_APRS_AFSK=y CONFIG_APRS_DMR=y CONFIG_APRS_RX=y CONFIG_DMR_SMS=y "${args[@]}")
  cd "$work/baseline"
  baseline=("${common[@]}" RFOUNDRY_VERSION=HHRC2P-dirty RFOUNDRY_GIT_TIME=1798637619)
  make -s "${baseline[@]}" print-config > "$dest/baseline-config.txt"
  diff -u <(sort "$here/engine-config.txt") <(sort "$dest/baseline-config.txt")
  make -j"${JOBS:-4}" "${baseline[@]}" build/verified/rfoundry_dm32.bin stack-check
  bin=build/verified/rfoundry_dm32.bin
  # Only cps_openfw.c uses __TIME__; compensate for compile timestamp uncertainty.
  # Every candidate must match ALL bytes of the user's working image.
  for t in 1798637655 1798637657 1798637658 1798637654 1798637659 1798637653 1798637660 1798637652; do
    [[ "$(sha256sum "$bin" | cut -d' ' -f1)" != "$expected" ]] || break
    export SOURCE_DATE_EPOCH="$t"
    rm -f build/verified/core/cps/cps_openfw.o
    make -j"${JOBS:-4}" "${baseline[@]}" "$bin"
  done
  sha256sum "$bin" | tee "$dest/baseline-rebuilt.sha256"
  [[ "$(sha256sum "$bin" | cut -d' ' -f1)" == "$expected" ]] || {
    echo 'STOP: the known-good Aurora image was not reproduced byte-for-byte. No port exported.'
    exit 2
  }
  echo 'PASS: exact working Aurora binary reproduced.'
  cp "$bin" "$dest/HandiHam-DM32-RC2-FastScan.bin"
  (cd "$dest" && sha256sum HandiHam-DM32-RC2-FastScan.bin > HandiHam-DM32-RC2-FastScan.sha256)
fi
cd "$work/port"
patch --batch --forward -p1 < "$here/voyager-port.patch"
patch --batch --forward -p1 < "$here/host-fixtures.patch"
python3 "$here/test_audio_route.py" "$work/baseline" "$work/port" "$dest/aurora-engine-source.json"
python3 "$here/test_display_route.py" "$work/port"
python3 "$here/test_display_activation.py" "$work/port"
python3 "$here/test_scan_priority.py" "$work/port"
python3 "$here/test_scan_host.py" "$work/port"
python3 "$here/test_aurora_voice_glue.py" "$work/port"
make -C tests/host -j"${JOBS:-4}" run-call run-rxchain hrc7000CodecSlotTest run-pocsag-embedded-timing run-scan-pager-scheduler run-radio-scan-pager run-pocsag-rc1 run-pocsag-dual run-pocsag-banks
(cd tests/host && ./hrc7000CodecSlotTest)
[[ "$mode" != --host-only ]] || { echo 'PASS: source and host checks. No radio image built.'; exit 0; }
# HHV-B16 is solely the Beta27 CPS-compatible RC2W identity. It is not the
# previous failed encoder-restart build; the complete radio/codec implementation
# is unchanged Aurora. A distinct filename and SHA identify this port.
port=("${common[@]}" RFOUNDRY_VERSION=HHV-B16 RFOUNDRY_GIT_TIME=1798819200)
make -s "${port[@]}" print-config > "$dest/port-config.txt"
diff -u <(sort "$dest/baseline-config.txt") <(sort "$dest/port-config.txt")
make -j"${JOBS:-4}" "${port[@]}" build/verified/rfoundry_dm32.bin stack-check
"${CROSS}size" -A build/verified/rfoundry_dm32.elf | tee "$dest/port-sections.txt"
name=HandiHam-Aurora-RC2P-Voyager-CPS27-DEV.bin
python3 - build/verified/rfoundry_dm32.bin "$dest" "$name" <<'PY'
from pathlib import Path
import hashlib,sys,re,json
src,dest,name=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
raw=src.read_bytes()
assert raw[:8]==bytes.fromhex('80c02070151000c0')
assert 4096<=len(raw)<=901120
assert set(re.findall(rb'\bHHV-[A-Za-z0-9]+\x00',raw))=={b'HHV-B16\0'}
assert b'DM-32UV\0' in raw
sha=hashlib.sha256(raw).hexdigest()
p=dest/name
p.write_bytes(raw)
p.with_suffix('.sha256').write_text(sha+'  '+name+'\n')
assert hashlib.sha256(p.read_bytes()).hexdigest()==sha
(dest/'aurora-voyager-port.json').write_text(json.dumps({'sha256':sha,'bytes':len(raw),'cps':'Voyager Beta27 RC2W','baseline_sha256':'86214f698865ebe377845be0ada18830c60026037752a8712776794f416bd5e2','status':'development; RF not verified','codec_included':False,'bootloader_included':False},indent=2)+'\n')
print('Port:',p,sha)
PY
