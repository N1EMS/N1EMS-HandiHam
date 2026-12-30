import copy,pathlib,sys,subprocess,tempfile,ctypes
sys.path.insert(0,str(pathlib.Path(__file__).parent/'payload'/'app'))
import cps_native as c
def fail(b,m,msg):
    try:c.replacement(b,m)
    except ValueError as e:assert msg.lower() in str(e).lower(),e
    else:raise AssertionError(msg)
def get(b,n):
    d=c.kvread(b)[1]
    return c.tag(d,n,b[c.addr(n):c.addr(n)+56])
b=c.blank();m=c.view(b)
assert c.replacement(b,m)==b
# Screenshot values: explicit repeat and sound numbering, plus disabled slot.
_,d=c.kvread(b)
for i,(ric,alert) in enumerate([(123458,194),(1063,129),(1080,133),(2097152,0)]):
    d[0x30+i]=ric.to_bytes(4,'little');d[0x40+i]=alert.to_bytes(4,'little')
c.kvwrite(b,d);m=c.view(b)
assert [(r['Sound'],r['Repeat']) for r in m['Paging RICs'][:3]]==[(c.SOUNDS[2],'Yes'),(c.SOUNDS[1],'No'),(c.SOUNDS[5],'No')]
assert m['Paging RICs'][3]['Enabled']=='No' and m['Paging RICs'][3]['RIC']==''
assert c.replacement(b,m)==b
for a in range(10):
    for repeat in ('Default','Yes','No'):
        assert c.alert_view(c.alert_encode(c.SOUNDS[a],repeat))==(c.SOUNDS[a],repeat)
m['Paging RICs'][0].update(Sound=c.SOUNDS[9],Repeat='No')
m['Paging RICs'][3].update(Enabled='Yes',RIC='424242',Sound=c.SOUNDS[0],Repeat='Default')
s=m['Selective Call']
s[0].update(Type='2-tone',**{'Tones Hz':'600.9,788.5','Durations ms':'1000,3000','RX':'Yes','Gate audio':'Yes','Reset':'Timeout','Timeout sec':'30','Sound':c.SOUNDS[2],'Volume %':'60','All-call Hz':'1000.0','All-call sec':'8','All-call sound':c.SOUNDS[9]})
s[1].update(Type='5-tone',**{'Tones Hz':'700,900,1100,1300,1500','Durations ms':'70,70,70,70,70','RX':'Yes','TX':'Yes','Reset':'Carrier drop','Sound':c.SOUNDS[5],'Volume %':'30'})
m['Channels']=[{'Slot':'1','Name':'Two-five','Mode':'SelCall','RX MHz':'146.520','TX MHz':'146.520','RX only':'Yes','SelCall banks':'1,2','SelCall TX bank':'0'},
               {'Slot':'2','Name':'Test FM','Mode':'FM','RX MHz':'146.520','TX MHz':'146.520','RX only':'Yes'}]
x=c.replacement(b,m);d=c.kvread(x)[1]
assert c.scalar(d,0x40,0)==137 and c.scalar(d,0x33,0)==424242
assert len(d[c.SELKEY])==288
assert d[c.SELKEY][:8]==bytes([3,2,5,2,2,2,30,0])
assert d[c.SELKEY][28:32]==bytes([0x10,0x27,8,9])
assert d[c.SELKEY][48:56]==bytes([3,5,3,1,5,1,0,0])
t=get(x,1);assert t[0]==12 and t[4]==2 and c.params(t)==bytes([4,3,0])
assert x[c.addr(1)+0x18]==0 and x[c.addr(1)+0x33]&4
v=c.view(x);assert c.replacement(x,v)==x
# Convert existing FM, transmit still opt-in; base FM remains RX-only if tag stripped.
v['Channels'][1].update(Mode='SelCall',**{'SelCall banks':'2','SelCall TX bank':'2','RX only':'No'})
y=c.replacement(x,v);t=get(y,2)
assert t[4]==3 and c.params(t)==bytes([4,2,2]) and y[c.addr(2)+0x18]==0 and y[c.addr(2)+0x33]&4
assert c.replacement(y,c.view(y))==y
# Modify one bank; preserve opaque 16-byte tail and other bank bytes.
_,d=c.kvread(y);raw=bytearray(d[c.SELKEY]);raw[32:48]=b'1234567890abcdef';d[c.SELKEY]=raw;c.kvwrite(y,d)
v=c.view(y);v['Selective Call'][0]['Sound']=c.SOUNDS[3]
z=c.replacement(y,v);raw2=c.kvread(z)[1][c.SELKEY]
assert raw2[4]==3 and raw2[32:]==raw[32:]
# Inline v1 stores exact whole Hz (legacy) and length 32; editing upgrades to v3 tenths.
_,d=c.kvread(z);tag=bytearray(get(z,1)[:5]);p=bytearray(raw2[:32]);p[0]=1;c.p16(p,8,601);c.p16(p,12,789)
d[0x400]=bytes(tag+p);c.kvwrite(z,d)
v=c.view(z);assert v['Inline SelCall'][0]['Tones Hz']=='601.0,789.0'
assert c.replacement(z,v)==z
v['Inline SelCall'][0]['Tones Hz']='601.2,789.4'
zz=c.replacement(z,v);p=c.params(get(zz,1));assert p[0]==3 and c.u16(p,8)==6012 and c.u16(p,12)==7894
assert c.replacement(zz,c.view(zz))==zz
# Invalid length, frequency, count, adjacent duplicates, bank ref, TX selection, disabled referenced bank.
for field,val,msg in [('Tones Hz','600,600','adjacent'),('Tones Hz','100,700','frequency'),('Durations ms','1000','exactly'),('All-call sec','5','length'),('Type','Disabled','bank 1')]:
    v=c.view(x);v['Selective Call'][0][field]=val;fail(x,v,msg)
v=c.view(x);v['Channels'][0]['SelCall banks']='3';fail(x,v,'bank 3')
v=c.view(x);v['Channels'][0]['SelCall TX bank']='3';fail(x,v,'TX bank')
# TeamTrack keys match firmware and only permit amateur simplex FM, TX-enabled.
v=c.view(x);v['Radio'][0]['TeamTrack']='Yes'
v['Channels'][1]['RX only']='No';v['TeamTrack'][0]['Allowed channel']='2 - Test FM'
q=c.replacement(x,v);d=c.kvread(q)[1];assert c.scalar(d,0x50,0)==1 and c.scalar(d,0x51,0)==2
w=c.view(q);assert w['Radio'][0]['TeamTrack']=='Yes' and w['TeamTrack'][0]['Allowed channel']=='2 - Test FM'
assert c.replacement(q,w)==q
bad=copy.deepcopy(w);bad['TeamTrack'][1]['Allowed channel']='2 - Test FM';fail(q,bad,'distinct channels')
bad=copy.deepcopy(w);bad['Channels'][1]['TX MHz']='146.550';fail(q,bad,'simplex FM')
bad=copy.deepcopy(w);bad['Channels'][1]['RX only']='Yes';fail(q,bad,'simplex FM')
bad=copy.deepcopy(w);bad['TeamTrack'][0]['Allowed channel']='None';fail(q,bad,'at least one')
bad['Radio'][0]['TeamTrack']='No';r=c.replacement(q,bad);assert c.scalar(c.kvread(r)[1],0x50,1)==0 and c.scalar(c.kvread(r)[1],0x51,1)==0
# Cross-check the actual firmware parser as compiled host C, no independent reconstruction.
source=pathlib.Path(sys.argv[1]).read_text()
typedef=next(line for line in source.splitlines() if line.startswith('typedef struct { uint8_t n,tx,rx,gate'))
parser=source.split('static bool hh_parse_bank(',1)[1].split('static void hh_load(',1)[0]
with tempfile.TemporaryDirectory() as td:
    td=pathlib.Path(td);program=td/'test.c'
    program.write_text('#include <stdint.h>\n#include <stdbool.h>\n#include <string.h>\n#include <assert.h>\n#include <stdio.h>\n'+typedef+'\nstatic bool hh_parse_bank('+parser+'''
    int main(int argc,char**argv) {
      unsigned char b[288]; FILE*f=fopen(argv[1],"rb");assert(f&&fread(b,1,288,f)==288);fclose(f);
      hh_sel_cfg c;assert(hh_parse_bank(&c,b,true));assert(c.n==2&&c.hz[0]==6009&&c.hz[1]==7885&&c.ms[1]==3000&&c.rx&&c.gate&&!c.tx&&c.reset==2&&c.timeout==30&&c.alert==2&&c.gain==60&&c.all_hz==10000&&c.all_blocks==400&&c.all_alert==9);
      assert(hh_parse_bank(&c,b+48,false));assert(c.n==5&&c.hz[4]==15000&&c.ms[4]==70&&c.tx&&c.rx&&c.gain==30&&c.alert==5);
      assert(hh_parse_bank(&c,b+48,true)&&!c.tx);return 0;
    }
    ''')
    data=td/'bank.bin';data.write_bytes(c.kvread(x)[1][c.SELKEY])
    subprocess.run(['cc','-std=c11','-O2',str(program),'-o',str(td/'test')],check=True)
    subprocess.run([str(td/'test'),str(data)],check=True)
print('PASS: screenshot alert bytes, all 30 sound/repeat combinations, disabled RIC, 2-/5-tone shared banks, exact firmware C parser, FM conversion, safe RX-only base, inline legacy, preserved opaque tails, invalid settings refusal, TeamTrack exact enable/allowlist keys and safe channel enforcement, byte-identical no-op.')
