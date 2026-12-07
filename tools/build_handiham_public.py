#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the fixed HandiHam public-safety profile from the historical parent."""
import argparse
import os
import sys
from pathlib import Path
from build_current import ROOT, PATCH_DIR, prepare, run, out

HH_PATCHES = (
    'dm32-pocsag.patch', 'dm32-pocsag-stage5.patch',
    'dm32-pocsag-stage6.patch', 'dm32-pocsag-stage7.patch',
    'dm32-hh-memory.patch', 'dm32-hh-voice.patch', 'dm32-hh-voice-fix.patch',
    'dm32-hh-accessibility.patch', 'dm32-hh-voice-v07.patch',
    'dm32-hh-pocsag-channel.patch', 'dm32-hh-pocsag-2400.patch',
    'dm32-hh-display.patch', 'dm32-hh-dmr-display-restore.patch',
    'dm32-hh-v08.patch', 'dm32-hh-v081.patch', 'dm32-hh-v0901.patch',
)

def prepare_handiham(tree):
    # The parent source must be reconstructed in its historical patch order.
    # Only the fixed profile below is compiled; excluded modes never enable.
    prepare(tree, True)
    for patch in HH_PATCHES:
        run('git', 'apply', '--binary', PATCH_DIR / patch, cwd=tree)
    for version in ('v0905', 'v0906', 'v0910', 'v0911', 'v0935'):
        run(sys.executable, ROOT / 'tools' / version / 'firmware.py', tree, cwd=ROOT)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, default=ROOT/'build/handiham-public')
    parser.add_argument('--cross', default=str(ROOT/'toolchain/bin/csky-elf-'))
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    tree = args.tree.resolve()
    prepare_handiham(tree)
    run(sys.executable, ROOT/'tools/v0935/test_voice.py', tree, cwd=ROOT)
    version = out('git', 'rev-parse', '--short=8', 'HEAD', cwd=ROOT)
    git_time = out('git', 'log', '-1', '--format=%ct', 'HEAD', cwd=ROOT)
    flags = dict(M17='n', HOTSPOT_M17='n', MDC1200='y', DSTAR='y',
                 DMR_REPLAY='n', SFR='n', SFR_DUALPATH_RX='n', SFR_CWID='n',
                 HOTSPOT_SPLIT='n', HOTSPOT='y', MONITOR_SCAN='n', CW='n',
                 SATELLITE_TLE='n', NET_HTTP='n', UI_KAWAII='n', APRS_IGATE='n')
    # Only known, optional features may be customized. Core HandiHam changes stay enabled.
    for feature in ('DSTAR', 'MDC1200', 'HOTSPOT'):
        value = os.environ.get('HH_CONFIG_' + feature, flags[feature])
        if value not in ('y', 'n'):
            parser.error('HH_CONFIG_' + feature + ' must be y or n')
        flags[feature] = value
    run('make', '-j%d' % args.jobs, 'BOARD=dm32', 'CROSS='+args.cross,
        'GITVERSION='+version, 'GITDIRTY=', 'RFOUNDRY_GIT_TIME='+git_time,
        'RFOUNDRY_PRESET=custom', *(f'CONFIG_{k}={v}' for k,v in flags.items()),
        'all', 'stack-check', cwd=tree)

if __name__ == '__main__':
    main()
