import sys,pathlib,tempfile,copy,json
from unittest.mock import patch
sys.path.insert(0,str(pathlib.Path(__file__).parent/'payload'/'app'/'rfoundry'))
sys.path.insert(0,str(pathlib.Path(__file__).parent/'payload'/'app'))
import firmware_native as f
from rfoundry import manifest
from pathlib import Path
def refuse(fn,word):
    try:fn()
    except Exception as e:assert word.lower() in str(e).lower(),e
    else:raise AssertionError(word)
# Synthetic test bytes only; never delivered as a firmware image.
raw=bytes.fromhex('80c02070151000c0')+b'DM-32UV\x00RadioFoundry\x00HHRC1-dirty\x00'+bytes(range(256))*20
with tempfile.TemporaryDirectory() as t:
    root=Path(t);app=root/'test.bin';app.write_bytes(raw)
    img,info=f.prepare(app,'upgrade');assert img==raw and info['git']=='HHRC1-dirty' and info['digest']==f.digest(raw)
    assert f.confirmed(app,'upgrade','',info['digest'],'')[0]==raw
    refuse(lambda:f.confirmed(app,'upgrade','','bad',''),'changed')
    app.with_suffix('.sha256').write_text('00  test.bin');refuse(lambda:f.prepare(app,'upgrade'),'checksum');app.with_suffix('.sha256').unlink()
    app.write_bytes(raw.replace(b'DM-32UV',b'DM-1701'));refuse(lambda:f.prepare(app,'upgrade'),'identity')
    app.write_bytes(raw+b'X'*f.LIMIT);refuse(lambda:f.prepare(app,'upgrade'),'codec boundary')
    app.write_bytes(raw)
    m=manifest.generate(f.BOARD,raw,'test','HHRC1-dirty');app.with_suffix('.json').write_text(json.dumps(m))
    assert f.prepare(app,'upgrade')[0]==raw
    m['image']['sha256']='bad';app.with_suffix('.json').write_text(json.dumps(m));refuse(lambda:f.prepare(app,'upgrade'),'sha-256');app.with_suffix('.json').unlink()
    refuse(lambda:f.prepare(app,'bootloader'),'stock')
    stock=root/'stock.bin';stock.write_bytes(b'invalid');refuse(lambda:f.prepare(app,'bootloader',stock),'unsupported stock')
    # Plan test for verified-stock recovery without real proprietary bytes.
    slot=b'DDRC'+bytes(128)
    with patch.object(f.sf,'slot_from_file',return_value=(slot,'synthetic fixture')):
        merged,plan=f.prepare(app,'bootloader',stock)
        assert merged[:len(raw)]==raw and merged[f.LIMIT:]==slot and plan['stock_digest']==f.digest(stock.read_bytes())
        refuse(lambda:f.confirmed(app,'bootloader',stock,plan['digest'],'bad'),'changed')
    # Mock physical transport only, testing wrapper ordering and fail-closed guards.
    p={'board':'DM-32UV','git':'HHRC1-dirty','codec':'dm32-049'}
    class Port:
        def close(self):events.append('close')
    class Radio:
        profile={'id':1}
        def __init__(self,*a,**kw):pass
        def rfoundry_enter(self,board):assert board=='dm32';events.append('enter')
        def dump(self,out,mem,lo,hi,progress=None):
            events.append('backup:'+mem)
            if fail and mem=='q128':raise IOError('read failure')
            out.write(bytes(hi-lo))
        def write_image(self,raw,progress=None):
            assert len([e for e in events if e.startswith('backup:')])==3
            assert len(raw)<=f.LIMIT;events.append('write');return 2,3
        def reset_chip(self):events.append('reset')
    def run(name):
        d=root/name;d.mkdir();f.upgrade('COM5',raw,info,d,lambda m:None);return d
    events=[];fail=False
    with patch.object(f.sf,'probe',return_value=p),patch.object(f.sf,'stub_offered',return_value=True),patch.object(f.sf,'open_port',return_value=Port()),patch.object(f.stubtool,'Radio',Radio),patch.object(f.sf,'wait_for_rfoundry',return_value=p):
        d=run('ok');assert events==['enter','backup:progmem','backup:q128','backup:q128','write','reset','close']
        assert len(json.loads((d/'backup-manifest.json').read_text())['files'])==3
        fail=True;events=[]
        refuse(lambda:run('fail'),'read failure');assert 'write' not in events and 'reset' in events
    with patch.object(f.sf,'probe',return_value={'board':'DM-1701'}):refuse(lambda:run('wrong'),'not identified')
    with patch.object(f.sf,'probe',return_value=dict(p,codec='absent')):refuse(lambda:run('absent'),'not reported usable')
    with patch.object(f.sf,'probe',return_value=p),patch.object(f.sf,'stub_offered',return_value=False):refuse(lambda:run('no-stub'),'does not offer')
    with patch.object(f.sf,'wait_for_rfoundry',return_value=dict(p,git='wrong')):refuse(lambda:f.verify_after('COM5',info,print),'version mismatch')
print('PASS: firmware header/board/size/hash/manifest, local stock source validation, codec-slot and bootloader boundaries, backup-before-write, abort-on-backup-failure, wrong-radio refusal, codec and version verification.')
