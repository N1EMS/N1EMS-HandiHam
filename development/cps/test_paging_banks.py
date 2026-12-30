import sys,pathlib,copy
sys.path.insert(0,str(pathlib.Path(__file__).parent/'payload'/'app'))
import cps_native as c
b=c.blank();_,d=c.kvread(b)
d[0x30]=(12345).to_bytes(4,'little');d[0x40]=b'\xc2';d[0x2fed]=b'unrelated'
c.kvwrite(b,d)
v=c.view(b)
assert len(v['Paging RICs'])==60
assert v['Paging RICs'][0]['RIC']=='12345' and v['Paging RICs'][0]['Sound']==c.SOUNDS[2]
assert v['Paging RICs'][0]['Repeat']=='Yes'
assert v['Paging RICs'][19]['Bank']=='1' and v['Paging RICs'][20]['Bank']=='2' and v['Paging RICs'][59]['Bank']=='3'
assert c.replacement(b,v)==b
for i,r in enumerate(v['Paging RICs']):
    r.update(Enabled='Yes',RIC=str(1000+i),Label=f'Station {i+1:02}',Sound=c.SOUNDS[i%10],Repeat='Yes')
v['Background Paging'][0]['Bank 2']='No'
v['Channels']=[{'Slot':'1','Name':'Pager','Mode':'POCSAG','RX MHz':'439.9875','TX MHz':'439.9875','RX only':'Yes','RIC':'1000','Baud':'512','Use RIC banks':'Yes'}]
x=c.replacement(b,v);w=c.view(x)
assert w['Paging RICs']==v['Paging RICs']
assert w['Background Paging'][0]['Bank 2']=='No'
assert w['Channels'][0]['Use RIC banks']=='Yes'
assert c.replacement(x,w)==x
state,d=c.kvread(x);assert d[0x2fed]==b'unrelated' and d[c.PAGER_KEY][1]==5
assert c.params(d[0x400])[4]==0x60
c.validate_target(x,'RC2')
for ver in ['R15','R16','RC1']:
    try:c.validate_target(x,ver)
    except ValueError as e:assert 'RC2' in str(e)
    else:raise AssertionError('Old firmware accepted')
assert c.firmware_version({'radio_type':6,'git':'HHRC2-dirty'})=='RC2'
for label in ['x'*16,'é','\n']:
    bad=copy.deepcopy(w);bad['Paging RICs'][59]['Label']=label
    try:c.replacement(x,bad)
    except ValueError as e:assert 'label' in str(e).lower()
    else:raise AssertionError('Invalid label accepted')
if len(sys.argv)>1:pathlib.Path(sys.argv[1]).write_bytes(d[c.PAGER_KEY])
# Broken record is preserved and write cannot take place.
d[c.PAGER_KEY]=bytes([2])+d[c.PAGER_KEY][1:];c.kvwrite(x,d)
z=c.view(x);assert not z['_pagereditable'];assert c.replacement(x,z)==x
try:c.validate_target(x,'RC2')
except ValueError:pass
else:raise AssertionError('Invalid record accepted')
print('PASS: legacy RIC / alert migration, 60 slots, bank mask, labels, dedicated bank sharing, RC2 gate, strict labels, unsupported record preservation, unrelated bytes, no-op equality.')

# RC2P independent CAP-keyed per-function format record.
b=c.blank();v=c.view(b)
v['Paging RICs'][0].update(Enabled='Yes',RIC='13001',**{'Format F0':'Alphanumeric','Format F1':'Numeric','Format F2':'Tone only'})
x=c.replacement(b,v);w=c.view(x)
assert w['Paging RICs']==v['Paging RICs']
assert c.kvread(x)[1][c.PAGER_FORMAT_KEY]==bytes([1,0xc9,0x32,0,0x39])
assert c.replacement(x,w)==x
assert c.firmware_version({'radio_type':6,'git':'HHRC2P-dirty'})=='RC2P'
c.validate_target(x,'RC2P')
try:c.validate_target(x,'RC2')
except ValueError as e:assert 'RC2P' in str(e)
else:raise AssertionError('Old RC2 accepted format overrides')
for k in c.PAGER_FORMAT_FIELDS:w['Paging RICs'][0][k]=c.PAGER_FORMATS[0]
y=c.replacement(x,w);assert c.PAGER_FORMAT_KEY not in c.kvread(y)[1]
c.validate_target(y,'RC2')
print('PASS: CAP 13001 per-function format round-trip, legacy firmware write refusal and reset to default.')
