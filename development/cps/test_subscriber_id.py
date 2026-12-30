import pathlib,sys,copy,subprocess,tempfile
sys.path.insert(0,str(pathlib.Path(__file__).parent/'payload'/'app'))
import cps_native as c
def reject(b, model):
    try:c.replacement(b,model)
    except ValueError:return
    raise AssertionError('invalid ID was accepted')
base=c.blank();m=c.view(base)
assert c.replacement(base,m)==base
m['Radio'][0].update({'Callsign':'TEST','DMR ID':'1234567','P25 Unit ID':'7654321'})
for n,mode in [(1,'DMR'),(2,'P25'),(3,'FM')]:
    m['Channels'].append({'Slot':str(n),'Name':mode,'Mode':mode,'RX MHz':'446.100','TX MHz':'446.100','RX only':'Yes'})
b=c.replacement(base,m);v=c.view(b)
assert v['Radio'][0]['DMR ID']=='1234567' and v['Radio'][0]['P25 Unit ID']=='7654321'
assert c.kvread(b)[1][c.P25_ID_KEY]==bytes.fromhex('b1cb7400')
assert b[0xe8:0xec]==bytes.fromhex('01234567')
assert c.replacement(b,v)==b
for f in ('16777215','-1','abc'):
    x=copy.deepcopy(v);x['Radio'][0]['P25 Unit ID']=f;reject(b,x)
x=copy.deepcopy(v);x['Radio'][0]['DMR ID']='2345678';y=c.replacement(b,x)
assert c.view(y)['Radio'][0]['P25 Unit ID']=='7654321'
assert y[c.KV:c.KV+4096]==b[c.KV:c.KV+4096]
x=copy.deepcopy(v);x['Radio'][0]['P25 Unit ID']='8765432';y=c.replacement(b,x)
assert c.view(y)['Radio'][0]['DMR ID']=='1234567'
assert y[:c.KV]==b[:c.KV] and y[c.KV+4096:]==b[c.KV+4096:]
_,d=c.kvread(b);d[c.P25_ID_KEY]+=b'opaque';d[0x2ffe]=b'unrelated';c.kvwrite(b,d)
x=c.view(b);x['Radio'][0]['P25 Unit ID']='8765432';y=c.replacement(b,x)
assert c.kvread(y)[1][c.P25_ID_KEY][4:]==b'opaque'
x=c.view(y);x['Radio'][0]['P25 Unit ID']='';z=c.replacement(y,x)
assert c.kvread(z)[1][c.P25_ID_KEY]==bytes(4)+b'opaque'
assert c.kvread(z)[1][0x2ffe]==b'unrelated'
assert c.view(z)['Radio'][0]['P25 Unit ID']==''
x=c.view(b);x['Channels'][0]['Subscriber ID override']='1111111';x['Channels'][1]['Subscriber ID override']='2222222'
y=c.replacement(b,x);w=c.view(y)
for n,val in [(1,1111111),(2,2222222)]:
    a=c.addr(n);assert y[a+0x26]&128 and int.from_bytes(y[a+0x27:a+0x2a],'big')==val
    assert w['Channels'][n-1]['Subscriber ID override']==str(val)
assert c.replacement(y,w)==y
w['Channels'][1]['Subscriber ID override']='';z=c.replacement(y,w)
assert not z[c.addr(2)+0x26]&128 and c.view(z)['Channels'][1]['Subscriber ID override']==''
for i,val in [(0,'16776416'),(1,'16777215'),(2,'123')]:
    bad=c.view(y);bad['Channels'][i]['Subscriber ID override']=val;reject(y,bad)
for ver in ['R15','R16','RC1','RC2']:c.validate_target(y,ver)
if len(sys.argv)>1:
    # actual P25 C decoder reads the same bytes emitted by this CPS.
    with tempfile.TemporaryDirectory() as t:
        raw=pathlib.Path(t)/'p25.bin';raw.write_bytes(c.kvread(y)[1][c.P25_ID_KEY])
        exe=pathlib.Path(t)/'p25id'
        core=pathlib.Path(sys.argv[1]).resolve()/'core'
        subprocess.run(['cc','-std=c99','-DCONFIG_P25=1','-DCONFIG_DMR=1','-ffunction-sections','-fdata-sections','-Wl,--gc-sections','-I'+str(core),'-I'+str(core.parent/'hal'),'-I'+str(core.parent/'drivers'),str(pathlib.Path(__file__).parent/'test_subscriber_id_fw.c'),str(core/'p25/p25_codeplug.c'),'-o',str(exe)],check=True)
        subprocess.run([str(exe),str(raw)],check=True)
print('PASS: independent global P25/DMR identities; fallback; reserved ID rejection; mode record opaque tail; channel overrides and clear; unrelated byte preservation; all supported firmware target gates.')
