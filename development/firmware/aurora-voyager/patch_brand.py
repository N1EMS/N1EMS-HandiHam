#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Embed supplied HandiHam artwork in the application splash, including flash entry."""
from pathlib import Path
import struct,sys
ASSET=Path(__file__).resolve().parents[1]/'assets/handiham-brand565.bin'
DRAW=r'''// HandiHam's supplied radio-and-caduceus emblem, 128x128 RGB565 palette + packed nibbles.
#include "voyager_brand_asset.h"
static void draw_mark(int cx,int cy,int r)
{
    // Fit the square emblem inside the previous mark's footprint.
    // Fixed black background preserves the original outline in every color theme.
    const int edge=r*173/100;
    if(edge<=0)return;
    const int left=cx-edge/2,top=cy-edge/2;
    const bool mono=gfx_bpp()==1;
    for(int y=0;y<edge;y++){
        unsigned sy=(unsigned)y*128u/(unsigned)edge;
        for(int x=0;x<edge;x++){
            unsigned sx=(unsigned)x*128u/(unsigned)edge;
            unsigned n=sy*128u+sx;
            unsigned index=(hh_brand_pixels[n/2u] >> ((n&1u)?0u:4u)) & 15u;
            color_t c=hh_brand_palette[index];
            if(mono){
                unsigned light=(c>>11)*2u+((c>>5)&63u)*3u+(c&31u);
                c=light>=155u?ui_col.fg:ui_col.bg;
            }
            gfx_pixel(left+x,top+y,c);
        }
    }
}
'''
def header():
    data=ASSET.read_bytes()
    if len(data)!=8224:raise ValueError('Unexpected emblem asset length')
    p=struct.unpack('<16H',data[:32])
    rows=['    '+','.join(f'0x{x:02x}' for x in data[i:i+32])+',' for i in range(32,len(data),32)]
    return '/* Supplied HandiHam emblem; no dynamic allocation. */\nstatic const color_t hh_brand_palette[16]={'+','.join(f'0x{x:04x}' for x in p)+'};\nstatic const uint8_t hh_brand_pixels[8192]={\n'+'\n'.join(rows)+'\n};\n'
def verify_entry(root):
    entry=(root/'core/stubentry/stub_entry.c').read_text()
    a=entry.index('static void show_banner(void)')
    b=entry.index('static bool on_air',a)
    banner=entry[a:b]
    assert 'ui_draw_splash(' in banner and 'gfx_flush();' in banner
    assert banner.index('ui_draw_splash(')<banner.index('gfx_flush();')
    a=entry.index('void stub_entry_service(void)')
    service=entry[a:]
    assert service.index('show_banner();')<service.index('s->enter_stub(enter_addr);')
def verify_mark(s):
    # Fail closed: only one definition, and it is byte-identical to the approved
    # emblem renderer. Both portrait and compact splash branches call it.
    if s.count('static void draw_mark(')!=1 or s.count(DRAW)!=1:
        raise ValueError('Unapproved splash emblem renderer')
    a=s.index('void ui_draw_splash(')
    b=s.index('// --- Home ---',a)
    splash=s[a:b]
    if splash.count('draw_mark(')!=2:
        raise ValueError('Unexpected splash routing; no candidate exported')
    if 'mark_color(' in s or 'Voyager navigation mark' in s:
        raise ValueError('Retired emblem renderer still present')
    if 'const char *word = "HandiHam Voyager";' not in splash:
        raise ValueError('Unexpected built-in splash wordmark')
def patch(root):
    verify_entry(root)
    p=root/'core/ui/ui_screens.c'
    verify_mark(p.read_text())
    p.with_name('voyager_brand_asset.h').write_text(header())
    print('PASS: only the approved HandiHam emblem is present; startup/flash splash handoff unchanged.')
if __name__=='__main__':patch(Path(sys.argv[1]))
