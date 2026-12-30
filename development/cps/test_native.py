import copy,sys,pathlib,tempfile
sys.path.insert(0,str(pathlib.Path(__file__).parent/'payload'/'app'))
import cps_native as c
def row(n,name,mode,rx,**extra):
    return {'Slot':str(n),'Name':name,'Mode':mode,'RX MHz':rx,'TX MHz':rx,'RX only':'Yes',**extra}
def reject(b,m,word):
    try:c.replacement(b,m)
    except ValueError as e:assert word.lower() in str(e).lower(),e
    else:raise AssertionError('Expected refusal: '+word)
b=c.blank()
assert c.replacement(b,c.view(b))==b
m=c.view(b)
m['Radio'][0].update({'Callsign':'TEST','DMR ID':'1234567'})
m['Contacts']=[{'Slot':'1','Name':'Test group','Type':'Group','ID':'91','TS override':'0'}]
m['Channels']=[row(1,'FM','FM','146.520',**{'RX tone':'100.0','TX tone':'D023N'}),row(2,'Pager','POCSAG','154.430',RIC='123456',Baud='2400',**{'Monitor all':'Yes'}),row(3,'DMR','DMR','446.075',CC='1',TS='2',Contact='1',Bank='1'),row(4,'P25','P25','446.100',**{'RX code':'293','TX code':'293'}),row(5,'NXDN','NXDN','446.200',**{'RX code':'1','TX code':'2','NXDN rate':'4800'}),row(6,'YSF','YSF','446.300',**{'RX code':'0','TX code':'5'}),row(7,'DSTAR','D-STAR','446.400',URCALL='CQCQCQ')]
m['Zones']=[{'Slot':'1','Name':'Test','Channel slots':'1,2,3,4,5,6,7'}]
m['RX Groups']=[{'Slot':'1','Name':'Test','Contact slots':'1'}]
m['Talkgroup Banks']=[{'Slot':'1','Name':'Local','Members':'G:91:Worldwide'}]
m['Background Paging'][0]['Baud']='512'
m['APRS']=[{'Slot':'1','Name':'APRS','SSID':'9','TX MHz':'144.390','Path 1':'WIDE1-1','Path 2':'WIDE2-1','Latitude':'36.85','Longitude':'-76.3','Fixed position':'Yes','300 baud':'No','QSY':'No','Silent':'No','Ambiguity':'0','Symbol table':'/','Symbol':'>','Comment':'Test'}]
b=c.replacement(b,m)
v=c.view(b)
assert len(v['Channels'])==7 and v['Background Paging'][0]['Baud']=='512'
assert c.scalar(c.kvread(b)[1],0x22,0)==512
assert v['Channels'][1]['Baud']=='2400' and v['Channels'][2]['Bank']=='1'
assert v['Channels'][4]['NXDN rate']=='4800' and v['Channels'][6]['URCALL']=='CQCQCQ'
assert v['APRS'][0]['Path 1']=='WIDE1-1'
assert c.replacement(b,v)==b
# Unknown KV key, disabled edits to newer area, changed row only.
state,kv=c.kvread(b);kv[0x2fe0]=b'unknown-data';c.kvwrite(b,kv)
v=c.view(b);v['Background Paging'][0]['Baud']='1200'
o=c.replacement(b,v);assert c.kvread(o)[1][0x2fe0]==b'unknown-data';assert o[:c.KV]==b[:c.KV] and o[c.KV+4096:]==b[c.KV+4096:]
# All three rates, RC1-only dedicated 512, legacy background 512.
for baud,flags in [('512',0x21),('1200',0x01),('2400',0x03)]:
    trial=copy.deepcopy(v);trial['Channels'][1]['Baud']=baud
    x=c.replacement(b,trial);assert c.view(x)['Channels'][1]['Baud']==baud
    assert c.params(c.kvread(x)[1][0x401])[4]==flags
    assert c.view(x)['Channels'][1]['Monitor all']=='Yes'
    c.validate_target(x,'RC1')
    if baud=='512':
        for version in ('R15','R16'):
            try:c.validate_target(x,version)
            except ValueError as e:assert 'upgrade to RC1' in str(e)
            else:raise AssertionError('legacy write permitted')
    else:
        for version in ('R15','R16'):c.validate_target(x,version)
# Long tag preserves repeat/gain and multiple-RIC bytes.
x=bytearray(b);_,d=c.kvread(x);tag=bytearray(d[0x401]);tag[9]=0x1f;tag.extend(bytes(range(46)));d[0x401]=tag;c.kvwrite(x,d)
w=c.view(x);w['Channels'][1]['Baud']='512';y=c.replacement(x,w);p=c.params(c.kvread(y)[1][0x401])
assert len(p)==51 and p[4]==0x3d and p[5:]==bytes(range(46))
c.validate_target(y,'RC1')
_,d=c.kvread(y);tag=bytearray(d[0x401]);tag[9]|=2;d[0x401]=tag;c.kvwrite(y,d)
try:c.validate_target(y,'RC1')
except ValueError as e:assert 'invalid' in str(e)
else:raise AssertionError('conflicting flags accepted')
for g,version in [('HHPAGER15-dirty','R15'),('HHMSG16-dirty','R16'),('HHRC1-dirty','RC1')]:
    assert c.firmware_version({'radio_type':6,'git':g,'model':'MD-UV380'})==version
try:c.firmware_version({'radio_type':6,'git':'stock'})
except ValueError:pass
else:raise AssertionError('unknown firmware accepted')
bad=copy.deepcopy(v);bad['Channels'][1]['Baud']='1000';reject(b,bad,'POCSAG baud')
bad=copy.deepcopy(v);bad['Channels'][0]['Slot']='2';reject(b,bad,'Duplicate')
bad=copy.deepcopy(v);bad['Channels'].pop(0);reject(b,bad,'Deleting')
bad=copy.deepcopy(v);bad['Talkgroup Banks'][0]['Members']='G:91:Test;'*65;reject(b,bad,'Duplicate bank')
newer=bytearray(b);newer[c.KV+4]=2;vv=c.view(newer);vv['Background Paging'][0]['Baud']='512';reject(newer,vv,'newer')
# Validate protected layout and plan: changed data only.
assert c.cps.rfoundryboards.get('dm32').id=='dm32'
jobs=c.cps.plan_write(o,c.cps.REGIONS['radio'],b)
assert jobs==[(0xe,0xe000,0xf000)],jobs
print('PASS: R15/R16/RC1 identity; all three rates, long and short dedicated 512 tag, legacy write guard, invalid flag refusal, 512 background baud key, dedicated baud validation, modes, contacts/zones/groups/banks/APRS, opaque KV retention, no-op byte equality, duplicate/deletion/newer-setting refusal, protected DM32 delta planning.')
if len(sys.argv)>1:pathlib.Path(sys.argv[1]).write_bytes(b)
