#!/usr/bin/env bash
# Run in Ubuntu / WSL, not Windows PowerShell.
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
command -v python3 >/dev/null || { echo 'Install python3 in Ubuntu first.'; exit 1; }
command -v cc >/dev/null || { echo 'Install build-essential in Ubuntu first (sudo apt install build-essential).'; exit 1; }
python3 test_native.py
python3 test_paging_banks.py
python3 test_subscriber_id.py
python3 test_selective.py rc2-radio_sm-reference.c
python3 test_records_rc22.py
python3 test_firmware.py
python3 test_startup.py
python3 pack.py
out="$(cd .. && pwd)/HandiHam-CPS-RC2.6-Setup.exe"
if [[ -n "${OUT_DIR:-}" ]]; then
  mkdir -p -- "$OUT_DIR"
  dest="$OUT_DIR/$(basename "$out")"
  if [[ "$(realpath "$out")" != "$(realpath -m "$dest")" ]]; then
   cp -- "$out" "$dest"
  fi
  out="$dest"
fi
sha256sum "$out"
printf '\nInstaller created: %s\n' "$out"
