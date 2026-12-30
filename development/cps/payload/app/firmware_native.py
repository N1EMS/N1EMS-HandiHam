# SPDX-License-Identifier: MIT
# HandiHam DM32 native firmware workflow; uses unmodified RadioFoundry flash protocols.
import argparse,hashlib,json,os,pathlib,re,sys,zlib
from rfoundry import boards,manifest,serialflash as sf
import stubtool,serial_loader,hrc7000_codec
BOARD=boards.get('dm32')
START=BOARD.app_base
LIMIT=sf.slot_offset(BOARD)
SECTOR=4096

def digest(b):return hashlib.sha256(b).hexdigest()
def file_digest(path):return digest(pathlib.Path(path).read_bytes())
def checked_image(path):
    p=pathlib.Path(path)
    if p.stat().st_size>LIMIT:raise ValueError('Raw application exceeds DM32 codec boundary. Use a codec-less DM32 application BIN.')
    raw=p.read_bytes()
    if len(raw)<4096 or len(raw)>LIMIT or len(set(raw[:64]))<2:raise ValueError('Invalid or oversized DM32 application')
    if not any(n.encode()+b'\0' in raw for n in BOARD.debuglink_names):
        raise ValueError('DM32 application board identity not found; refusing')
    why=stubtool.image_board_check(raw,'dm32')
    if why:raise ValueError(why)
    man=p.with_suffix('.json')
    if man.exists():
        m=manifest.load(man);manifest.verify(m,raw,'dm32')
        if m.get('codec',{}).get('included'):raise ValueError('Use the codec-less application image, not a merged image')
    elif raw[:8]!=bytes.fromhex('80c02070151000c0'):
        raise ValueError('Unrecognized application header: supply its verified RadioFoundry DM32 JSON manifest next to the BIN')
    sha=p.with_suffix('.sha256')
    h=digest(raw)
    if sha.exists():
        value=sha.read_text(encoding='utf-8-sig').strip().split()
        if not value or value[0].lower()!=h:raise ValueError('Application SHA256 checksum mismatch')
    # Known HandiHam build ID if present; no assertion of unknown version after a reboot.
    hits=set(re.findall(rb'\bHH(?:RC[0-9]+|MSG[0-9]+|PAGER[0-9]+)-dirty\b',raw))
    git=next(iter(hits)).decode() if len(hits)==1 else ''
    return raw,h,git

def prepare(path,route,stock=None):
    raw,h,git=checked_image(path)
    if route=='upgrade':
        return raw,{'route':route,'digest':h,'git':git,'size':len(raw),'stock_digest':'','summary': '\n'.join(sf.describe(BOARD,sf.STUB,raw,'keep'))}
    if route!='bootloader' or not stock:raise ValueError('Bootloader install requires your original verified DM32 stock firmware file')
    stockpath=pathlib.Path(stock)
    if stockpath.stat().st_size>BOARD.stub['progmem']+4096:raise ValueError('Stock firmware file too large')
    original=stockpath.read_bytes()
    slot,profile=sf.slot_from_file(BOARD,raw,original)
    merged=sf.contiguous(BOARD,raw,slot)
    serial_loader.check_image(merged,serial_loader.MODELS['dm32'])
    return merged,{'route':route,'digest':h,'git':git,'size':len(raw),'stock_digest':digest(original),'summary':'\n'.join(sf.describe(BOARD,sf.BOOTLOADER,merged,'merge'))+'\nVerified source: '+profile}
def confirmed(path,route,stock,sha,stocksha):
    raw,info=prepare(path,route,stock)
    if info['digest']!=sha or info['stock_digest']!=stocksha:raise ValueError('Selected file changed since confirmation. Plan again.')
    return raw,info
def log_to(path):
    def log(m):
        line=str(m);print(line,flush=True)
        with open(path,'a',encoding='utf-8') as f:f.write(line+'\n')
    return log
def board_on_port(port,log):
    p=sf.probe(port,log)
    if not p:raise ValueError('No running RadioFoundry radio found; turn on normally or choose bootloader recovery')
    b=boards.from_debuglink_name(p.get('board') or '')
    if not b or b.id!='dm32':raise ValueError('Connected radio is not identified as a DM32. Nothing written.')
    return p
def verify_after(port,info,log):
    p=sf.wait_for_rfoundry(port,wait_s=30)
    if not p:raise ValueError('Transfer finished, but radio restart/version did not respond. Verify the radio before use.')
    b=boards.from_debuglink_name(p.get('board') or '')
    if not b or b.id!='dm32':raise ValueError('Post-flash board identity mismatch')
    if info['git'] and p.get('git')!=info['git']:raise ValueError('Post-flash version mismatch: '+str(p.get('git')))
    if not BOARD.codec_present(p.get('codec')):raise ValueError('Radio restarted but did not report a working codec: '+str(p.get('codec')))
    log('Radio restarted: '+str(p.get('git'))+' | Codec: '+str(p.get('codec')))
def backup_dump(r,directory,name,mem,lo,hi,log):
    temp=directory/(name+'.partial');p=directory/name
    log('Backing up '+name+' (CRC checked)')
    with temp.open('xb') as f:r.dump(f,mem,lo,hi,progress=lambda done,total:log(f'Backup {name}: {done-lo}/{total-lo} bytes'))
    if temp.stat().st_size!=hi-lo:raise ValueError('Backup length mismatch; nothing written')
    temp.replace(p);return {'file':name,'size':hi-lo,'sha256':file_digest(p)}
def upgrade(port,raw,info,directory,log):
    p=board_on_port(port,log)
    if not BOARD.codec_present(p.get('codec')):raise ValueError('Existing codec is not reported usable. Do not use preserve-codec upgrade; use verified-stock recovery.')
    if not sf.stub_offered(port):raise ValueError('Running firmware does not offer RadioFoundry RAM stub. Use verified-stock bootloader recovery.')
    serial=sf.open_port(port);radio=stubtool.Radio(serial,log=log)
    entered=False;write_started=False
    try:
        radio.rfoundry_enter(board='dm32');entered=True
        if not radio.profile or radio.profile.get('id')!=BOARD.stub['id']:raise ValueError('Stub board not confirmed')
        backups=[]
        backups.append(backup_dump(radio,directory,'program-flash.bin','progmem',0,BOARD.stub['progmem'],log))
        backups.append(backup_dump(radio,directory,'stock-data-calibration.bin','q128',0,BOARD.stub['calibration']['area'],log))
        backups.append(backup_dump(radio,directory,'handiham-codeplug-area.bin','q128',0x700000,0x820000,log))
        (directory/'backup-manifest.json').write_text(json.dumps({'board':'dm32','git':p.get('git'),'files':backups},indent=2))
        log('All backups verified. Writing only application sectors, preserving codec and bootloader.')
        write_started=True
        n,same=radio.write_image(raw,progress=lambda done,total:log(f'Application sectors: {done}/{total}'))
        log(f'{n} sectors written, {same} unchanged; CRC verification complete.')
        radio.reset_chip()
    except BaseException:
        if entered and not write_started:
            try:radio.reset_chip()
            except Exception:pass
        raise
    finally:serial.close()
    verify_after(port,info,log)
def bootloader(port,raw,info,directory,log):
    log('Bootloader mode: prior codeplug/calibration backup must already exist. Original stock codec verified; entire application area will be erased.')
    sf.flash_bootloader(port,raw,BOARD,log=log,progress=lambda done,total:log(f'Firmware blocks: {done}/{total}'),wait_s=120,name='HandiHam-DM32.bin')
    verify_after(port,info,log)
def main(argv):
    a=argparse.ArgumentParser()
    a.add_argument('command',choices=['plan','flash'])
    a.add_argument('route',choices=['upgrade','bootloader'])
    a.add_argument('image');a.add_argument('--stock',default='')
    a.add_argument('--port',default='');a.add_argument('--sha',default='');a.add_argument('--stocksha',default='')
    a.add_argument('--backup',default='');a.add_argument('--log',default='')
    x=a.parse_args(argv)
    if x.command=='plan':
        _,info=prepare(x.image,x.route,x.stock);print(json.dumps(info));return
    if not re.fullmatch(r'COM\d+',x.port,re.I) or not x.backup or not x.log:raise ValueError('Choose a COM port, backup directory and log')
    raw,info=confirmed(x.image,x.route,x.stock,x.sha,x.stocksha)
    directory=pathlib.Path(x.backup);directory.mkdir(parents=True,exist_ok=False)
    logger=log_to(x.log)
    (directory/'flash-plan.json').write_text(json.dumps(info,indent=2))
    logger('Application SHA256 '+info['digest'])
    if x.route=='upgrade':upgrade(x.port,raw,info,directory,logger)
    else:bootloader(x.port,raw,info,directory,logger)
    logger('Firmware transfer and post-restart verification complete. Read the radio again.')
