#!/usr/bin/env python3
"""Link-test the simulator ABI and exercise real patched storage accessor."""
import subprocess, tempfile, unittest, sys, re
from pathlib import Path
from patch_scan_host import patch

DECL='void codeplug_voyager_extra_priority(uint16_t index,uint16_t extra[2]);'
SIGNATURE=DECL[:-1]
def compile_c(root,files):
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-I',str(root),*[str(f) for f in files],'-o',str(root/'test')],check=True)
    subprocess.run([str(root/'test')],check=True)

def stub_test(root):
    # Compile the actual added simulator function (not a mock copy) with a
    # caller in a separate translation unit, exactly the ABI of scan_start.
    s=(root/'tests/host/sim/codeplug_copy_stub.c').read_text()
    assert s.count(SIGNATURE)==1
    body=s[s.index(SIGNATURE):];body=body[:body.index('}')+1]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);(p/'codeplug').mkdir()
        (p/'codeplug/codeplug.h').write_text('#include <stdint.h>\n'+DECL+'\n')
        (p/'stub.c').write_text('#include "codeplug/codeplug.h"\n'+body)
        (p/'caller.c').write_text('#include "codeplug/codeplug.h"\n#include <assert.h>\nint main(void){uint16_t extra[2]={65535,7};codeplug_voyager_extra_priority(0,extra);assert(!extra[0]&&!extra[1]);return 0;}\n')
        compile_c(p,[p/'caller.c',p/'stub.c'])

def storage_test(root):
    s=(root/'core/codeplug/codeplug.c').read_text()
    a=s.index(SIGNATURE);b=s.index('\nbool codeplug_zone(',a)
    code=s[a:b]
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        (p/'test.c').write_text(r'''
#include <stdint.h>
#include <assert.h>
#include <string.h>
static uint16_t zone_count=2;
static uint8_t zone_slot[]={4,67};
static int locked, size=4, calls;
static uint16_t key_seen;
static uint8_t value[]={0x02,0x00,0x00,0x04};
static void storage_lock(void){assert(!locked);locked=1;}
static void storage_unlock(void){assert(locked);locked=0;}
static uint16_t le16(const uint8_t *p){return p[0]|((uint16_t)p[1]<<8);}
static int codeplug_kv_get(uint16_t key,void *buf,uint16_t max){
 assert(!locked && max==4);calls++;key_seen=key;
 if(size>0)memcpy(buf,value,size>max?max:size);
 return size;
}
'''+code+r'''
int main(void){
 uint16_t x[2]={9,9};
 codeplug_voyager_extra_priority(0,x);
 assert(key_seen==0x8104 && x[0]==2 && x[1]==1024 && !locked);
 codeplug_voyager_extra_priority(1,x);
 assert(key_seen==0x8143 && x[0]==2 && x[1]==1024 && !locked);
 codeplug_voyager_extra_priority(2,x);
 assert(!x[0]&&!x[1]&&calls==2&&!locked);
 for(int n=-1;n<=6;n++)if(n!=4){size=n;x[0]=x[1]=9;codeplug_voyager_extra_priority(0,x);assert(!x[0]&&!x[1]&&!locked);}
 return 0;
}
''')
        compile_c(p,[p/'test.c'])
    print('PASS: simulator ABI; physical slot lookup, endianness, invalid index and malformed/missing KV.')

class Test(unittest.TestCase):
    def test_stub_link(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            for path,content in [('tests/host/sim/codeplug_copy_stub.c','/* host fixture */\n'),('core/codeplug/codeplug.h',DECL),('core/codeplug/codeplug.c',SIGNATURE+' {}')]:
                p=root/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
            patch(root);stub_test(root)
            with self.assertRaises(ValueError):patch(root)

if __name__=='__main__':
    root=Path(sys.argv[1]);stub_test(root);storage_test(root)
