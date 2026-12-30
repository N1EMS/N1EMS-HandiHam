# SPDX-License-Identifier: MIT
# HandiHam CPS native desktop adapter for DM32 R15/R16/RC1; record layout from RadioFoundry.
import argparse, json, re, struct, sys, zlib, pathlib, datetime, os
import cps_client as cps
import startup_image as splash

SPAN=0x120000; KV=0xe000
DTMF_BASE=0x2f88; DTMF_CHARS="0123456789ABCD*#"
GENERAL_KEYS={"ARS server":(1,4,16776415),"IP gateway":(2,4,16776415),"Call end tone":(3,1,1),"TOT warning tone":(4,1,1),"Battery tone":(5,1,1),"TX deny tone":(6,1,1)}
KINDS={1:'DMR Tier III',2:'P25',3:'P25 Trunk',4:'NXDN',5:'AM',6:'YSF',7:'M17',8:'NXDN-S',9:'D-STAR',10:'dPMR',11:'POCSAG',12:'SelCall'}
MODES=['FM','DMR','POCSAG','P25','NXDN','YSF','D-STAR','AM','dPMR','SelCall']
def u16(b,o): return int.from_bytes(b[o:o+2],'little')
def u32(b,o): return int.from_bytes(b[o:o+4],'little')
def p16(b,o,n): b[o:o+2]=int(n).to_bytes(2,'little')
def p32(b,o,n): b[o:o+4]=int(n).to_bytes(4,'little')
def num(v,lo,hi,label):
    try:
        t=str(v).strip()
        if not re.fullmatch(r'[+-]?\d+',t): raise ValueError()
        n=int(t)
        if lo<=n<=hi:return n
    except (ValueError,TypeError):pass
    raise ValueError(f'{label}: use an integer {lo}–{hi}')
def boolean(v):
    t=str(v if v is not None else '').strip().lower()
    if t in ('true','yes','1'): return True
    if t in ('false','no','0',''): return False
    raise ValueError('Use Yes or No')
def yes(v):return 'Yes' if v else 'No'
def name(b,o,n):return bytes(b[o:o+n]).split(b'\0')[0].split(b'\xff')[0].decode('latin1')
def putname(b,o,n,s,allow_empty=False):
    s=str(s)
    if (not allow_empty and not s.strip()) or len(s)>n or any(ord(c)<32 or ord(c)>254 for c in s):raise ValueError(f'Name must be {1 if not allow_empty else 0}–{n} printable characters')
    b[o:o+n]=s.encode('latin1').ljust(n,b'\xff')
def bcd(n):
    t=f'{n:x}'
    return int(t) if t.isdigit() else 0
def freq(b,o):
    w=u32(b,o); top=w>>28
    if top in (10,11):return (1000000000+(top-10)*100000000+bcd(w&0xfffffff)*10)
    return bcd(w)*10
def fstr(v):return f'{v/1e6:.5f}' if v else ''
def hz(s):
    from decimal import Decimal, InvalidOperation
    try:
        x=Decimal(str(s).strip())
        if x<10000:x*=1000000
        if x%10 or not (100000<=x<=1199999990):raise ValueError()
        return int(x)
    except (ValueError,InvalidOperation):raise ValueError('Frequency must be valid MHz (or Hz), on a 10 Hz grid')
def putfreq(b,o,s):
    n=hz(s)//10
    if n>=100000000:
        d=n-100000000; w=((10+d//10000000)<<28)|int(str(d%10000000),16)
    else:w=int(str(n),16)
    p32(b,o,w)
def getid(b,o):return bcd(int.from_bytes(b[o:o+4],'big'))
def putid(b,o,v):b[o:o+4]=int(f'{v:08d}',16).to_bytes(4,'big')
def tone(b,o):
    n=u16(b,o)
    if n in (0,65535):return ''
    if n&0x8000:
        v=f'{n&0xfff:03x}'
        return 'D'+v+('I' if n&0x4000 else 'N') if all(c in '01234567' for c in v) else ''
    return f'{bcd(n)/10:.1f}' if 300<=bcd(n)<=3000 else ''
def puttone(b,o,t):
    t=str(t).strip().upper()
    if t in ('','OFF','NONE'):p16(b,o,65535);return
    if re.fullmatch(r'D[0-7]{3}[NI]',t):p16(b,o,0x8000|(0x4000 if t[-1]=='I' else 0)|int(t[1:4],16));return
    if re.fullmatch(r'\d{2,3}(\.\d)?',t) and 30<=float(t)<=300:p16(b,o,int(str(round(float(t)*10)),16));return
    raise ValueError('Tone: e.g. 100.0 or D023N; blank for none')
def bank(n):i=(n-1)//128;return 0x3780 if i==0 else 0x9b1b0+(i-1)*0x1c10
def addr(n):return bank(n)+16+((n-1)%128)*56
def used(b,n):i=(n-1)%128;return bool(b[bank(n)+i//8]&(1<<(i%8)))
def mark(b,n):i=(n-1)%128;b[bank(n)+i//8]|=1<<(i%8)
def check(s):
    h=0x811c9dc5
    for v in s.encode('latin1').ljust(16,b'\0'):h=((h^v)*0x01000193)&0xffffffff
    return (h^(h>>16))&65535
def kvread(b):
    s=b[KV:KV+4096]; state=cps.area_state(s)
    if state!='valid': return state,{}
    hdr=s[5]; end=hdr+u16(s,6); d={};o=hdr
    while o<end:
        k,n=u16(s,o),u16(s,o+2);d.setdefault(k,bytes(s[o+4:o+4+n]));o+=4+n
    return state,d
def kvwrite(b,d):
    state,_=kvread(b)
    if state not in ('valid','empty'):raise ValueError('Settings area is damaged or newer; refusing to change it')
    old=b[KV:KV+4096];hdr=old[5] if state=='valid' else 16
    data=b''.join(struct.pack('<HH',k,len(v))+v for k,v in d.items())
    if hdr+len(data)>4096:raise ValueError('R16 settings sector is full; reduce banks or tagged channels')
    s=bytearray(b'\xff'*4096);s[:4]=b'RFKV';s[4]=1;s[5]=hdr;p16(s,6,len(data));p32(s,8,zlib.crc32(data))
    s[12:hdr]=old[12:hdr] if state=='valid' else bytes(hdr-12);s[hdr:hdr+len(data)]=data;b[KV:KV+4096]=s
def scalar(d,k,default):v=d.get(k,b'');return int.from_bytes(v,'little') if 0<len(v)<=4 else default
def tag(d,n,r):
    t=d.get(0x400+n-1,b'')
    if len(t)<5 or t[0] in (0,255) or u16(t,2)!=check(name(r,0,16)) or not (t[4]&2 or (r[0x18]==1 and r[0x33]&4)):return None
    if t[4]&4 and len(t)<9:return None
    return t
def params(t):return t[9 if t[4]&4 else 5:]
def read_img(path):
    b=bytearray(pathlib.Path(path).read_bytes())
    if not 0xaee60<=len(b)<=0x400000:raise ValueError('Not a flat HandiHam / RadioFoundry codeplug image')
    b.extend(b'\xff'*max(0,SPAN-len(b)));return b
def blank():
    b=bytearray(b'\xff'*SPAN)
    for n in range(1,1025,128):b[bank(n):bank(n)+16]=bytes(16)
    b[0x8010:0x8030+68*176]=bytes(0x8030+68*176-0x8010)
    b[0xad620:0xad620+76]=bytes(76)
    return b
def coord(b,o):
    n=int.from_bytes(b[o:o+3],'big'); val=((n>>15)&255)+min(n&32767,9999)/10000
    return -val if n&0x800000 else val
def putcoord(b,o,s,limit):
    try:v=float(s)
    except (TypeError,ValueError):raise ValueError('Invalid APRS coordinate')
    if not -limit<=v<=limit:raise ValueError('APRS coordinate outside range')
    vabs=round(abs(v)*10000);n=(0x800000 if v<0 else 0)|((vabs//10000)<<15)|(vabs%10000);b[o:o+3]=n.to_bytes(3,'big')
def pathcall(b,o):
    c=name(b,o,6).rstrip();ssid=b[o+6]
    return c+('-'+str(ssid) if 1<=ssid<=15 else '')
def putpath(b,o,s):
    s=str(s).strip().upper()
    if not s:b[o:o+7]=b'      '+bytes(1);return
    m=re.fullmatch(r'([A-Z0-9]{1,6})(?:-(\d{1,2}))?',s)
    if not m or int(m[2] or 0)>15:raise ValueError('APRS path requires CALL or CALL-SSID (0–15)')
    b[o:o+7]=m[1].encode().ljust(6,b' ')+bytes([int(m[2] or 0)])
def readbanks(d,channels):
    raw=d.get(0xd1)
    if not raw:return [],False
    if len(raw)!=673 or raw[0]!=1:return [],False
    rows=[]
    for i in range(1,11):
        nm=name(raw,1+16*(i-1),15)
        if not nm:continue
        v=d.get(0xd1+i,b'\x01')
        if not v or v[0]!=1 or (len(v)-1)%20 or len(v)>1281:return [],False
        mem=[]
        for j in range(1,len(v),20):
            k=u32(v,j);mem.append(f'{"G" if k&0x1000000 else "P"}:{k&0xffffff}:{name(v,j+4,15)}')
        rows.append({'Slot':str(i),'Name':nm,'Members':'; '.join(mem)})
    for c in channels:
        i=int(c['Slot'])-1;c['Bank']=str((raw[161+i//2]>>(4*(i%2)))&15)
    return rows,True
SOUNDS=['1 - Triple beeps','2 - Alternating siren','3 - Rapid high beeps','4 - Low/high long tones','5 - Double long beeps','6 - Rising chime','7 - Falling chime','8 - Long single tone','9 - Short-short-long','10 - High/low warble']
SELKEY=0x0a0c
P25_ID_KEY=0x0a02
P25_ID_MAX=0xfffffe
PAGER_KEY=0x0a0b
PAGER_SLOTS=60
PAGER_DISABLED=2097152
PAGER_LEN=1202
PAGER_FORMAT_KEY=0x00df
PAGER_FORMATS=['Function default','Alphanumeric','Numeric','Tone only']
PAGER_FORMAT_FIELDS=[f'Format F{i}' for i in range(4)]
def pager_formats_view(d):
    raw=d.get(PAGER_FORMAT_KEY)
    if raw is None:return {},True
    if not 1<=len(raw)<=241 or raw[0]!=1 or (len(raw)-1)%4:return {},False
    formats={}
    for i in range(1,len(raw),4):
        cap=int.from_bytes(raw[i:i+3],'little');flags=raw[i+3]
        if cap>=PAGER_DISABLED or not flags or cap in formats:return {},False
        formats[cap]=flags
    return formats,True
def pager_formats_encode(rows):
    formats={}
    for r in rows.values():
        if not boolean(r['Enabled']):continue
        cap=num(r['RIC'],0,PAGER_DISABLED-1,'RIC')
        flags=0
        for fn,k in enumerate(PAGER_FORMAT_FIELDS):
            value=r.get(k) or PAGER_FORMATS[0]
            if value not in PAGER_FORMATS:raise ValueError(f'RIC {cap}: invalid {k}')
            flags|=PAGER_FORMATS.index(value)<<(2*fn)
        if cap in formats and formats[cap]!=flags:
            raise ValueError(f'RIC {cap}: duplicate RICs must have identical format choices')
        formats[cap]=flags
    return bytes([1])+b''.join(cap.to_bytes(3,'little')+bytes([flags]) for cap,flags in sorted(formats.items()) if flags)

SEL_TYPES=['Disabled','2-tone','5-tone']
SEL_RESETS=['Manual','Carrier drop','Timeout']
SEL_GAINS=['100','30','60','0']
def sound_index(s):
    if s in SOUNDS:return SOUNDS.index(s)
    raise ValueError('Choose a sound from the dropdown')
def alert_view(a):
    if a<=9 or (a<=255 and a&128 and not a&~0xcf and a&15<=9):
        return SOUNDS[a&15],('Yes' if a&64 else 'No') if a&128 else 'Default'
    return f'Unknown ({a})','Unknown'
def alert_encode(sound,repeat):
    n=sound_index(sound)
    if repeat not in ('Default','Yes','No'):raise ValueError('Repeat: Default, Yes or No')
    return n|(0 if repeat=='Default' else 0x80|(0x40 if repeat=='Yes' else 0))
def paging_banks_view(d):
    raw=d.get(PAGER_KEY)
    valid=raw is None or (len(raw)==PAGER_LEN and raw[0]==1 and raw[1]<=7)
    fmts,fmtvalid=pager_formats_view(d)
    caps=[]
    for i in range(PAGER_SLOTS):
        label=''
        if raw is not None and valid:
            p=raw[2+20*i:22+20*i];ric=u32(p,0);alert=p[4]
            labelbytes=p[5:20];clean=labelbytes.split(b'\0')[0]
            if ric>PAGER_DISABLED or alert_view(alert)[1]=='Unknown' or any(x<32 or x>126 for x in clean) or labelbytes!=clean.ljust(15,b'\0'):
                valid=False;break
            label=clean.decode('ascii')
        else:
            ric=scalar(d,0x30+i,PAGER_DISABLED) if i<10 else PAGER_DISABLED
            alert=scalar(d,0x40+i,0) if i<10 else 0
        sound,repeat=alert_view(alert)
        caps.append({'Slot':str(i+1),'Bank':str(i//20+1),'Enabled':yes(ric<PAGER_DISABLED),'RIC':str(ric) if ric<PAGER_DISABLED else '', 'Label':label,'Sound':sound,'Repeat':repeat,**{k:PAGER_FORMATS[(fmts.get(ric,0)>>(2*fn))&3] for fn,k in enumerate(PAGER_FORMAT_FIELDS)}})
    if not valid:
        caps,_mask,_=paging_banks_view({k:v for k,v in d.items() if k!=PAGER_KEY})
        return caps,7,False
    return caps,raw[1] if raw is not None else 7,fmtvalid

def paging_banks_encode(rows,mask):
    raw=bytearray([1,mask])
    for n in range(1,PAGER_SLOTS+1):
        r=rows[n]
        if str(r.get('Bank'))!=str((n-1)//20+1):raise ValueError('RIC bank is fixed by slot')
        ric=num(r['RIC'],0,PAGER_DISABLED-1,'RIC') if boolean(r['Enabled']) else PAGER_DISABLED
        label=str(r.get('Label',''))
        if not re.fullmatch(r'[ -~]{0,15}',label):raise ValueError('RIC label: 0–15 printable ASCII characters')
        a=alert_encode(r['Sound'],r['Repeat'])
        raw.extend(struct.pack('<IB',ric,a)+label.encode('ascii').ljust(15,b'\0'))
    return bytes(raw)

def tone_freq(s):
    from decimal import Decimal,InvalidOperation
    try:
        n=Decimal(str(s).strip())*10
        if n.is_finite() and n==int(n) and 3000<=n<=30000:return int(n)
    except (ValueError,InvalidOperation,OverflowError):pass
    raise ValueError('Tone frequency must be 300.0–3000.0 Hz, at most one decimal')
def sel_fields(raw):
    r={'Type':'Disabled','Tones Hz':'','Durations ms':'','RX':'No','TX':'No','Gate audio':'No','Reset':'Manual','Timeout sec':'0','Sound':SOUNDS[0],'Volume %':'100','All-call Hz':'','All-call sec':'','All-call sound':SOUNDS[0],'All-call TX':'No'}
    if not raw or not any(raw[:32]) or all(x==255 for x in raw[:32]):return r
    if len(raw)<32 or raw[0] not in (1,2,3) or raw[1] not in (2,5) or raw[2]>7 or raw[3]>2 or raw[4]>9 or raw[5]>3:
        r['Type']='Unsupported (preserved)';return r
    n=raw[1];h=[u16(raw,8+i*4)*(10 if raw[0]==1 else 1) for i in range(n)];m=[u16(raw,10+i*4) for i in range(n)]
    if any(not 3000<=x<=30000 for x in h) or any(not 40<=x<=5000 for x in m) or any(a==b for a,b in zip(h,h[1:])):
        r['Type']='Unsupported (preserved)';return r
    r.update({'Type':f'{n}-tone','Tones Hz':','.join(f'{x/10:.1f}' for x in h),'Durations ms':','.join(map(str,m)),'RX':yes(raw[2]&1),'TX':yes(raw[2]&2),'Gate audio':yes(raw[2]&4),'Reset':SEL_RESETS[raw[3]],'Timeout sec':str(u16(raw,6)),'Sound':SOUNDS[raw[4]],'Volume %':SEL_GAINS[raw[5]]})
    if raw[0]==3 and 3000<=u16(raw,28)<=30000 and 6<=raw[30]<=30:
        r.update({'All-call Hz':f'{u16(raw,28)/10:.1f}','All-call sec':str(raw[30]),'All-call sound':SOUNDS[min(raw[31]&15,9)] if raw[31]&15<=9 else SOUNDS[0],'All-call TX':yes(raw[31]&128)})
    return r
def sel_encode(r,raw,inline=False):
    typ=r.get('Type','')
    if typ=='Disabled':
        if inline:raise ValueError('Inline selective call cannot be disabled; assign a shared bank instead')
        return bytes(32)+raw[32:]
    if typ not in ('2-tone','5-tone'):raise ValueError('Unsupported selective call record; preserved unless replaced with a valid type')
    n=int(typ[0])
    h=[tone_freq(x) for x in r['Tones Hz'].split(',')]
    m=[num(x,40,5000,'Tone duration ms') for x in r['Durations ms'].split(',')]
    if len(h)!=n or len(m)!=n or any(a==b for a,b in zip(h,h[1:])):raise ValueError(f'Enter exactly {n} frequencies and durations; adjacent frequencies must differ (use an alternate repeat tone)')
    rx=boolean(r['RX']);tx=boolean(r['TX']);gate=boolean(r['Gate audio'])
    if gate and not rx:raise ValueError('Audio gate requires RX enabled')
    if not rx and not tx:raise ValueError('Enable RX or TX')
    reset=r['Reset'];gain=r['Volume %']
    if reset not in SEL_RESETS or gain not in SEL_GAINS:raise ValueError('Select reset and volume from the dropdown')
    timeout=num(r['Timeout sec'] or 0,0,65535,'Reset timeout seconds')
    if reset=='Timeout' and not timeout:raise ValueError('Timed reset needs at least one second')
    p=bytearray(raw if len(raw)==(32 if inline else 48) else bytes(32 if inline else 48))
    p[:32]=bytes(32);p[0]=3;p[1]=n;p[2]=int(rx)|int(tx)*2|int(gate)*4;p[3]=SEL_RESETS.index(reset);p[4]=sound_index(r['Sound']);p[5]=SEL_GAINS.index(gain);p16(p,6,timeout)
    for i in range(n):p16(p,8+i*4,h[i]);p16(p,10+i*4,m[i])
    if r['All-call Hz'].strip():
        p16(p,28,tone_freq(r['All-call Hz']));p[30]=num(r['All-call sec'],6,30,'All-call length seconds');p[31]=sound_index(r['All-call sound'])|(128 if boolean(r['All-call TX']) else 0)
        if boolean(r['All-call TX']) and not tx:raise ValueError('All-call TX needs TX enabled')
    elif r['All-call sec'].strip() or boolean(r['All-call TX']):raise ValueError('Enter the all-call frequency and duration or clear both')
    return bytes(p)
def sel_bank_view(d):
    raw=d.get(SELKEY,b'')
    if raw and len(raw)!=288:return [],False
    return [dict(Slot=str(i+1),**sel_fields(raw[i*48:i*48+48])) for i in range(6)],True
def sel_assign(p):
    if len(p)==32:return 'Inline',''
    if len(p)==2 and p[0]==3 and p[1]<6:return str(p[1]+1),str(p[1]+1)
    if len(p)==3 and p[0]==4 and 1<=p[1]<=63 and p[2]<=6 and (not p[2] or p[1]&(1<<(p[2]-1))):return ','.join(str(i+1) for i in range(6) if p[1]&(1<<i)),str(p[2])
    return 'Unsupported',''

def team_eligible(r):
    if r.get('Mode')!='FM' or boolean(r.get('RX only') or 'Yes'):return False
    x=hz(r['RX MHz']);y=hz(r['TX MHz'])
    return x==y and (144000000<=x<=148000000 or 420000000<=x<=450000000)
def team_slot(v):
    v=str(v).strip()
    if v in ('','0','None'):return 0
    m=re.fullmatch(r'(\d+)(?: - .*)?',v)
    if not m:raise ValueError('Choose a stored TeamTrack channel or None')
    return num(m[1],1,1024,'TeamTrack channel')
def view(b):
    state,d=kvread(b)
    p25raw=d.get(P25_ID_KEY,b'')
    p25id=u32(p25raw,0) if len(p25raw)>=4 else 0
    p25id=str(p25id) if 1<=p25id<=P25_ID_MAX else ''
    radio=[{'Callsign':name(b,0xe0,8),'DMR ID':str(getid(b,0xe8)),'P25 Unit ID':p25id,'Boot line 1':name(b,0x7540,16),'Boot line 2':name(b,0x7550,16),'TeamTrack':yes(scalar(d,0x50,0)==1)}]
    radio[0].update({'Group hang':str(0 if b[0xf8]==255 else b[0xf8]),'Private hang':str(0 if b[0xf9]==255 else b[0xf9])})
    for field,(key,size,maximum) in GENERAL_KEYS.items():
        raw=d.get(key,b'')
        v=int.from_bytes(raw,'little') if len(raw)==size else -1
        radio[0][field]=(yes(v) if size==1 else str(v)) if 0<=v<=maximum else ''
    dtmf=[]
    for n in range(1,64):
        a=DTMF_BASE+(n-1)*32;r=b[a:a+32]
        if r[0] in (0,255):continue
        code=''
        for v in r[16:32]:
            if v>=16:break
            code+=DTMF_CHARS[v]
        dtmf.append({'Slot':str(n),'Name':name(r,0,16),'Code':code})
    ch=[];inline=[]
    for n in range(1,1025):
        if not used(b,n):continue
        r=b[addr(n):addr(n)+56]
        if not freq(r,16) or not freq(r,20):continue
        t=tag(d,n,r);mode=KINDS.get(t[0],f'Kind {t[0]}') if t else ('DMR' if r[0x18]==1 else 'FM')
        row={'Slot':str(n),'Name':name(r,0,16),'Mode':mode,'RX MHz':fstr(freq(r,16)),'TX MHz':fstr(freq(r,20)),'RX only':yes(not(t[4]&1) if t else r[0x33]&4),'Power':str(r[0x19]),'Bandwidth': '25' if r[0x33]&2 else '12.5','RX tone':tone(r,0x20),'TX tone':tone(r,0x22),'CC':str(r[0x2c]&15),'TS':str(2 if r[0x31]&64 else 1),'Contact':str(u16(r,0x2e)),'RX list':str(r[0x2b]),'APRS':str(r[0x2d]),'Bank':'0','RIC':'','Baud':'','Monitor all':'','Use RIC banks':'','RX code':'','TX code':'','P25 squelch':'','NXDN rate':'','URCALL':'','RPT1':'','RPT2':'','SelCall banks':'','SelCall TX bank':''}
        row.update({'Timeout seconds':str(r[0x1b]*15),'Zone scan skip':yes(r[0x33]&0x20),'All scan skip':yes(r[0x33]&0x10),'VOX':yes(r[0x33]&0x40),
          'Squelch':str(r[0x37] if r[0x37]<=22 else 10),'No beep':yes(r[0x26]&0x40),'No eco':yes(r[0x26]&0x20),'Direct mode':yes(r[0x26]&4),'Roam':yes(r[0x26]&1)})
        row['Subscriber ID override']=str(int.from_bytes(r[0x27:0x2a],'big')) if mode in ('DMR','DMR Tier III','P25','P25 Trunk') and r[0x26]&0x80 and int.from_bytes(r[0x27:0x2a],'big') else ''
        if t:
            p=params(t)
            if mode=='POCSAG' and len(p) in (5,51):row.update({'RIC':str(u32(p,0)),'Baud':('Invalid' if p[4]&0x22==0x22 else '512' if p[4]&0x20 else '2400' if p[4]&2 else '1200'),'Monitor all':yes(p[4]&1),'Use RIC banks':yes(p[4]&0x40)})
            elif mode=='SelCall':
                row['SelCall banks'],row['SelCall TX bank']=sel_assign(p)
                if r[0x18]!=0:row['RX only']='Yes'
                if len(p)==32:inline.append(dict(Slot=str(n),**sel_fields(p)))
            elif mode=='P25' and len(p)>=5:
                rxraw,txraw=u16(p,1),u16(p,3)
                rx=(rxraw&0xfff) if rxraw&0xf000==0x8000 else 0x293
                if rx==0xf7f:rx=0x293
                txdefault=0x293 if rx==0xf7e else rx
                tx=(txraw&0xfff) if txraw&0xf000==0x8000 else txdefault
                if tx in (0xf7e,0xf7f):tx=txdefault
                row.update({'RX code':f'{rx:03X}','TX code':f'{tx:03X}','P25 squelch':'Selective' if p[0]&3==1 else 'Normal'})
            elif mode=='NXDN' and len(p)>=3:row.update({'RX code':str(p[1]),'TX code':str((p[2]&63) if p[2]&128 else p[1] or 1),'NXDN rate':'4800' if p[0]&4 else '9600'})
            elif mode=='YSF' and len(p)>=3:row.update({'RX code':str(p[1]),'TX code':str(p[2]&127 if p[2]&128 else p[1])})
            elif mode=='D-STAR':
                for i,k in enumerate(('URCALL','RPT1','RPT2')):row[k]=p[8*i:8*i+8].decode('ascii','replace').rstrip()
        ch.append(row)
    contacts=[]
    for n in range(1,1025):
        a=0xa7620+(n-1)*24;r=b[a:a+24];t=r[20]
        if r[0]==255 or t>2 or (t!=2 and not getid(r,16)):continue
        contacts.append({'Slot':str(n),'Name':name(r,0,16),'ID':str(16777215 if t==2 else getid(r,16)),'Type':['Group','Private','All'][t],'TS override':str(0 if r[23]==255 or r[23]&1 else (2 if r[23]&2 else 1))})
    per=80 if b[0x806f]<=4 else 16;zones=[]
    for i in range(68):
        if not b[0x8010+i//8]&(1<<(i%8)):continue
        a=0x8030+i*(16+2*per);r=b[a:a+16+2*per]
        if r[0] in (0,255):continue
        ids=[]
        for j in range(per):
            n=u16(r,16+2*j)
            if not n:break
            ids.append(str(n))
        zones.append({'Slot':str(i+1),'Name':name(r,0,16),'Channel slots':','.join(ids)})
    lists=[]
    for i in range(76):
        c=b[0xad620+i]
        if c in (0,255):continue
        a=0xad6a0+i*80;r=b[a:a+80];ids=[]
        for j in range(min(c-1,32)):
            n=u16(r,16+2*j)
            if not 1<=n<=1024:break
            ids.append(str(n))
        lists.append({'Slot':str(i+1),'Name':name(r,0,16),'Contact slots':','.join(ids)})
    aprs=[]
    for i in range(8):
        r=b[0x1588+i*64:0x1588+(i+1)*64];magic=u16(r,62)
        if r[0] in (0,255) or magic not in (0x4152,0x4153):continue
        f=r[61];aprs.append({'Slot':str(i+1),'Name':name(r,0,8),'SSID':str(r[8] if r[8]<=15 else 0),'TX MHz':fstr(freq(r,55)),'Path 1':pathcall(r,15),'Path 2':pathcall(r,22),'Latitude':str(coord(r,9)),'Longitude':str(coord(r,12)),'Fixed position':yes(f&2),'300 baud':yes(f&1),'QSY':yes(f&4),'Silent':yes(f&8),'Ambiguity':str(min((f>>5 if magic==0x4153 else (f>>4)&7),4)),'Symbol table':chr(r[29]),'Symbol':chr(r[30]),'Comment':name(r,31,23)})
    paging=[{'Enabled':yes(scalar(d,0x20,0)==1),'Frequency MHz':fstr(scalar(d,0x21,439987500)),'Baud':str(scalar(d,0x22,1200)),'Monitor all':yes(scalar(d,0x23,0)==1),'Repeat':yes(scalar(d,0x24,0)==1),'Volume %':str(scalar(d,0x25,100)),'Smart watch':yes(scalar(d,0x26,1)==1)}]
    caps,mask,pagereditable=paging_banks_view(d)
    for i in range(3):paging[0][f'Bank {i+1}']=yes(mask&(1<<i))
    selbanks,selvalid=sel_bank_view(d)
    bynum={int(c['Slot']):c for c in ch}
    teams=[]
    for i in range(10):
        n=scalar(d,0x51+i,0)
        teams.append({'Slot':str(i+1),'Allowed channel':f"{n} - {bynum[n]['Name']}" if n in bynum else f'{n} - unavailable' if n else 'None'})

    banks,banksvalid=readbanks(d,ch)
    return {'Radio':radio,'Channels':ch,'Contacts':contacts,'Zones':zones,'RX Groups':lists,'DTMF Contacts':dtmf,'APRS':aprs,'Background Paging':paging,'Paging RICs':caps,'Talkgroup Banks':banks,'TeamTrack':teams,'Selective Call':selbanks,'Inline SelCall':inline,'_zone_capacity':per,'_protected_rx_groups':[i+1 for i in range(76) if 0x1f00+i in d],'_pagereditable':pagereditable,'_seleditable':selvalid,'_kv':state,'_bankeditable':banksvalid or not (0xd0 in d or 0xd1 in d)}
def idx(rows,maxn,label):
    result={}
    for r in rows:
        if not str(r.get('Slot','')).strip():continue
        n=num(r['Slot'],1,maxn,label)
        if n in result:raise ValueError(f'Duplicate {label} {n}')
        result[n]={k:str(v if v is not None else '') for k,v in r.items()}
    return result
def sequence(txt,maxn,limit):
    vals=[num(x,1,maxn,'Member slot') for x in str(txt).split(',') if x.strip()]
    if len(vals)>limit or len(vals)!=len(set(vals)):raise ValueError(f'Maximum {limit} unique slots')
    return vals
def replacement(b,model):
    old=view(b); state,d=kvread(b);orig=dict(d);out=bytearray(b)
    def diff(r,o,k):return str(r.get(k,''))!=str(o.get(k,''))
    def scalarset(k,v):d[k]=int(v).to_bytes(4,'little')
    # Preserve all six bank slots and untouched 48-byte records, including unknown tail bytes.
    selrows=idx(model.get('Selective Call',old['Selective Call']),6,'SelCall bank')
    selold=idx(old['Selective Call'],6,'SelCall bank')
    if selrows!=selold:
        if not old['_seleditable'] or set(selrows)!=set(selold):raise ValueError('Keep all six selective call banks; unsupported store preserved')
        raw=bytearray(d.get(SELKEY,bytes(288)))
        for n,r in selrows.items():
            if r!=selold[n]:
                i=(n-1)*48;raw[i:i+48]=sel_encode(r,bytes(raw[i:i+48]))
        d[SELKEY]=bytes(raw)
    inrows=idx(model.get('Inline SelCall',old['Inline SelCall']),1024,'inline SelCall channel')
    inold=idx(old['Inline SelCall'],1024,'inline SelCall channel')
    if set(inrows)!=set(inold):raise ValueError('Inline rows belong to existing channels; use a shared bank for new channels')
    r=model['Radio'][0];o=old['Radio'][0]
    for k,a,n in [('Callsign',0xe0,8),('Boot line 1',0x7540,16),('Boot line 2',0x7550,16)]:
        if diff(r,o,k):putname(out,a,n,r[k],allow_empty=k!='Callsign')
    if diff(r,o,'DMR ID'):putid(out,0xe8,num(r['DMR ID'],1,16776415,'DMR ID'))
    if 'P25 Unit ID' in r and diff(r,o,'P25 Unit ID'):
        value=num(r['P25 Unit ID'] or 0,0,P25_ID_MAX,'P25 Unit ID')
        oldraw=d.get(P25_ID_KEY,b'')
        if value or len(oldraw)>4:d[P25_ID_KEY]=value.to_bytes(4,'little')+oldraw[4:]
        elif P25_ID_KEY in d:del d[P25_ID_KEY]
    if diff(r,o,'TeamTrack'):scalarset(0x50,boolean(r.get('TeamTrack') or 'No'))
    for field,offset in [('Group hang',0xf8),('Private hang',0xf9)]:
        if field in r and diff(r,o,field):out[offset]=num(r[field] or 0,0,255,field)
    for field,(key,size,maximum) in GENERAL_KEYS.items():
        if field not in r or not diff(r,o,field):continue
        if key in d and len(d[key])!=size:raise ValueError(field+': unsupported existing setting')
        if not r[field]:d.pop(key,None)
        else:d[key]=(int(boolean(r[field])) if size==1 else num(r[field],0,maximum,field)).to_bytes(size,'little')
    dtmf=idx(model.get('DTMF Contacts',old['DTMF Contacts']),63,'DTMF slot')
    od=idx(old['DTMF Contacts'],63,'DTMF slot')
    if set(od)-set(dtmf):raise ValueError('Use Delete records for DTMF deletion')
    for n,r in dtmf.items():
        if r==od.get(n):continue
        a=DTMF_BASE+(n-1)*32
        if n not in od and out[a] not in (0,255):raise ValueError('DTMF slot already occupied')
        code=r['Code'].upper()
        if not re.fullmatch(r'[0-9A-D*#]{1,16}',code):raise ValueError('DTMF: enter 1–16 digits, A–D, * or #')
        putname(out,a,16,r['Name']);out[a+16:a+32]=bytes(DTMF_CHARS.index(x) for x in code).ljust(16,b'\xff')
    contacts=idx(model['Contacts'],1024,'contact slot');oc=idx(old['Contacts'],1024,'contact slot')
    if set(oc)-set(contacts):raise ValueError('Deleting existing contacts is disabled to preserve references')
    for n,r in contacts.items():
        o=oc.get(n,{})
        if r==o:continue
        a=0xa7620+(n-1)*24;v=out[a:a+24] if o else bytearray(24)
        if diff(r,o,'Name'):putname(v,0,16,r['Name'])
        typ=r.get('Type','Group') or 'Group'
        if typ not in ('Group','Private','All'):raise ValueError('Contact type: Group, Private, All')
        if not o or diff(r,o,'Type') or diff(r,o,'ID'):putid(v,16,16777215 if typ=='All' else num(r['ID'],1,16776415,'Contact ID'));v[20]=('Group','Private','All').index(typ)
        if not o or diff(r,o,'TS override'):
            ts=num(r.get('TS override') or '0',0,2,'Contact TS');v[23]=(ts-1)*2 if ts else 1
        out[a:a+24]=v
    channels=idx(model['Channels'],1024,'channel slot');och=idx(old['Channels'],1024,'channel slot')
    if set(och)-set(channels):raise ValueError('Deleting existing channels is disabled to preserve references')
    for n,r in channels.items():
        o=och.get(n,{})
        if r==o and inrows.get(n)==inold.get(n):continue
        a=addr(n);v=out[a:a+56] if o else bytearray(56)
        if not o:
            if used(out,n):raise ValueError(f'Slot {n} contains a hidden/invalid record')
            v[:16]=b'\xff'*16;v[0x20:0x24]=b'\xff'*4;v[0x28]=0x16
        t=tag(d,n,v) if o else None
        mode=r.get('Mode','FM') or 'FM'
        convert=bool(o and o['Mode']=='FM' and mode=='SelCall' and not t)
        if o and diff(r,o,'Mode') and not convert:raise ValueError('Change modes using a new channel slot; existing mode records are protected')
        if not o and mode not in MODES:raise ValueError('Unsupported new channel mode')
        if (0x400+n-1) in d and not t:raise ValueError('An orphan or invalid mode tag occupies this slot')
        if not o or diff(r,o,'Name'):
            if t and any(k.startswith('Kind ') for k in [mode]):raise ValueError('Unknown mode name cannot be edited')
            if t and any(k!=0x400+n-1 and len(w)>=9 and 0x400<=k<0x800 and w[4]&4 and u16(w,5)==n for k,w in d.items()):raise ValueError('Channel is a mode fallback; rename disabled')
            if any(0x100<=k<0x1ff and len(w)>=12 and u16(w,8)==n for k,w in d.items()):raise ValueError('Channel is a system fallback; rename disabled')
            putname(v,0,16,r['Name'])
        for k,off in [('RX MHz',16),('TX MHz',20)]:
            if not o or diff(r,o,k):putfreq(v,off,r.get(k) or r.get('RX MHz'))
        if not o or convert:v[0x18]=int(mode not in ('FM','SelCall'))
        ro=boolean(r.get('RX only') or 'Yes')
        if t or mode not in ('FM','DMR'):
            if not o or convert:v[0x33]|=4
        elif not o or diff(r,o,'RX only'):
            if o and u16(v,0x34)==0x5aaa:raise ValueError('Encrypted channel RX-only setting protected')
            v[0x33]=(v[0x33]&~4)|(4 if ro else 0)
        for field,byte,mask in [('Zone scan skip',0x33,0x20),('All scan skip',0x33,0x10),('VOX',0x33,0x40),('No beep',0x26,0x40),('No eco',0x26,0x20),('Direct mode',0x26,4),('Roam',0x26,1)]:
            if field in r and diff(r,o,field):v[byte]=(v[byte]&~mask)|(mask if boolean(r[field]) else 0)
        if 'Timeout seconds' in r and diff(r,o,'Timeout seconds'):
            value=num(r['Timeout seconds'] or 0,0,3825,'Timeout seconds')
            if value%15:raise ValueError('Timeout seconds must be a multiple of 15')
            v[0x1b]=value//15
        if 'Squelch' in r and diff(r,o,'Squelch'):v[0x37]=num(r['Squelch'] or 0,0,22,'Squelch')
        for k,off,lo,hi,default in [('Power',0x19,0,10,0),('RX list',0x2b,0,76,0),('APRS',0x2d,0,8,0)]:
            if not o or diff(r,o,k):v[off]=num(r.get(k) or default,lo,hi,k)
        if not o or diff(r,o,'Bandwidth'):
            bw=r.get('Bandwidth') or '12.5'
            if bw not in ('12.5','25'):raise ValueError('Bandwidth: 12.5 or 25')
            v[0x33]=(v[0x33]&~2)|(2 if bw=='25' else 0)
        for k,off in [('RX tone',32),('TX tone',34)]:
            if not o or diff(r,o,k):puttone(v,off,r.get(k,''))
        if not o or diff(r,o,'CC'):v[0x2c]=(v[0x2c]&240)|num(r.get('CC') or 0,0,15,'CC')
        if not o or diff(r,o,'TS'):v[0x31]=(v[0x31]&~64)|(64 if num(r.get('TS') or 1,1,2,'TS')==2 else 0)
        if not o or diff(r,o,'Contact'):
            c=num(r.get('Contact') or 0,0,1024,'Contact')
            if c and c not in contacts:raise ValueError(f'Channel {n} refers to missing contact {c}')
            p16(v,0x2e,c)
        if 'Subscriber ID override' in r and diff(r,o,'Subscriber ID override'):
            if mode not in ('DMR','DMR Tier III','P25','P25 Trunk'):
                if r['Subscriber ID override'].strip():raise ValueError('Subscriber ID override applies only to DMR or P25')
            else:
                limit=P25_ID_MAX if mode.startswith('P25') else 16776415
                value=num(r['Subscriber ID override'] or 0,0,limit,'Subscriber ID override')
                v[0x26]=(v[0x26]&0x7f)|(0x80 if value else 0)
                v[0x27:0x2a]=value.to_bytes(3,'big') if value else bytes.fromhex('001600')
        if t or mode not in ('FM','DMR'):
            kind=t[0] if t else next(k for k,x in KINDS.items() if x==mode)
            at=9 if t and t[4]&4 else 5
            header=bytearray(t[:at]) if t else bytearray([kind,255,0,0,0])
            if not o or convert or diff(r,o,'Name'):p16(header,2,check(name(v,0,16)))
            if mode=='SelCall' and (not o or convert):header[4]|=2
            if mode in ('POCSAG','AM','dPMR','P25 Trunk') and (not o or diff(r,o,'RX only')):header[4]&=~1
            elif not o or convert or diff(r,o,'RX only'):header[4]=(header[4]&~1)|(0 if ro else 1)
            p=bytearray(params(t)) if t else bytearray()
            def grow(size):
                if len(p)<size:p.extend(bytes(size-len(p)))
            if mode=='SelCall':
                assignment=r.get('SelCall banks','');txtext=r.get('SelCall TX bank','')
                if not o or convert or any(diff(r,o,k) for k in ('SelCall banks','SelCall TX bank')):
                    if assignment=='Inline':
                        if len(p)!=32:raise ValueError('Inline is available only for an existing inline record')
                    else:
                        ids=sequence(assignment,6,6);tx=num(txtext or 0,0,6,'SelCall TX bank')
                        if not ids or (tx and tx not in ids):raise ValueError('Assign at least one bank; TX bank must be selected or 0')
                        p=bytearray([4,sum(1<<(i-1) for i in ids),tx])
                if assignment=='Inline' and n in inrows and inrows[n]!=inold[n]:
                    p=bytearray(sel_encode(inrows[n],bytes(p),True))
                if not ro and v[0x18]!=0:
                    raise ValueError('SelCall transmit requires a native FM base record; use a new SelCall channel')
            if mode=='POCSAG' and (not o or any(diff(r,o,k) for k in ('RIC','Baud','Monitor all','Use RIC banks'))):
                if p and len(p) not in (5,51):raise ValueError('Unknown POCSAG tag layout')
                grow(5);p32(p,0,num(r.get('RIC') or 0,0,2097151,'RIC'));baud=num(r.get('Baud') or 1200,512,2400,'POCSAG baud')
                if baud not in (512,1200,2400):raise ValueError('POCSAG baud: 512, 1200 or 2400')
                p[4]=(p[4]&~0x63)| (0x40 if boolean(r.get('Use RIC banks') or 'No') else 0)|(0x20 if baud==512 else 2 if baud==2400 else 0)|(1 if boolean(r.get('Monitor all') or 'No') else 0)
            if mode=='P25':
                if not o or diff(r,o,'RX code') or diff(r,o,'TX code'):
                    grow(8)
                    rx=r.get('RX code') or '293';tx=r.get('TX code') or ('293' if rx.upper()=='F7E' else rx)
                    for k,val,offset in [('RX NAC',rx,1),('TX NAC',tx,3)]:
                        if not re.fullmatch(r'[0-9A-Fa-f]{1,3}',val):raise ValueError(k+': use 1–3 hexadecimal digits')
                        nac=int(val,16)
                        if nac==0xF7F or (k=='TX NAC' and nac==0xF7E):raise ValueError(k+': reserved NAC; F7E is receive only')
                        p16(p,offset,0x8000|nac)
                if not o or ('P25 squelch' in r and diff(r,o,'P25 squelch')):
                    grow(8); sq=r.get('P25 squelch') or 'Normal'
                    if sq not in ('Normal','Selective'):raise ValueError('P25 squelch: Normal or Selective')
                    p[0]=(p[0]&~3)|int(sq=='Selective')
            if mode=='NXDN' and (not o or any(diff(r,o,k) for k in ('RX code','TX code','NXDN rate'))):
                grow(5);rate=r.get('NXDN rate') or '9600'
                if rate not in ('4800','9600'):raise ValueError('NXDN rate 4800 or 9600')
                rx=num(r.get('RX code') or 0,0,63,'RX RAN');tx=num(r.get('TX code') or rx or 1,1,63,'TX RAN');p[0]=(p[0]&~4)|(4 if rate=='4800' else 0);p[1]=rx;p[2]=0 if tx==(rx or 1) else 128|tx
            if mode=='YSF' and (not o or diff(r,o,'RX code') or diff(r,o,'TX code')):
                grow(13);rx=num(r.get('RX code') or 0,0,127,'RX DG-ID');tx=num(r.get('TX code') or rx,0,127,'TX DG-ID');p[1]=rx;p[2]=0 if tx==rx else 128|tx
                if not o:p[3:13]=b'ALL       '
            if mode=='D-STAR' and (not o or any(diff(r,o,k) for k in ('URCALL','RPT1','RPT2'))):
                grow(24);vals=[(r.get(k) or '').strip().upper() for k in ('URCALL','RPT1','RPT2')]
                if bool(vals[1])!=bool(vals[2]):raise ValueError('RPT1 and RPT2 must both be set or both blank')
                for i,s in enumerate(vals):
                    if i and s:
                        m=re.fullmatch(r'([A-Z0-9]{1,6}) +([A-Z])',s)
                        if m:s=m[1].ljust(7)+m[2]
                        if len(s)!=8 or not re.fullmatch(r'[A-Z0-9]+ *[A-Z]',s):raise ValueError('D-STAR repeater route requires 8 characters including module')
                    if not re.fullmatch(r'[A-Z0-9/ ]{0,8}',s):raise ValueError('Invalid D-STAR callsign')
                    if not i and s in ('E','I','U'):s=s.rjust(8)
                    p[i*8:i*8+8]=s.encode().ljust(8,b' ')
            d[0x400+n-1]=bytes(header+p)
        out[a:a+56]=v;mark(out,n)
    for section,maximum,member,memax,limit in [('Zones',68,'Channel slots',1024,80),('RX Groups',76,'Contact slots',1024,32)]:
        rows=idx(model[section],maximum,section);oo=idx(old[section],maximum,section)
        if set(oo)-set(rows):raise ValueError(f'Deleting {section} is disabled')
        for n,r in rows.items():
            o=oo.get(n,{})
            if r==o:continue
            per=(80 if out[0x806f]<=4 else 16) if section=='Zones' else 32
            ids=sequence(r.get(member,''),memax,min(limit,per))
            valid=channels if section=='Zones' else contacts
            if any(x not in valid for x in ids):raise ValueError(f'{section} {n} has a missing member')
            if section=='Zones':
                a=0x8030+(n-1)*(16+per*2);size=16+per*2;out[0x8010+(n-1)//8]|=1<<((n-1)%8)
            else:
                if 0x1f00+n-1 in d:raise ValueError('Extended P25 group list editing is protected')
                a=0xad6a0+(n-1)*80;size=80;out[0xad620+n-1]=len(ids)+1
            v=bytearray(size);putname(v,0,16,r['Name'])
            for i,x in enumerate(ids):p16(v,16+2*i,x)
            out[a:a+size]=v
    rr=idx(model['APRS'],8,'APRS slot');oo=idx(old['APRS'],8,'APRS slot')
    if set(oo)-set(rr):raise ValueError('Deleting APRS configurations is disabled')
    for n,r in rr.items():
        o=oo.get(n,{})
        if r==o:continue
        a=0x1588+(n-1)*64;v=out[a:a+64] if o else bytearray(64)
        if not o or diff(r,o,'Name'):putname(v,0,8,r['Name'])
        if not o or diff(r,o,'SSID'):v[8]=num(r.get('SSID') or 0,0,15,'APRS SSID')
        for k,offset,lim in [('Latitude',9,90),('Longitude',12,180)]:
            if not o or diff(r,o,k):putcoord(v,offset,r.get(k) or 0,lim)
        for k,off in [('Path 1',15),('Path 2',22)]:
            if not o or diff(r,o,k):putpath(v,off,r.get(k,''))
        for k,off,default in [('Symbol table',29,'/'),('Symbol',30,'>')]:
            if not o or diff(r,o,k):
                c=r.get(k) or default
                if len(c)!=1 or not 32<=ord(c)<=126:raise ValueError('APRS symbol must be one printable ASCII character')
                v[off]=ord(c)
        if not o or diff(r,o,'Comment'):putname(v,31,23,r.get('Comment',''),True)
        if not o or diff(r,o,'TX MHz'):
            if r.get('TX MHz'):putfreq(v,55,r['TX MHz'])
            else:v[55:59]=bytes(4)
        if not o or any(diff(r,o,k) for k in ('300 baud','Fixed position','QSY','Silent','Ambiguity')):
            v[61]=(1 if boolean(r.get('300 baud')) else 0)|(2 if boolean(r.get('Fixed position')) else 0)|(4 if boolean(r.get('QSY')) else 0)|(8 if boolean(r.get('Silent')) else 0)|(num(r.get('Ambiguity') or 0,0,4,'APRS ambiguity')<<5)
        elif u16(v,62)==0x4152:v[61]=(v[61]&15)|(num(o['Ambiguity'],0,4,'APRS ambiguity')<<5)
        p16(v,62,0x4153);out[a:a+64]=v
    r=model['Background Paging'][0];o=old['Background Paging'][0]
    for k,key in [('Enabled',0x20),('Monitor all',0x23),('Repeat',0x24),('Smart watch',0x26)]:
        if diff(r,o,k):scalarset(key,boolean(r[k]))
    if diff(r,o,'Frequency MHz'):scalarset(0x21,hz(r['Frequency MHz']))
    if diff(r,o,'Baud'):
        baud=num(r['Baud'],512,2400,'Background baud')
        if baud not in (512,1200,2400):raise ValueError('Background baud: 512, 1200 or 2400')
        scalarset(0x22,baud)
    if diff(r,o,'Volume %'):scalarset(0x25,num(r['Volume %'],0,100,'Paging volume'))
    rr=idx(model['Paging RICs'],PAGER_SLOTS,'RIC slot');oo=idx(old['Paging RICs'],PAGER_SLOTS,'RIC slot')
    if set(rr)!=set(oo):raise ValueError('Keep all 60 RIC rows; disable unused slots')
    mask=sum(1<<i for i in range(3) if boolean(r.get(f'Bank {i+1}',o[f'Bank {i+1}'])))
    oldmask=sum(1<<i for i in range(3) if boolean(o[f'Bank {i+1}']))
    if rr!=oo or mask!=oldmask:
        if not old['_pagereditable']:raise ValueError('Unsupported paging bank or format record preserved; cannot edit')
        fmt=pager_formats_encode(rr)
        if len(fmt)>1:d[PAGER_FORMAT_KEY]=fmt
        else:d.pop(PAGER_FORMAT_KEY,None)
        expanded=PAGER_KEY in d or mask!=7 or any(rr[n]!=oo[n] for n in range(11,61)) or any(x.get('Label') for x in rr.values())
        if expanded:
            raw=paging_banks_encode(rr,mask)
            d[PAGER_KEY]=raw
            # Mirror first ten slots for an intentionally restored legacy firmware.
            for n in range(1,11):
                j=2+20*(n-1)
                scalarset(0x30+n-1,u32(raw,j) if mask&1 else PAGER_DISABLED)
                scalarset(0x40+n-1,raw[j+4])
        else:
            for n,row in rr.items():
                if n>10:continue
                prev=oo[n]
                if diff(row,prev,'RIC') or diff(row,prev,'Enabled'):
                    scalarset(0x30+n-1,num(row['RIC'],0,2097151,'RIC') if boolean(row['Enabled']) else PAGER_DISABLED)
                if diff(row,prev,'Sound') or diff(row,prev,'Repeat'):
                    scalarset(0x40+n-1,alert_encode(row['Sound'],row['Repeat']))
    rows=idx(model['Talkgroup Banks'],10,'bank slot');oo=idx(old['Talkgroup Banks'],10,'bank slot')
    if rows!=oo or any(r.get('Bank','0')!=och.get(n,{}).get('Bank','0') for n,r in channels.items()):
        if not old['_bankeditable']:raise ValueError('Legacy or unsupported bank store; preserved unchanged')
        raw=bytearray(673);raw[0]=1
        for n,r in rows.items():
            s=r['Name']
            if not re.fullmatch(r'[ -~]{1,15}',s) or s.strip()!=s:raise ValueError('Bank name: 1–15 printable ASCII characters')
            raw[1+16*(n-1):1+16*(n-1)+len(s)]=s.encode()
            members=bytearray(b'\x01');keys=set()
            for m in r.get('Members','').split(';'):
                if not m.strip():continue
                a=m.strip().split(':',2)
                if len(a)!=3 or a[0] not in ('G','P') or not re.fullmatch(r'[ -~]{1,15}',a[2]):raise ValueError('Bank members: G:91:Worldwide; P:123456:Name')
                k=num(a[1],1,16777215,'Bank ID')|(0x1000000 if a[0]=='G' else 0)
                if k in keys:raise ValueError('Duplicate bank member')
                keys.add(k);members+=struct.pack('<I',k)+a[2].encode().ljust(16,b'\0')
            if len(keys)>64:raise ValueError('64 entries maximum per bank')
            if len(members)>1:d[0xd1+n]=bytes(members)
            else:d.pop(0xd1+n,None)
        for n in range(1,11):
            if n not in rows:d.pop(0xd1+n,None)
        for n,r in channels.items():
            k=num(r.get('Bank') or 0,0,10,'Bank assignment')
            if k and (k not in rows or r['Mode']!='DMR'):raise ValueError('Banks may be assigned only to conventional DMR channels and existing bank slots')
            i=n-1;raw[161+i//2]|=k<<(4*(i%2))
        d[0xd1]=bytes(raw)
    for n,r in channels.items():
        if r['Mode']!='SelCall':continue
        o=och.get(n,{})
        changed=selrows!=selold or inrows.get(n)!=inold.get(n) or any(diff(r,o,k) for k in ('Mode','SelCall banks','SelCall TX bank','RX only'))
        if not changed:continue
        t=tag(d,n,out[addr(n):addr(n)+56]);p=params(t) if t else b''
        if len(p)==32:
            if sel_fields(p)['Type'] not in ('2-tone','5-tone'):raise ValueError(f'Channel {n}: invalid inline selective call')
        else:
            ids,tx=sel_assign(p)
            if ids=='Unsupported':raise ValueError(f'Channel {n}: unsupported selective call assignment')
            for i in sequence(ids,6,6):
                if i not in selrows or selrows[i]['Type'] not in ('2-tone','5-tone'):raise ValueError(f'Channel {n}: bank {i} must have valid tones')
            if int(tx) and not boolean(r.get('RX only') or 'Yes') and not boolean(selrows[int(tx)]['TX']):
                raise ValueError(f'Channel {n}: selected TX bank has TX disabled')
    teamrows=idx(model.get('TeamTrack',old['TeamTrack']),10,'TeamTrack slot')
    teamold=idx(old['TeamTrack'],10,'TeamTrack slot')
    if set(teamrows)!=set(teamold):raise ValueError('Keep all ten TeamTrack allowlist rows')
    slots=[];check_team=False
    for n,r in teamrows.items():
        if r==teamold[n]:
            k=scalar(orig,0x51+n-1,0)
        else:
            k=team_slot(r['Allowed channel']);scalarset(0x51+n-1,k);check_team=True
        if k:slots.append(k)
        if k in channels and k in och and any(diff(channels[k],och[k],field) for field in ('Mode','RX MHz','TX MHz','RX only')):check_team=True
    enabled=boolean(model['Radio'][0].get('TeamTrack') or 'No')
    if check_team or (enabled and model['Radio'][0].get('TeamTrack')!=old['Radio'][0]['TeamTrack']):
        if len(set(slots))!=len(slots):raise ValueError('TeamTrack: choose distinct channels')
        if enabled and not slots:raise ValueError('TeamTrack: select at least one permitted simplex FM channel')
        for k in slots:
            if k not in channels or not team_eligible(channels[k]):raise ValueError(f'TeamTrack channel {k}: must be a transmit-enabled amateur simplex FM memory')
    if d!=orig:kvwrite(out,d)
    return out
def firmware_version(info):
    # DM32's shim reports type 6 on R15/R16; known HandiHam build identifiers
    # distinguish it from another OpenUV380. No broad model-only acceptance.
    versions={'HHPAGER15-dirty':'R15','HHMSG16-dirty':'R16','HHRC1-dirty':'RC1','HHRC2-dirty':'RC2','HHRC2P-dirty':'RC2P'}
    if info.get('radio_type') not in (6,11) or info.get('git') not in versions:
        raise ValueError('Radio firmware is not a recognized HandiHam release. Reported build: '+str(info.get('git'))+' ('+str(info.get('build'))+'). No codeplug written. Use Flash firmware to install the verified DM32 RC2 application, then Read radio again. Details: '+str(info))
    return versions[info['git']]
def validate_target(b,version):
    state,d=kvread(b)
    if state not in ('valid','empty'):raise ValueError('Unknown or corrupt settings area: refusing radio write')
    if PAGER_FORMAT_KEY in d:
        if not pager_formats_view(d)[1]:raise ValueError('Invalid paging format record')
        if version!='RC2P':raise ValueError('Per-RIC message formats require RC2P firmware; upgrade before writing')
    if PAGER_KEY in d:
        if version not in ('RC2','RC2P'):raise ValueError('Expanded RIC banks require RC2 firmware; upgrade before writing')
        if not paging_banks_view(d)[2]:raise ValueError('Invalid expanded RIC banks')
    for n in range(1,1025):
        if not used(b,n):continue
        r=b[addr(n):addr(n)+56]
        t=tag(d,n,r)
        if t and t[0]==11:
            p=params(t)
            if len(p) not in (5,51) or p[4]&0x22==0x22 or p[4]&(0x9c if len(p)==5 else 0x80):
                raise ValueError(f'POCSAG channel {n} has invalid or unknown flags')
            if p[4]&0x40 and version not in ('RC2','RC2P'):raise ValueError('Shared RIC banks require RC2 firmware; upgrade before writing')
            if p[4]&0x20 and version not in ('RC1','RC2','RC2P'):
                raise ValueError(f'Channel {n} uses dedicated 512 bps; upgrade to RC1 before writing. R15/R16 support 512 only in background paging.')
def radio_open(port):
    if not re.fullmatch(r'COM\d+',port,re.I):raise ValueError('Select a Windows COM port')
    c=cps.open_cps(port,offset=0x700000)
    try:
        info=c.info()
        version=firmware_version(info)
        info['handiham_version']=version
        return c,info
    except BaseException:c.close();raise
def main():
    if len(sys.argv)>1 and sys.argv[1]=='firmware':
        import firmware_native
        return firmware_native.main(sys.argv[2:])
    a=argparse.ArgumentParser(); sub=a.add_subparsers(dest='cmd',required=True)
    for cmd,args in [('view',['image','json']),('apply',['image','json','out']),('blank',['image']),('read',['port','image','info']),('write',['port','baseline','desired','backup']),('ports',[]),('manage',['image','section','action','slots','out']),('import',['baseline','source','version','out']),('free',['image','section'])]:
        s=sub.add_parser(cmd)
        for x in args:s.add_argument(x)
    s=sub.add_parser('startup-text');s.add_argument('image');s.add_argument('json');s.add_argument('out')
    s=sub.add_parser('startup-preview');s.add_argument('image');s.add_argument('preview')
    s=sub.add_parser('startup-image');s.add_argument('image');s.add_argument('mode',choices=['set','reset']);s.add_argument('rgba');s.add_argument('out')
    sub.choices['import'].add_argument('--startup',action='store_true')
    x=a.parse_args()
    if x.cmd=='startup-text':
        b=read_img(x.image); lines=json.loads(pathlib.Path(x.json).read_text(encoding='utf-8-sig'))
        if len(lines)!=2:raise ValueError('Expected two boot text lines')
        for line,off in zip(lines,(0x7540,0x7550)):
            if line!=name(b,off,16):putname(b,off,16,line,allow_empty=True)
        pathlib.Path(x.out).write_bytes(b);return
    if x.cmd=='startup-preview':
        print(splash.preview(read_img(x.image),pathlib.Path(x.preview)));return
    if x.cmd=='startup-image':
        b=splash.edit(read_img(x.image),x.mode,pathlib.Path(x.rgba).read_bytes() if x.mode=='set' else None)
        pathlib.Path(x.out).write_bytes(b);return
    if x.cmd=='ports':
        from serial.tools.list_ports import comports
        print('\n'.join(p.device for p in comports()));return
    if x.cmd=='blank':pathlib.Path(x.image).write_bytes(blank());return
    if x.cmd=='view':pathlib.Path(x.json).write_text(json.dumps(view(read_img(x.image)),ensure_ascii=False),encoding='utf-8');return
    if x.cmd=='apply':pathlib.Path(x.out).write_bytes(replacement(read_img(x.image),json.loads(pathlib.Path(x.json).read_text(encoding='utf-8-sig'))));return
    if x.cmd in ('manage','import','free'):
        import record_manager as rm
        if x.cmd=='manage':
            b=rm.manage(read_img(x.image),x.section,x.action,[int(v) for v in x.slots.split(',') if v])
            pathlib.Path(x.out).write_bytes(b);print('Record changes validated.');return
        if x.cmd=='import':
            source=read_img(x.source)
            b=rm.import_codeplug(read_img(x.baseline),source,x.version)
            if x.startup:
                if x.version not in ('RC2','RC2P'):raise ValueError('Startup image transfer requires RC2 firmware')
                b=splash.copy_startup(b,source)
            pathlib.Path(x.out).write_bytes(b);print('Import validated; destination radio identity preserved.');return
        b=read_img(x.image);m=view(b);d=kvread(b)[1]
        if x.section not in rm.CAP:raise ValueError('Not a record table')
        existing={int(r['Slot']) for r in m[x.section]}
        free=[n for n in range(1,rm.CAP[x.section]+1) if n not in existing and not rm.occupied(b,x.section,n,d)]
        print(json.dumps(free));return
    c,info=radio_open(x.port)
    try:
        print('Connected: '+str(info),flush=True)
        # RC2 DM32 source enables SPLASH_IMAGE (color and fallback). Do not touch
        # the color sectors on older known firmware without that guarantee.
        regions=list(cps.REGIONS['radio'])
        if info['handiham_version'] in ('RC2','RC2P'):regions.append(splash.REGION)
        live=c.read_image(regions,block=256)
        if x.cmd=='read':
            pathlib.Path(x.image).write_bytes(live);pathlib.Path(x.info).write_text(json.dumps(info),encoding='utf-8');print('Read complete: '+info['handiham_version']);return
        base=read_img(x.baseline);want=read_img(x.desired);backup=pathlib.Path(x.backup)
        validate_target(want,info['handiham_version'])
        if info['handiham_version'] not in ('RC2','RC2P') and (want[splash.START:splash.END]!=base[splash.START:splash.END] or kvread(want)[1].get(splash.KEY)!=kvread(base)[1].get(splash.KEY)):
            raise ValueError('Startup image changes require RC2 firmware')
        if backup.exists():raise ValueError('Backup already exists')
        backup.write_bytes(live)
        # Never import another radio's settings or overwrite a changed radio. Preserve live VFO A.
        for lo,hi in regions:
            if not cps.same_but_vfo(live[lo:hi],base[lo:hi],lo):raise ValueError('Radio differs from read baseline. Read it again; no write made. Backup: '+str(backup))
        want[cps.VFO_A[0]:cps.VFO_A[1]]=live[cps.VFO_A[0]:cps.VFO_A[1]]
        if want[KV:KV+4096]!=live[KV:KV+4096] and cps.area_kept(want[KV:KV+4096],live[KV:KV+4096]):raise ValueError('Settings sector cannot be safely updated')
        c.write_image(want,regions,reboot=False,block=32,base=live,protect=cps.rfoundryboards.get('dm32'))
        back=c.read_image(regions,block=256)
        for lo,hi in regions:
            if not cps.same_but_vfo(back[lo:hi],want[lo:hi],lo):raise ValueError('Final verification differs; backup retained')
        print('Write verified. Restart radio if necessary. Backup: '+str(backup))
        pathlib.Path(x.baseline).write_bytes(back)
    finally:c.close()
if __name__=='__main__':
    try:main()
    except Exception as e:print('ERROR: '+str(e),file=sys.stderr);sys.exit(1)
