#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jason M. Valley (HandiHam changes)
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -n "${1:-}" && "$1" != "--test-only" ]]; then
  root="$(cd "$1" && pwd)"; shift
fi
if [[ "$#" -gt 1 || ( "$#" -eq 1 && "$1" != "--test-only" ) ]]; then
  echo "Usage: bash $0 [extracted-source-root] [--test-only]" >&2; exit 2
fi
[[ -f "$root/Source/tests/host/scanPagerSchedulerTest.c" ]] || {
  echo "The extracted RC2 FastScan Source/ folder is required." >&2; exit 2; }
cd "$root/Source"
test_targets=(run-pocsag-embedded-timing run-scan-pager-scheduler run-radio-scan-pager run-pocsag-rc1 run-pocsag-dual run-pocsag-banks)
if [[ "${1:-}" == "--test-only" ]]; then
  make -C tests/host "${test_targets[@]}"
  echo "Host tests passed; no target image built or flashed."
  exit 0
fi
if [[ -z "${CROSS:-}" ]]; then
  if [[ -x "$HOME/toolchains/csky-elf/bin/csky-elf-gcc" ]]; then
    CROSS="$HOME/toolchains/csky-elf/bin/csky-elf-"
  else
    CROSS=csky-elf-
  fi
fi
for tool in gcc objcopy objdump size; do
  if ! command -v "${CROSS}${tool}" >/dev/null; then
    printf 'Missing %s. Install the existing RadioFoundry C-SKY toolchain or specify CROSS=/path/to/csky-elf-\n' "${CROSS}${tool}" >&2
    printf 'The included Source/tools/build-csky-toolchain.sh builds that toolchain on Ubuntu (requires downloads and dependencies).\n' >&2
    exit 2
  fi
done
[[ "$("${CROSS}gcc" -dumpmachine)" == csky-elf ]] || { echo "Wrong compiler target" >&2; exit 2; }
libc=$("${CROSS}gcc" -mcpu=ck803s -print-file-name=libc.a)
[[ -f "$libc" ]] || { echo "C-SKY newlib not installed" >&2; exit 2; }
if [[ -n "${OUT_DIR:-}" ]]; then out="$OUT_DIR"
elif [[ -d /mnt/c/Users/Public && -w /mnt/c/Users/Public ]]; then out=/mnt/c/Users/Public
else out="$root/Output"; fi
mkdir -p "$out"
out=$(cd "$out" && pwd)
log="$out/HandiHam-DM32-RC2-FastScan-build.log"
# Unique build path prevents stale objects from becoming a release image.
build="build/dm32-rc2-fastscan-$(date +%Y%m%d-%H%M%S)-$$"
off="AIR_RAW BACKLIGHT_TEST CW DIAG DMR_REPLAY HOTSPOT_M17 HOTSPOT_SPLIT LANG_DEFAULT_ES LANG_DEFAULT_FR LANG_DEFAULT_IT LANG_DEFAULT_ZH LANG_FR LANG_IT LANG_ZH M17 M17_HIFI_DEC MONITOR_SCAN NET_APRSIS NET_HTTP NET_HTTP_GZIP NET_RIGCTL NET_USRP NET_WEBCTL RX_EXT_ON SATELLITE_TLE SFR SFR_CWID SFR_DUALPATH_RX SNMP UI_KAWAII USB_SERIAL_REQUEST VIBRATE VOICE_CAPTURE ZONE_SHARE"
args=()
for f in $off; do args+=("CONFIG_$f=n"); done
{
  "${CROSS}gcc" --version
  make -C tests/host "${test_targets[@]}"
  make -j"${JOBS:-8}" BOARD=dm32 BUILD="$build" CROSS="$CROSS" TCP_CONNS=2 RFOUNDRY_VERSION=HHRC2P-dirty CONFIG_FM=y CONFIG_MDC1200=y CONFIG_APRS_IGATE=y CONFIG_DSTAR=y CONFIG_APRS=y CONFIG_APRS_AFSK=y CONFIG_APRS_DMR=y CONFIG_APRS_RX=y CONFIG_DMR_SMS=y "${args[@]}" all stack-check
  python3 - "$build/rfoundry_dm32.bin" "$out" <<'PY'
import pathlib,sys,hashlib
src=pathlib.Path(sys.argv[1])
data=src.read_bytes()
if not (0<len(data)<=901120 and data[:8]==bytes.fromhex("80c02070151000c0") and b"HHRC2P-dirty" in data):
    raise SystemExit("Unexpected application header, length or version. No FastScan image exported.")
out=pathlib.Path(sys.argv[2])/"HandiHam-DM32-RC2-FastScan.bin"
tmp=out.with_suffix(".tmp")
tmp.write_bytes(data);tmp.replace(out)
print(f"Exported {out}, {len(data)} bytes")
digest=hashlib.sha256(data).hexdigest()
out.with_suffix(".sha256").write_text(f"{digest}  {out.name}\n")
print("SHA256:",digest)
PY
} 2>&1 | tee "$log"
echo "Build and stack-check completed. Flash only with the existing DM32 codec-preserving flasher."
echo "Build log: $log"
