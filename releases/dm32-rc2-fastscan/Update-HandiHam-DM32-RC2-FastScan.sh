#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jason M. Valley (HandiHam changes)
# Extract a verified source release to a NEW WSL/Linux directory and build.
# No existing source/codeplug is overwritten, and no radio is flashed.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
archive="$here/HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip"
if [[ -n "${1:-}" && "$1" != "--test-only" ]]; then archive="$1"; shift; fi
if [[ "$#" -gt 1 || ( "$#" -eq 1 && "$1" != "--test-only" ) ]]; then
  echo "Usage: bash $0 [source-zip] [--test-only]" >&2; exit 2
fi
# Published source is split only to accommodate the upload connection's size limit.
# Existing local ZIPs are used without downloading anything.
if [[ ! -f "$archive" && "$archive" == "$here/HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip" ]]; then
  tmp=$(mktemp -d)
  trap 'rm -rf -- "$tmp"' EXIT
  for part in 001 002; do
    if [[ -f "$archive.$part" ]]; then
      cp -- "$archive.$part" "$tmp/$part"
    else
      curl -fL --retry 2 -o "$tmp/$part" "https://raw.githubusercontent.com/N1EMS/N1EMS-HandiHam/main/releases/dm32-rc2-fastscan/HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip.$part"
    fi
  done
  cat "$tmp/001" "$tmp/002" > "$tmp/source.zip"
  printf '%s  %s\n' '0a2e3a6fc8bc0976c141988a896f7b9d4e70317442ba59deca97b185b1211e64' "$tmp/source.zip" | sha256sum -c -
  cp -- "$tmp/source.zip" "$archive"
fi
[[ -f "$archive" ]] || { echo "Source ZIP not found: $archive" >&2; exit 2; }
home="${DEST_DIR:-$HOME/HandiHam-builds}"
mkdir -p "$home"
dest="$(mktemp -d "$home/RC2-FastScan.XXXXXX")"
python3 - "$archive" "$dest" <<'PY_EXTRACT'
import hashlib, pathlib, stat, sys, zipfile
src=pathlib.Path(sys.argv[1]); dest=pathlib.Path(sys.argv[2])
if hashlib.sha256(src.read_bytes()).hexdigest()!="0a2e3a6fc8bc0976c141988a896f7b9d4e70317442ba59deca97b185b1211e64":
    raise SystemExit("Source ZIP checksum mismatch. No files extracted.")
with zipfile.ZipFile(src) as z:
    for info in z.infolist():
        path=pathlib.PurePosixPath(info.filename)
        mode=info.external_attr>>16
        if (path.is_absolute() or ".." in path.parts or not path.parts or
            path.parts[0]!="HandiHam-DM32-RC2-FastScan" or stat.S_ISLNK(mode)):
            raise SystemExit("Unsafe archive member; no files extracted.")
    z.extractall(dest)
    for info in z.infolist():
        p=dest.joinpath(*pathlib.PurePosixPath(info.filename).parts)
        if p.is_file():
            p.chmod(0o755 if (info.external_attr>>16)&0o111 else 0o644)
print("Verified and extracted:",dest/"HandiHam-DM32-RC2-FastScan")
PY_EXTRACT
root="$dest/HandiHam-DM32-RC2-FastScan"
bash "$root/Build-HandiHam-DM32-RC2-FastScan.sh" "$@"
echo "Source retained at: $root"
