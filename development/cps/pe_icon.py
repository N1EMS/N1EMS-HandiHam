# SPDX-License-Identifier: MIT
"""Attach a standard resource-only .rsrc section to the existing PE32+ launcher."""
import struct
def add_icon(pe,ico):
    b=bytearray(pe);u16=lambda o:struct.unpack_from('<H',b,o)[0];u32=lambda o:struct.unpack_from('<I',b,o)[0]
    p=u32(0x3c);assert b[p:p+4]==b'PE\0\0';o=p+24
    assert u16(o)==0x20b and u32(o+112+16)==0
    n=u16(p+6);h=o+u16(p+20);new=h+n*40
    align=lambda x,a:(x+a-1)//a*a
    fa,sa=u32(o+36),u32(o+32)
    assert new+40<=u32(o+60) and b[new:new+40]==bytes(40)
    rva=align(max(u32(h+40*i+12)+max(u32(h+40*i+8),u32(h+40*i+16)) for i in range(n)),sa)
    start=align(len(b),fa)
    reserved,typ,count=struct.unpack_from('<HHH',ico);assert reserved==0 and typ==1 and count
    group=bytearray(struct.pack('<HHH',0,1,count));imgs={}
    for i in range(count):
        entry=ico[6+16*i:22+16*i];size,off=struct.unpack_from('<II',entry,8)
        imgs[i+1]={1033:ico[off:off+size]};group.extend(entry[:12]+struct.pack('<H',i+1))
    resources=bytearray()
    def alloc(n):
        pos=align(len(resources),4);resources.extend(bytes(pos-len(resources)+n));return pos
    def directory(tree):
        pos=alloc(16+8*len(tree));struct.pack_into('<HH',resources,pos+12,0,len(tree))
        for i,(k,v) in enumerate(sorted(tree.items())):
            if isinstance(v,dict):dest=directory(v)|0x80000000
            else:
                dest=alloc(16);data=alloc(len(v));resources[data:data+len(v)]=v
                struct.pack_into('<IIII',resources,dest,rva+data,len(v),0,0)
            struct.pack_into('<II',resources,pos+16+8*i,k,dest)
        return pos
    assert directory({3:imgs,14:{1:{1033:bytes(group)}}})==0
    size=len(resources);raw_size=align(size,fa)
    struct.pack_into('<8sIIIIIIHHI',b,new,b'.rsrc\0\0\0',size,rva,raw_size,start,0,0,0,0,0x40000040)
    struct.pack_into('<H',b,p+6,n+1);struct.pack_into('<I',b,o+8,u32(o+8)+raw_size)
    struct.pack_into('<I',b,o+56,align(rva+size,sa));struct.pack_into('<II',b,o+112+16,rva,size)
    b.extend(bytes(start-len(b)));b.extend(resources);b.extend(bytes(raw_size-size))
    return bytes(b)
