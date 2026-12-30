# SPDX-License-Identifier: MIT
"""RC2.2 transactional physical-record management. Keep opaque fields intact."""
import copy
import cps_native as c

CAP={'Channels':1024,'Contacts':1024,'Zones':68,'RX Groups':76,'APRS':8,'Talkgroup Banks':10,'Paging RICs':60,'Selective Call':6,'TeamTrack':10,'DTMF Contacts':63}
FIXED={'Paging RICs','Selective Call','TeamTrack'}
def fail(msg):raise ValueError(msg)
def empty_r(r,sec):
    return (r['Enabled']=='No' if sec=='Paging RICs' else r['Type']=='Disabled' if sec=='Selective Call' else r['Allowed channel']=='None' if sec=='TeamTrack' else False)
def fresh(r,sec):
    z=copy.deepcopy(r)
    if sec=='Paging RICs':z.update(Enabled='No',RIC='',Label='',Sound=c.SOUNDS[0],Repeat='Default',**{k:c.PAGER_FORMATS[0] for k in c.PAGER_FORMAT_FIELDS})
    elif sec=='Selective Call':z=dict(Slot=r['Slot'],**c.sel_fields(b''))
    elif sec=='TeamTrack':z['Allowed channel']='None'
    return z
def dims(b,sec,n):
    if sec=='Channels':return c.addr(n),56
    if sec=='Contacts':return 0xa7620+(n-1)*24,24
    if sec=='Zones':
        size=176 if b[0x806f]<=4 else 48
        return 0x8030+(n-1)*size,size
    if sec=='RX Groups':return 0xad6a0+(n-1)*80,80
    if sec=='APRS':return 0x1588+(n-1)*64,64
    if sec=='DTMF Contacts':return c.DTMF_BASE+(n-1)*32,32
def occupied(b,sec,n,d):
    if sec=='Channels':return c.used(b,n) or 0x400+n-1 in d or 0xb00+n-1 in d
    if sec=='Zones':return bool(b[0x8010+(n-1)//8]&(1<<((n-1)%8))) or 0x1d00+n-1 in d or 0x1e00+n-1 in d
    if sec=='RX Groups':return b[0xad620+n-1] not in (0,255) or 0x1f00+n-1 in d
    if sec=='Contacts':return b[dims(b,sec,n)[0]] not in (0,255)
    if sec in ('APRS','DTMF Contacts'):return b[dims(b,sec,n)[0]] not in (0,255)
    return False
def bit(b,off,n,yes):
    a=off+(n-1)//8;mask=1<<((n-1)%8);b[a]=(b[a]|mask) if yes else (b[a]&~mask)
def set_record(b,sec,n,raw,extra=None):
    a,size=dims(b,sec,n)
    # Zones need zero-filled members (including zone layout marker).
    b[a:a+size]=raw if raw is not None else (bytes(size) if sec=='Zones' and size==176 else b'\xff'*size)
    if sec=='Channels':bit(b,c.bank(n),((n-1)%128)+1,raw is not None)
    elif sec=='Zones':bit(b,0x8010,n,raw is not None)
    elif sec=='RX Groups':b[0xad620+n-1]=extra if raw is not None else 0
def bankval(raw,n):
    return (raw[161+(n-1)//2]>>(4*((n-1)%2)))&15
def setbank(raw,n,value):
    i=161+(n-1)//2;s=4*((n-1)%2);raw[i]=(raw[i]&~(15<<s))|(value<<s)
def remap_kv(d,base,mapping):
    old={n:d.get(base+n-1) for n in mapping}
    for n in mapping:d.pop(base+n-1,None)
    for n,to in mapping.items():
        if to and old[n] is not None:d[base+to-1]=old[n]
def clear_tx(b,d,n):
    a=c.addr(n);b[a+0x33]|=4;k=0x400+n-1
    if k in d:
        t=bytearray(d[k])
        if len(t)<5:fail('Unsupported channel tag; cannot safely inhibit TX')
        t[4]&=~1;d[k]=bytes(t)
def update_refs(b,d,sec,mapping,model):
    def remap(n):return mapping.get(n,n)
    if sec=='Channels':
        for z in model['Zones']:
            n=int(z['Slot']);a,size=dims(b,'Zones',n);vals=[remap(int(x)) for x in z['Channel slots'].split(',') if x];vals=[x for x in vals if x]
            b[a+16:a+size]=bytes(size-16)
            for i,x in enumerate(vals):c.p16(b,a+16+2*i,x)
        for k,v in list(d.items()):
            if 0x1e00<=k<0x1e44:
                if len(v)!=2:fail('Unsupported zone-priority record')
                new=remap(c.u16(v,0))
                if new:d[k]=new.to_bytes(2,'little')
                else:d.pop(k)
            elif 0x400<=k<0x800 and len(v)>=5 and v[4]&4:
                if len(v)<9:fail('Unsupported fallback tag')
                n=c.u16(v,5);new=remap(n)
                if n and not new:fail('A surviving channel uses the selected channel as a fallback. Reassign its fallback before deletion.')
                if new!=n:w=bytearray(v);c.p16(w,5,new);d[k]=bytes(w)
            elif 0x100<=k<0x200 and len(v)>=12:
                n=c.u16(v,8);new=remap(n)
                if n and not new:fail('A system uses the selected channel as a fallback. Reassign it before deletion.')
                if new!=n:w=bytearray(v);c.p16(w,8,new);d[k]=bytes(w)
        for k in range(0x51,0x5b):
            if k in d:d[k]=remap(c.scalar(d,k,0)).to_bytes(4,'little')
        if not any(c.scalar(d,k,0) for k in range(0x51,0x5b)) and c.scalar(d,0x50,0):d[0x50]=bytes(4)
        if 0xd1 in d:
            raw=bytearray(d[0xd1]);vals={n:bankval(raw,n) for n in mapping}
            for n in mapping:setbank(raw,n,0)
            for n,to in mapping.items():
                if to:setbank(raw,to,vals[n])
            d[0xd1]=bytes(raw)
        if b[0x6000:0x6004]==b'LUCZ':b[0x6004:0x604a]=bytes(70)
    elif sec in ('Contacts','RX Groups','APRS'):
        off,wide={'Contacts':(0x2e,2),'RX Groups':(0x2b,1),'APRS':(0x2d,1)}[sec]
        for n in range(1,1025):
            if not c.used(b,n):continue
            a=c.addr(n)+off;old=int.from_bytes(b[a:a+wide],'little');new=remap(old)
            if new!=old:
                b[a:a+wide]=new.to_bytes(wide,'little')
                if not new and sec in ('Contacts','RX Groups'):clear_tx(b,d,n)
        if sec=='Contacts':
            for z in model['RX Groups']:
                n=int(z['Slot']);a,size=dims(b,'RX Groups',n)
                old=[int(x) for x in z['Contact slots'].split(',') if x];new=[remap(x) for x in old];new=[x for x in new if x]
                extra=d.get(0x1f00+n-1)
                if extra and (new!=old or any(remap(c.u16(extra,i))!=c.u16(extra,i) for i in range(2,len(extra)-1,2))):
                    fail('Extended P25 RX group references a selected contact; edit that extended group with its original editor first.')
                if new==old:continue
                b[a+16:a+size]=bytes(size-16);b[0xad620+n-1]=len(new)+1
                for i,x in enumerate(new):c.p16(b,a+16+2*i,x)
    elif sec=='Zones' and b[0x6000:0x6004]==b'LUCZ':b[0x6004:0x604a]=bytes(70)
def order_map(slots,selected,action):
    dest=list(slots);sel=set(selected)
    if action=='up':
        for i in range(1,len(dest)):
            if dest[i] in sel and dest[i-1] not in sel:dest[i-1],dest[i]=dest[i],dest[i-1]
    else:
        for i in range(len(dest)-2,-1,-1):
            if dest[i] in sel and dest[i+1] not in sel:dest[i+1],dest[i]=dest[i],dest[i+1]
    return {old:new for new,old in zip(slots,dest) if old!=new}
def manage(image,section,action,selected):
    if section not in CAP:fail('This section has fixed radio-wide fields.')
    if action not in ('delete','duplicate','up','down','renumber'):fail('Unknown record action')
    b=bytearray(image);m=c.view(b);state,d=c.kvread(b);orig=dict(d)
    if state not in ('valid','empty'):fail('Unknown or damaged settings: structural editing refused')
    rows={int(x['Slot']):x for x in m[section]}
    ids=sorted(set(int(x) for x in selected))
    if action!='renumber' and (not ids or any(n not in rows for n in ids)):fail('Select existing records first.')
    if section=='Paging RICs' and not m['_pagereditable'] or section=='Selective Call' and not m['_seleditable'] or section=='Talkgroup Banks' and not m['_bankeditable']:fail('Unsupported store; protected from editing.')
    if section=='Channels' and not m['_bankeditable']:fail('Unknown channel-bank format; structural editing refused.')
    # Fixed tables and talkgroup banks use the ordinary validated encoder.
    if section in FIXED and action=='renumber':fail('Fixed banks cannot be renumbered; use Move up or Move down.')
    if section in FIXED or section=='Talkgroup Banks':
        if section=='TeamTrack' and action=='duplicate':fail('TeamTrack channels must be unique. Select a different channel.')
        if section=='Talkgroup Banks':
            if action=='delete':
                for n in ids:rows.pop(n)
                for r in m['Channels']:
                    if int(r['Bank']) in ids:r['Bank']='0'
            else:
                mp=order_map(sorted(rows),ids,action) if action in ('up','down') else {n:i for i,n in enumerate(sorted(rows),1) if n!=i} if action=='renumber' else {}
                if action=='duplicate':
                    free=[n for n in range(1,11) if n not in rows]
                    if len(free)<len(ids):fail('No free talkgroup bank slots')
                    for n,to in zip(ids,free):
                        r=copy.deepcopy(rows[n]);r['Slot']=str(to);rows[to]=r
                else:
                    rows={mp.get(n,n):dict(r,Slot=str(mp.get(n,n))) for n,r in rows.items()}
                    for r in m['Channels']:r['Bank']=str(mp.get(int(r['Bank']),int(r['Bank'])))
            m[section]=[rows[n] for n in sorted(rows)]
            return c.replacement(b,m)
        if section=='Selective Call' and action=='delete':
            for r in m['Channels']:
                if r['Mode']!='SelCall' or r['SelCall banks']=='Inline':continue
                if r['SelCall banks']=='Unsupported':fail('Unsupported selective-call assignment')
                old=[int(x) for x in r['SelCall banks'].split(',') if x]
                left=[x for x in old if x not in ids]
                if old!=left:
                    if not left:fail('A channel has no other selective-call bank. Reassign or delete that channel first.')
                    r['SelCall banks']=','.join(map(str,left))
                    if int(r['SelCall TX bank'] or 0) in ids:r['SelCall TX bank']='0';r['RX only']='Yes'
        if action=='delete':
            for n in ids:rows[n]=fresh(rows[n],section)
        elif action=='duplicate':
            reserved=set(ids)
            for n in ids:
                candidates=[j for j,r in rows.items() if empty_r(r,section) and j not in reserved and (section!='Paging RICs' or (j-1)//20==(n-1)//20)]
                if not candidates:fail('No unused slot in this bank')
                to=min(candidates);reserved.add(to);r=copy.deepcopy(rows[n]);r['Slot']=str(to);rows[to]=r
        else:
            mp={}
            chunks=[list(range(a,a+20)) for a in (1,21,41)] if section=='Paging RICs' else [sorted(rows)]
            for slots in chunks:mp.update(order_map(slots,ids,action))
            rows={mp.get(n,n):dict(r,Slot=str(mp.get(n,n))) for n,r in rows.items()}
            if section=='Selective Call':
                for r in m['Channels']:
                    if r['Mode']=='SelCall' and r['SelCall banks']!='Inline':
                        if r['SelCall banks']=='Unsupported':fail('Unsupported selective-call assignment')
                        r['SelCall banks']=','.join(map(str,sorted(mp.get(int(x),int(x)) for x in r['SelCall banks'].split(',') if x)))
                        t=int(r['SelCall TX bank'] or 0);r['SelCall TX bank']=str(mp.get(t,t))
        m[section]=[rows[n] for n in sorted(rows)]
        if section=='TeamTrack' and not any(r['Allowed channel']!='None' for r in rows.values()):m['Radio'][0]['TeamTrack']='No'
        return c.replacement(b,m)
    # Raw record movement preserves hidden bytes. Unsupported hidden rows never overwritten.
    families={'Channels':(0x400,0xb00),'Zones':(0x1d00,0x1e00),'RX Groups':(0x1f00,)}.get(section,())
    if section=='Zones' and any(0x1d00+n-1 in d for n in ids):fail('Unsupported zone mode tag: protected.')
    if action=='delete':mp={n:0 for n in ids}
    elif action in ('up','down'):mp=order_map(sorted(rows),ids,action)
    elif action=='renumber':
        mp={n:i for i,n in enumerate(sorted(rows),1) if n!=i}
        if any(to not in rows and occupied(b,section,to,d) for to in mp.values()):fail('Hidden record prevents renumbering')
    else:
        free=[n for n in range(1,CAP[section]+1) if n not in rows and not occupied(b,section,n,d)]
        if len(free)<len(ids):fail('No free record slots')
        mp=dict(zip(ids,free))
    if not mp:return b
    if section=='Zones' and any(0x1d00+n-1 in d for n in mp):fail('Unsupported zone mode record')
    saved={n:(bytes(b[dims(b,section,n)[0]:sum(dims(b,section,n))]),b[0xad620+n-1] if section=='RX Groups' else None) for n in mp}
    if action!='duplicate':
        for n in mp:set_record(b,section,n,None)
        for base in families:remap_kv(d,base,mp)
    else:
        for base in families:
            for n,to in mp.items():
                if base+n-1 in d:d[base+to-1]=d[base+n-1]
    for n,to in mp.items():
        if to:set_record(b,section,to,*saved[n])
    if action!='duplicate':update_refs(b,d,section,mp,m)
    elif section=='Channels' and 0xd1 in d:
        raw=bytearray(d[0xd1])
        for n,to in mp.items():setbank(raw,to,bankval(raw,n))
        d[0xd1]=bytes(raw)
    if d!=orig:c.kvwrite(b,d)
    if c.view(b)['_kv'] not in ('valid','empty'):fail('Invalid output settings')
    return b

def import_codeplug(live,source,version):
    """Replace documented programming records only, retaining device identity and calibration."""
    if len(live)!=c.SPAN or len(source)!=c.SPAN:fail('Expected complete DM32 flat image')
    lstate,ld=c.kvread(live);sstate,sd=c.kvread(source)
    if lstate not in ('valid','empty') or sstate not in ('valid','empty'):fail('Unknown or corrupt settings area')
    sv=c.view(source);lv=c.view(live)
    if not sv['_pagereditable'] or not sv['_bankeditable'] or not sv['_seleditable']:fail('Unsupported source settings format')
    c.validate_target(source,version)
    # All source programming records, including physical channel bitmaps. Retain unrelated vendor/device ranges.
    b=bytearray(live)
    ranges=[(0xf8,0xfa),(0x1588,0x1788),(c.DTMF_BASE,c.DTMF_BASE+63*32),(0x6000,0x604a),(0x8010,0x8030+68*176),(0xa7620,0xa7620+1024*24),(0xad620,0xad6a0+76*80)]
    ranges += [(c.bank(n),c.bank(n)+16+128*56) for n in range(1,1025,128)]
    for lo,hi in ranges:b[lo:hi]=source[lo:hi]
    # Source programming-related KV families only; radio-wide identity, device settings and opaque live keys untouched.
    def managed(k):
        return k in range(1,7) or k in (0xd0,0xd1,c.PAGER_KEY,c.PAGER_FORMAT_KEY,c.SELKEY) or 0xd2<=k<=0xdb or 0x20<=k<=0x5a or 0x100<=k<0xa00 or 0xb00<=k<0x2000
    merged={k:v for k,v in ld.items() if not managed(k)}
    merged.update({k:v for k,v in sd.items() if managed(k)})
    # Preserve unknown source records by rejecting if they could be needed but not understood.
    # Identity fields and radio-wide mode settings are intentionally live-owned.
    if merged!=ld:c.kvwrite(b,merged)
    c.validate_target(b,version)
    bv=c.view(b)
    for sec in ('Channels','Contacts','Zones','RX Groups','DTMF Contacts','APRS','Paging RICs','Background Paging','Talkgroup Banks','Selective Call','Inline SelCall','TeamTrack'):
        if bv[sec]!=sv[sec]:fail('Import verification differs in '+sec)
    if bv['Radio'][0]['Callsign']!=lv['Radio'][0]['Callsign'] or bv['Radio'][0]['DMR ID']!=lv['Radio'][0]['DMR ID'] or bv['Radio'][0]['P25 Unit ID']!=lv['Radio'][0]['P25 Unit ID']:fail('Live identity changed unexpectedly')
    return b
