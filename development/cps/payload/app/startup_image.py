# SPDX-License-Identifier: MIT
"""DM32 RadioFoundry splash assets (codeplug-settings.md). No image library required."""
import struct, zlib
from collections import Counter

KEY=0x2000
START=0xB000
SIZE=12+32+8192
END=START+SIZE
REGION=(START,END)
MAGIC=b'RFB1'
ERASED=b'\xff'*SIZE

def rgb565(r,g,b):
    return (int(r*31/255+.5)<<11)|(int(g*63/255+.5)<<5)|int(b*31/255+.5)

def rgb(v):
    return (round((v>>11)*255/31),round(((v>>5)&63)*255/63),round((v&31)*255/31))

def pack(rgba):
    if len(rgba)!=128*128*4: raise ValueError('Expected 128 by 128 RGBA image')
    # Average 2x2 samples with alpha weighting for the theme-colored fallback.
    pixels=[tuple(rgba[i:i+4]) for i in range(0,len(rgba),4)]
    lum=lambda p: .2126*p[0]+.7152*p[1]+.0722*p[2]
    coverage=sum(p[3] for p in pixels)
    invert=any(p[3]<255 for p in pixels) and sum(lum(p)*p[3] for p in pixels)<coverage*127.5
    gray=bytearray(1024)
    for y in range(64):
        for x in range(64):
            ps=[pixels[(2*y+dy)*128+2*x+dx] for dy in (0,1) for dx in (0,1)]
            shade=sum(((255-lum(p)) if invert else lum(p))*p[3]/65025 for p in ps)/4
            n=y*64+x
            gray[n//4]|=int(shade*3+.5)<<(6-2*(n%4))
    source=[rgb565(*(c*p[3]/255 for c in p[:3])) for p in pixels]
    counts=Counter(source)
    colors={v:rgb(v) for v in counts}
    def box(vals):
        spans=[max(colors[v][i] for v in vals)-min(colors[v][i] for v in vals) for i in range(3)]
        axis=spans.index(max(spans)); weight=sum(counts[v] for v in vals)
        return vals,axis,weight,spans[axis]*weight
    boxes=[box(list(counts))]
    while len(boxes)<16:
        boxes.sort(key=lambda b:b[3],reverse=True)
        vals,axis,weight,score=boxes[0]
        if not score:break
        boxes.pop(0); vals.sort(key=lambda v:colors[v][axis])
        split=1; sub=counts[vals[0]]
        while split<len(vals)-1 and sub<weight/2:
            sub+=counts[vals[split]];split+=1
        boxes.extend((box(vals[:split]),box(vals[split:])))
    boxes.sort(key=lambda b:b[2],reverse=True)
    color=bytearray(8224); indexes={}
    for i,(vals,_,weight,_) in enumerate(boxes):
        for v in vals:indexes[v]=i
        mean=[sum(colors[v][a]*counts[v] for v in vals)/weight for a in range(3)]
        struct.pack_into('<H',color,2*i,rgb565(*mean))
    for n,v in enumerate(source):color[32+n//2]|=indexes[v]<<(0 if n%2 else 4)
    return bytes(gray),bytes(color)

def record(gray,color):
    if len(gray)!=1024 or len(color)!=8224:raise ValueError('Invalid startup image size')
    return MAGIC+struct.pack('<II',zlib.crc32(gray),zlib.crc32(color))+color

def decode(b,d):
    gray=d.get(KEY)
    raw=bytes(b[START:END])
    if gray is not None and len(gray)!=1024:return 'Unknown startup record (preserved)',None,None
    if raw==ERASED:return ('Grayscale image',gray,None) if gray else ('Default logo and text',None,None)
    if raw[:4]!=MAGIC:return 'Unknown color record (preserved)',gray,None
    if gray and raw==record(gray,raw[12:]):return 'Color image (16 colors)',gray,raw[12:]
    return ('Grayscale image (color CRC invalid)' if gray else 'Default logo and text (stale color record)'),gray,None

def edit(b,mode,rgba=None):
    import cps_native as c
    state,d=c.kvread(b)
    if state not in ('valid','empty'):raise ValueError('Unknown or corrupt settings area; startup image preserved')
    status,_,_=decode(b,d)
    if status.startswith('Unknown'):raise ValueError(status)
    out=bytearray(b); old=dict(d)
    if mode=='set':
        gray,color=pack(rgba);d[KEY]=gray;out[START:END]=record(gray,color)
    elif mode=='reset':
        d.pop(KEY,None)
        if out[START:START+4]==MAGIC:out[START:END]=ERASED
    else:raise ValueError('Invalid startup image action')
    if d!=old:c.kvwrite(out,d)
    return out

def copy_startup(live,source):
    import cps_native as c
    ls,ld=c.kvread(live);ss,sd=c.kvread(source)
    if ls not in ('valid','empty') or ss not in ('valid','empty'):raise ValueError('Unsupported settings area')
    for b,d in ((live,ld),(source,sd)):
        if decode(b,d)[0].startswith('Unknown'):raise ValueError('Unknown startup asset; not overwritten')
    out=bytearray(live); old=dict(ld)
    if KEY in sd:ld[KEY]=sd[KEY]
    else:ld.pop(KEY,None)
    out[START:END]=source[START:END]
    out[0x7540:0x7560]=source[0x7540:0x7560]
    if old!=ld:c.kvwrite(out,ld)
    return out

def preview(b,path):
    import cps_native as c
    status,gray,color=decode(b,c.kvread(b)[1])
    if not gray:
        path.unlink(missing_ok=True)
        return status
    palette=[rgb(struct.unpack_from('<H',color,2*i)[0]) for i in range(16)] if color else [(i*85,)*3 for i in range(4)]
    data=bytearray()
    for y in reversed(range(128)):
        for x in range(128):
            if color:
                n=y*128+x; i=(color[32+n//2]>>(0 if n%2 else 4))&15
            else:
                n=(y//2)*64+x//2;i=(gray[n//4]>>(6-2*(n%4)))&3
            data.extend(reversed(palette[i]))
    path.write_bytes(struct.pack('<2sIHHI',b'BM',54+len(data),0,0,54)+struct.pack('<IiiHHIIiiII',40,128,128,1,24,0,len(data),0,0,0,0)+data)
    return status
