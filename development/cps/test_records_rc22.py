"""RC2.2 regression tests. Synthetic offline data only."""
from pathlib import Path
import sys,copy
sys.path.insert(0,str(Path(__file__).parent/'payload'/'app'))
import cps_native as c,record_manager as r
def refuse(fn,word):
    try:fn()
    except ValueError as e:assert word.lower() in str(e).lower(),str(e)
    else:raise AssertionError('expected refusal: '+word)
b=c.blank();m=c.view(b)
m['Radio'][0].update(Callsign='SRC',**{'DMR ID':'1001','P25 Unit ID':'2001','Group hang':'7','Call end tone':'Yes'})
m['Contacts']=[{'Slot':'2','Name':'Two','ID':'2','Type':'Group','TS override':'0'},{'Slot':'5','Name':'Five','ID':'5','Type':'Group','TS override':'0'}]
m['RX Groups']=[{'Slot':'3','Name':'Group','Contact slots':'2,5'}]
m['Channels']=[{'Slot':'2','Name':'Two','Mode':'DMR','RX MHz':'446.075','TX MHz':'446.075','RX only':'No','Contact':'2','RX list':'3','Zone scan skip':'Yes','Timeout seconds':'30'},{'Slot':'5','Name':'Five','Mode':'P25','RX MHz':'146.52','TX MHz':'146.52','RX only':'Yes','RX code':'316','TX code':'316'},{'Slot':'8','Name':'Eight','Mode':'FM','RX MHz':'146.52','TX MHz':'146.52','RX only':'Yes'}]
m['Zones']=[{'Slot':'1','Name':'Home','Channel slots':'2,5,8'}]
m['DTMF Contacts']=[{'Slot':'2','Name':'DTMF','Code':'12AB*#'}]
m['Paging RICs'][0].update(Enabled='Yes',RIC='8001',Label='All Call')
m['Paging RICs'][1].update(Enabled='Yes',RIC='8002',Label='Stand Down')
m['Paging RICs'][20].update(Enabled='Yes',RIC='12001',Label='All Call')
b=c.replacement(b,m);v=c.view(b)
assert c.replacement(b,v)==b
assert v['Channels'][1]['RX code']=='316'
assert v['Channels'][0]['Zone scan skip']=='Yes' and v['Channels'][0]['Timeout seconds']=='30'
assert v['Radio'][0]['Group hang']=='7' and v['Radio'][0]['Call end tone']=='Yes'
assert v['DTMF Contacts'][0]['Code']=='12AB*#'
q=r.manage(b,'Channels','delete',[2,5]);w=c.view(q)
assert [x['Slot'] for x in w['Channels']]==['8']
assert w['Zones'][0]['Channel slots']=='8'
assert c.replacement(q,w)==q
q=r.manage(b,'Contacts','delete',[2]);w=c.view(q)
assert w['Channels'][0]['Contact']=='0' and w['Channels'][0]['RX only']=='Yes'
assert w['RX Groups'][0]['Contact slots']=='5'
q=r.manage(b,'Channels','down',[2]);w=c.view(q)
assert [x['Name'] for x in w['Channels']]==['Five','Two','Eight']
assert w['Zones'][0]['Channel slots']=='5,2,8'
q=r.manage(b,'Channels','renumber',[]);w=c.view(q)
assert [x['Slot'] for x in w['Channels']]==['1','2','3'] and w['Zones'][0]['Channel slots']=='1,2,3'
q=r.manage(b,'Contacts','duplicate',[2,5]);assert len(c.view(q)['Contacts'])==4
q=r.manage(b,'DTMF Contacts','duplicate',[2]);assert len(c.view(q)['DTMF Contacts'])==2
q=r.manage(b,'Paging RICs','delete',[1,21]);w=c.view(q)
assert w['Paging RICs'][0]['Enabled']=='No' and w['Paging RICs'][20]['Enabled']=='No' and w['Paging RICs'][1]['Label']=='Stand Down'
q=r.manage(b,'Paging RICs','down',[1]);assert c.view(q)['Paging RICs'][1]['RIC']=='8001'
q=r.manage(b,'DTMF Contacts','delete',[2]);assert not c.view(q)['DTMF Contacts']
q=r.manage(b,'RX Groups','delete',[3]);assert c.view(q)['Channels'][0]['RX list']=='0' and c.view(q)['Channels'][0]['RX only']=='Yes'
live=c.blank();m=c.view(live);m['Radio'][0].update(Callsign='DEST',**{'DMR ID':'777','P25 Unit ID':'888','Boot line 1':'DEST TEXT'});live=c.replacement(live,m)
state,d=c.kvread(live);d[0x3200]=b'opaque';c.kvwrite(live,d);live[0x500]=0x5a
q=r.import_codeplug(live,b,'RC2');w=c.view(q)
assert w['Radio'][0]['Callsign']=='DEST' and w['Radio'][0]['DMR ID']=='777' and w['Radio'][0]['P25 Unit ID']=='888'
assert w['Radio'][0]['Boot line 1']=='DEST TEXT' and q[0x500]==0x5a and c.kvread(q)[1][0x3200]==b'opaque'
for sec in ('Channels','Contacts','Zones','RX Groups','DTMF Contacts','Paging RICs'):assert w[sec]==v[sec]
refuse(lambda:r.import_codeplug(live,b,'RC1'),'RC2')
refuse(lambda:c.firmware_version({'radio_type':6,'git':'e0cece6c','build':'20261214231126'}),'not a recognized')
assert c.firmware_version({'radio_type':6,'git':'HHRC2-dirty'})=='RC2'
print('PASS: DTMF/general/channel additions, NAC hex 316, no-op, multi-delete, references, TX inhibit, duplicate/reorder/renumber, fixed paging banks, offline import identity/opaque preservation, legacy firmware refusal.')
