#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Build the Public Safety profile, export BIN/checksum and prepare a matching local CPS. Never flash."""
from pathlib import Path
import argparse, hashlib, os, re, shutil, subprocess, sys
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--cross',default=os.environ.get('CROSS',str(ROOT/'toolchain/bin/csky-elf-')))
p.add_argument('--jobs',type=int,default=4)
p.add_argument('--out',type=Path,default=ROOT/'dist')
p.add_argument('--tree',type=Path,default=ROOT/'build/handiham-public')
p.add_argument('--site-only',action='store_true',help='Rebuild CPS from an existing prepared source tree')
p.add_argument('--repo-url',default='https://github.com/N1EMS/N1EMS-HandiHam',help='GitHub URL for this fork (website links)')
a=p.parse_args()
tree=a.tree.resolve(); out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
if not a.site_only:
    if not (shutil.which(a.cross+'gcc') or Path(a.cross+'gcc').is_file()):
        p.error('C-SKY compiler missing. Set --cross or install the upstream toolchain.')
    image=tree/'build/dm32/rfoundry_dm32.bin'
    log=out/'build-v0.9.35.log'
    with log.open('w') as f:
        for bank in ('clear','compact','minimum'):
            image.unlink(missing_ok=True)
            env={**os.environ,'HH_VOICE_BANK':bank}
            cmd=[sys.executable,str(ROOT/'tools/build_handiham_public.py'),'--tree',str(tree),'--cross',a.cross,'--jobs',str(a.jobs)]
            f.write(f'Voice bank: {bank}\n');f.flush()
            proc=subprocess.Popen(cmd,cwd=ROOT,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            overflow=False
            for line in proc.stdout:
                print(line,end='',flush=True);f.write(line);f.flush()
                m=re.search(r'FLASH:\s+(\d+)\s+B\s+\d+\s+KB\s+([\d.]+)%',line)
                overflow|=bool(m and (int(m[1])>901120 or float(m[2])>100)) or bool(re.search(r'overflowed by|will not fit in region|firmware.*too large|image.*too large|flash.*overflow',line,re.I))
            status=proc.wait()
            if not status and image.is_file() and 0<image.stat().st_size<=901120:
                break
            if bank=='minimum' or not (overflow or image.is_file() and image.stat().st_size>901120):
                raise SystemExit(f'Build did not pass: {log}')
        else: raise SystemExit('No fitting image')
    target=out/'HandiHam-N1EMS-v0.9.35.bin'
    shutil.copy2(image,target)
    target.with_suffix('.bin.sha256').write_text(hashlib.sha256(target.read_bytes()).hexdigest()+'  '+target.name+'\n')
    print('Firmware:',target)
# Build the original site from source, replace only its CPS JS with matched
# archived/tested editor sources. No stock images, personal codeplugs or captures.
# The pinned upstream site parser originally reads only the FEATURES := line.
# Later parent patches append switches using FEATURES +=; parse both forms.
registry = tree/'site/rfoundrysite/repo.py'
source = registry.read_text()
marker = 'for append in re.finditer(r"^FEATURES'
if marker not in source:
    old = next(line for line in source.splitlines()
               if 'return m.group(1).replace' in line)
    new = old.replace('return ', 'names = ', 1) + '\n' + r'''	for append in re.finditer(r"^FEATURES\s*\+=\s*((?:.*\\\n)*.*)$", text, re.M):
		names.extend(append.group(1).replace("\\\n", " ").split())
	return list(dict.fromkeys(names))'''
    registry.write_text(source.replace(old, new, 1))
site=out/'cps'
cmd=[sys.executable,str(tree/'site/build.py'),'--out',str(site),'--ref','handiham-v0935']
if a.repo_url:cmd.extend(['--repo-url',a.repo_url])
subprocess.run(cmd,cwd=tree,check=True)
shutil.copytree(ROOT/'tools/handiham-cps-overlay',site,dirs_exist_ok=True)
for obsolete in site.rglob('mode_m17.js'):
    obsolete.unlink()
for f in site.rglob('*.html'):
    s=f.read_text()
    t=re.sub(r'(static/js/editor/app\.js)(?:\?v=[\w.-]+)?',r'\1?v=0935-menu',s)
    if s!=t:f.write_text(t)
print('CPS:',site)
print('Serve: python3 -m http.server 8000 --bind 127.0.0.1 --directory '+str(site))
