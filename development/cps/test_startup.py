# SPDX-License-Identifier: MIT
import sys, pathlib, tempfile, struct, zlib
sys.path.insert(0,str(pathlib.Path(__file__).parent/'payload/app'))
import cps_native as c
import startup_image as s
import cps_client as cps
from rfoundry import protect, boards
b=c.blank(); d={0x1234:b'untouched'}
c.kvwrite(b,d)
b[s.END:s.END+20]=b'Z'*20
base=bytes(b)
rgba=bytes([255,0,0,255])*8192+bytes([0,255,0,255])*8192
out=s.edit(b,'set',rgba)
assert bytes(b)==base
state,d1=c.kvread(out)
assert state=='valid' and d1[0x1234]==b'untouched' and len(d1[s.KEY])==1024
status,gray,color=s.decode(out,d1)
assert status.startswith('Color') and len(color)==8224
assert out[s.START:s.START+4]==b'RFB1'
assert struct.unpack_from('<II',out,s.START+4)==(zlib.crc32(gray),zlib.crc32(color))
assert out[s.END:s.END+20]==b'Z'*20
assert c.replacement(out,c.view(out))==out
assert all(out[i]==b[i] for i in range(len(b)) if not(c.KV<=i<c.KV+4096 or s.START<=i<s.END))
jobs=cps.plan_write(out,[s.REGION,cps.SETTINGS_AREA],b)
assert {j[0] for j in jobs}=={0xb,0xc,0xd,0xe}
for sector,_,_ in jobs:
    protect.check(boards.get('dm32'),'data',0x700000+sector*4096,0x700000+(sector+1)*4096)
assert cps.apply_plan(bytearray(b),out,jobs)==out
with tempfile.TemporaryDirectory() as t:
    p=pathlib.Path(t)/'preview.bmp';assert s.preview(out,p).startswith('Color')
    assert p.read_bytes()[:2]==b'BM'
    bad=bytearray(out);bad[s.START+8]^=1
    assert s.preview(bad,p).startswith('Grayscale')
    reset=s.edit(out,'reset')
    assert s.preview(reset,p).startswith('Default') and not p.exists()
    assert s.KEY not in c.kvread(reset)[1] and reset[s.START:s.END]==s.ERASED
    assert reset[s.END:s.END+20]==b'Z'*20
    assert c.kvread(reset)[1]=={0x1234:b'untouched'}
    c.putname(out,0x7540,16,'N1EMS',True)
    dest=c.blank();c.kvwrite(dest,{0x1234:b'destination'})
    merged=s.copy_startup(dest,out)
    assert c.kvread(merged)[1][0x1234]==b'destination'
    assert c.view(merged)['Radio'][0]['Boot line 1']=='N1EMS'
    assert s.decode(merged,c.kvread(merged)[1])[2]==color
    bad=bytearray(out);bad[s.START:s.START+4]=b'NEXT'
    try:s.edit(bad,'set',rgba)
    except ValueError:pass
    else:raise AssertionError('unknown record overwritten')
print('Startup image: palette, CRC, preview, legacy fallback, reset, preservation, merge and protected transfer plan passed.')
