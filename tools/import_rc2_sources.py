#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jason M. Valley (HandiHam)
"""Seed the development tree from the checksummed, already published RC2 source packages."""
import argparse
import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
import zipfile

FW = "HandiHam-DM32-RC2-FastScan-PagerPriority-Source.zip"
FW_ROOT = "HandiHam-DM32-RC2-FastScan"
FW_SHA = "0a2e3a6fc8bc0976c141988a896f7b9d4e70317442ba59deca97b185b1211e64"
CPS = "HandiHam-CPS-RC2.4-Source.zip"
CPS_SHA = "bc365d2ca80a81950fef9e94da1b5901412b75cbb292284180f516e47e15c06b"


def extract_checked(path, dest, expected, prefix=None):
    if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
        raise SystemExit(f"Checksum mismatch: {path.name}")
    seen = set()
    with zipfile.ZipFile(path) as archive:
        for entry in archive.infolist():
            raw = PurePosixPath(entry.filename)
            if raw.is_absolute() or ".." in raw.parts or not raw.parts:
                raise SystemExit(f"Unsafe archive entry: {entry.filename}")
            if stat.S_ISLNK(entry.external_attr >> 16):
                raise SystemExit(f"Symlink prohibited: {entry.filename}")
            if prefix and raw.parts[0] != prefix:
                raise SystemExit(f"Unexpected firmware root: {entry.filename}")
            rel = raw.parts[1:] if prefix else raw.parts
            if not rel:
                continue
            if any(p in (".git", "__pycache__") for p in rel):
                raise SystemExit(f"Unexpected generated or Git metadata: {entry.filename}")
            out = dest.joinpath(*rel)
            if out in seen:
                raise SystemExit(f"Duplicate archive entry: {entry.filename}")
            seen.add(out)
            if entry.is_dir():
                out.mkdir(parents=True, exist_ok=True)
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(entry) as src, out.open("xb") as target:
                shutil.copyfileobj(src, target)
            executable = bool((entry.external_attr >> 16) & 0o111)
            # The archived source lost executable bits on many Unix scripts.
            # Restore shebang-marked firmware entry points, not arbitrary data.
            if prefix and not executable:
                with out.open("rb") as script:
                    executable = script.read(2) == b"#!"
            if prefix is None and rel == ("Build-RC2.4.sh",):
                executable = True
            out.chmod(0o755 if executable else 0o644)


def fix_web_feature_registry(source):
    """Correct the website registry reader for the existing RC2 makefile's appended switches."""
    p = source / "site/rfoundrysite/repo.py"
    text = p.read_text(encoding="utf-8")
    old = '\treturn m.group(1).replace("\\\\\\n", " ").split()'
    new = '\t# HandiHam extends the initial list with literal FEATURES += declarations.\n\tnames = m.group(1).replace("\\\\\\n", " ").split()\n\tfor extra in re.finditer(r"^FEATURES\\s*\\+=\\s*(.*)$", text, re.M):\n\t\tnames.extend(extra.group(1).split())\n\treturn list(dict.fromkeys(names))'
    if text.count(old) != 1:
        raise SystemExit("Unexpected web feature parser; refusing to modify it")
    p.write_text(text.replace(old, new, 1), encoding="utf-8")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--repo", type=Path, default=Path(__file__).resolve().parents[1])
    args = cli.parse_args()
    root = args.repo.resolve()
    dev = root / "development"
    firmware = dev / "firmware"
    cps = dev / "cps"
    if firmware.exists() and cps.exists():
        for file in (firmware / "Source/Makefile", cps / "Build-RC2.4.sh"):
            if not file.is_file():
                raise SystemExit(f"Incomplete existing tree: {file}")
        print("Development tree already exists. No files changed.")
        return
    if firmware.exists() or cps.exists():
        raise SystemExit("One development tree already exists. Refusing to overwrite or merge.")
    dev.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".rc2-seed-", dir=dev) as work:
        stage = Path(work)
        fw_zip = stage / FW
        with fw_zip.open("xb") as target:
            for part in ("001", "002"):
                with (root / "releases/dm32-rc2-fastscan" / (FW + "." + part)).open("rb") as src:
                    shutil.copyfileobj(src, target)
        f = stage / "firmware"
        c = stage / "cps"
        extract_checked(fw_zip, f, FW_SHA, FW_ROOT)
        fix_web_feature_registry(f / "Source")
        extract_checked(root / "releases/cps-rc2.4" / CPS, c, CPS_SHA)
        if not (f / "Source/Makefile").is_file() or not (c / "Build-RC2.4.sh").is_file():
            raise SystemExit("Missing expected build entry points")
        # Both archives are fully checked before either public tree is installed.
        os.rename(f, firmware)
        os.rename(c, cps)
    print("Imported development/firmware and development/cps; web flasher source is firmware/Source/site.")


if __name__ == "__main__":
    main()
