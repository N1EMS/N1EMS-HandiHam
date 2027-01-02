"""Compile and exercise the actual patched scan engine on the host."""
from pathlib import Path
import subprocess, tempfile, sys, shutil

def run(root):
    root=Path(root).resolve()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        (p/'radio').mkdir();(p/'codeplug').mkdir()
        shutil.copy(root/'core/radio/scan.h',p/'radio/scan.h')
        (p/'codeplug/codeplug.h').write_text('#define CODEPLUG_ZONE_MAX 80\n')
        (p/'config.h').write_text('#define CONFIG_SCAN 1\n')
        (p/'test.c').write_text(r'''
#include "radio/scan.h"
#include <assert.h>
#include <stdio.h>
static bool allow(uint16_t pos,void *ctx){return !( *(unsigned*)ctx & (1u<<pos));}
int main(void){
    scan_t s={0};scan_cfg_t cfg={.priority=true};
    unsigned mask=0;
    scan_begin(&s,SCAN_ZONE,&cfg,0);
    s.watch=true;s.priority_pos=0;s.priority_extra[0]=5;s.priority_extra[1]=6;
    s.since_priority=2;
    int expected[]={0,1,2,4,3,1,0,2,3,5,1,2};
    for(unsigned i=0;i<sizeof(expected)/sizeof(*expected);i++)assert(scan_next_pos(&s,6,allow,&mask)==expected[i]);
    scan_nuisance_pos(&s,4);
    for(int i=0;i<40;i++)assert(scan_next_pos(&s,6,allow,&mask)!=4);
    mask=(1u<<1)|(1u<<2)|(1u<<3);int seen=0;
    for(int i=0;i<20;i++){int n=scan_next_pos(&s,6,allow,&mask);assert(n==0||n==5);seen|=1<<n;}
    assert(seen==33);
    mask=63;assert(scan_next_pos(&s,6,allow,&mask)==-1);
    scan_begin(&s,SCAN_ZONE,&cfg,0);mask=0;s.priority_pos=0;s.since_priority=2;
    assert(scan_next_pos(&s,6,allow,&mask)==0);
    assert(scan_next_pos(&s,6,allow,&mask)==1);
    assert(scan_next_pos(&s,6,allow,&mask)==2);
    assert(scan_next_pos(&s,6,allow,&mask)==0);
    puts("PASS: three weighted priorities, nuisance skip, all-priority fallback, legacy scan");
}
''')
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-I',d,str(root/'core/radio/scan.c'),str(p/'test.c'),'-o',str(p/'test')],check=True)
        subprocess.run([str(p/'test')],check=True)
if __name__=='__main__':run(sys.argv[1])
