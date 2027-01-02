#!/usr/bin/env python3
"""Build gate: test actual patched idle renderer with real DM32 logical viewport.
Called after UI patching, before C-SKY compilation. Host stubs enforce bounds,
verify screen routing and confirm the complete frequency is drawn.
"""
from pathlib import Path
import re,sys,tempfile,subprocess
from test_display import STUB, MAIN

def check(root, check_board=True):
    screens=(root/'core/ui/ui_screens.c').read_text()
    # Test the code actually inserted into the target source, not a second implementation.
    a=re.search(r'bool ui_style_available\(void\)\{[^{}]+\}',screens)
    assert a, 'Voyager viewport gate absent'
    start=screens.index('static bool voyager_header_active;')
    end=screens.index('\n#endif\n\nstatic void draw_home(',start)
    renderer=screens[start:end]
    assert 'voyager_ticker(v,s,' in renderer, 'Final ticker hook absent'
    wrapper=screens[screens.index('void ui_draw_home('):]
    assert 'if (voyager_home(v,s)) { ui_layout=saved_layout; return; }' in wrapper[:800]
    # No fixed panel width must remain in the live Voyager routines.
    assert 'gfx_width()!=240' not in renderer and 'gfx_height()!=320' not in renderer
    # The board supplies 240x320 minus the explicit 10/10/5/5 build insets.
    if check_board:
        display=(root/'boards/dm32/display_dm32.c').read_text()
        assert re.search(r'#define\s+PANEL_W\s+240u?\b',display)
        assert re.search(r'#define\s+PANEL_H\s+320u?\b',display)
        gfx=(root/'core/ui/gfx.c').read_text()
        assert 'vw = width - disp->inset_left - disp->inset_right;' in gfx
        assert 'vh = height - disp->inset_top - disp->inset_bottom;' in gfx
    stubs=STUB.replace('static void draw_activity(const radio_view_t*v,const ui_state_t*s){(void)v;(void)s;assert(ui_layout.activity_y+ui_layout.activity_h==ui_layout.hint_y);}',
        'static void voyager_ticker(const radio_view_t*v,const ui_state_t*s,int y){(void)v;(void)s;assert(y>=0 && y+16<=ui_layout.hint_y);}')
    stubs=stubs.replace("RS_TX,RADIO_MODE", "RS_TX,RS_TX_DENIED,RADIO_MODE").replace("int bg,dim,fg;", "int bg,dim,fg,hint_bg,line;").replace("bool entry,monitor,hotspot", "bool am,entry,monitor,hotspot").replace("int state,channel_number;", "int state,channel_number,rssi_dbm;").replace("struct{bool on;}dual;", "struct{bool on;int rx;}dual; bool locked,no_battery; unsigned clock_source,clock_min,clock_offset,battery_pct,unread; const char *toast; uint32_t pager_alert_id,pager_alert_seen;").replace('(void)n;char s[20];snprintf(s,sizeof s,"%u",v);','char s[20];snprintf(s,sizeof s,"%0*u",n,v);').replace("y+f->h<=ui_layout.hint_y","y+f->h<=viewport_h").replace("static bool freq_seen;","static bool freq_seen, alert_seen, ric_seen, payload_seen;").replace('if(!strcmp(s,"146.52000"))freq_seen=true;', 'if(!strcmp(s,"146.52000"))freq_seen=true;if(!strcmp(s,"ALERT")){alert_seen=true;assert(c==RGB565(255,213,102));}if(!strcmp(s,"RIC 13001  F:0"))ric_seen=true;if(!strcmp(s,"TEST PAGE"))payload_seen=true;')
    stubs=stubs.replace("static bool freq_seen", "#define RGB565(r,g,b) (((r)<<16)|((g)<<8)|(b))\nstatic bool freq_seen")
    stubs=stubs.replace("RADIO_MODE_POCSAG=7","RADIO_MODE_FM=0,RADIO_MODE_DMR=1,RADIO_MODE_POCSAG=7").replace("hint_bg,line;","hint_bg,line,warn;").replace("struct{int sys;}t3;", "struct {bool active,codec,rx_privacy_blocked;int state;struct{bool emergency,encrypted,gps_valid,group;uint32_t dst;char dst_name[24];}call;}dmr;struct{int sys;}t3;")
    stubs+=r"""
#define CONFIG_DMR 1
enum {RDMR_RX=1,RDMR_RX_OTHER=2};
static void sb_target(sbuf_t*b,uint32_t id,bool priv,const char*name){(void)priv;sb_u32(b,id,1);sb_str(b,name);}

#define CONFIG_VOLUME_BAR 1
#define UI_DUAL_NONE 255
#define CODEPLUG_KIND_NONE 0
enum {UI_THEME_DARK,UI_THEME_LIGHT,UI_THEME_NIGHT};
static int ui_theme;
typedef int color_t;
static unsigned ui_strip_draws,ui_hint_draws;
static bool ticker_active;
static void sb_chr(sbuf_t*b,char c){char tmp[]={c,0};sb_str(b,tmp);}
static unsigned hh_local_minute(unsigned m,unsigned off){return (m+off)%1440;}
static void gfx_fill(int x,int y,int w,int h,int c){(void)c;assert(x>=0&&y>=0&&w>0&&h>0&&x+w<=viewport_w&&y+h<=viewport_h);}
static void gfx_rect(int x,int y,int w,int h,int c){gfx_fill(x,y,w,h,c);}
static void gfx_hline(int x,int y,int w,int c){gfx_fill(x,y,w,1,c);}
static void ui_draw_hint(const char *t,bool toast){(void)t;(void)toast;}
static const char *codeplug_kind_name(int k){(void)k;return "P25";}
static const char *ui_mode_name(int m){(void)m;return "FM";}
typedef struct {uint32_t id,cap,received_ms;uint8_t function;bool unread,truncated;char text[144];} hh_page_t;
static hh_page_t stored={.id=1,.cap=13001,.unread=true,.text="TEST PAGE"};
static bool hh_inbox_get_id(uint32_t id,hh_page_t *p){if(id!=stored.id)return false;*p=stored;return true;}
"""
    app=(root/'core/ui/ui_app.c').read_text()
    begin=app.index('static bool voyager_page_update(')
    end=app.index('\n#endif',begin)
    state=app[begin:end]
    main=MAIN.replace('v.state=RS_RX;assert(!voyager_home(&v,&s));v.state=RS_IDLE;s.scanning=true;assert(!voyager_home(&v,&s));','v.state=RS_RX;assert(voyager_home(&v,&s));v.state=RS_IDLE;s.scanning=true;assert(voyager_home(&v,&s));v.ch.mode=RADIO_MODE_DMR;v.dmr.active=true;v.dmr.state=RDMR_RX;v.state=RS_RX;assert(voyager_home(&v,&s));v.dmr.state=RDMR_RX_OTHER;assert(voyager_home(&v,&s));v.dmr.call.emergency=true;assert(!voyager_home(&v,&s));v.dmr.call.emergency=false;v.dmr.call.encrypted=true;assert(!voyager_home(&v,&s));v.dmr.call.encrypted=false;v.state=RS_TX;assert(!voyager_home(&v,&s));v.state=RS_IDLE;v.ch.mode=RADIO_MODE_FM;').replace(' return 0;',r"""
 s.scanning=false;voyager_style=UI_STYLE_VOYAGER_FIRE;freq_seen=false;assert(voyager_home(&v,&s)&&!freq_seen);voyager_style=UI_STYLE_VOYAGER_LARGE;s.battery_pct=100;s.clock_source=1;s.clock_min=754;v.rssi_dbm=-78;
 assert(voyager_page_update(&s,1,true));assert(s.pager_alert_id==1);
 ui_voyager_frame_begin();assert(voyager_page_alert(&v,&s));
 assert(voyager_header_active && alert_seen && ric_seen && payload_seen);
 v.state=RS_TX;assert(!voyager_page_alert(&v,&s));v.state=RS_TX_DENIED;assert(!voyager_page_alert(&v,&s));v.state=RS_IDLE;
 assert(!voyager_page_update(&s,1,true));s.pager_alert_id=0;assert(!voyager_page_update(&s,1,true));assert(!voyager_page_alert(&v,&s));
 stored.id=2;assert(voyager_page_update(&s,2,true));assert(voyager_page_alert(&v,&s));
 voyager_style=UI_STYLE_VOYAGER_AURORA;assert(!voyager_page_alert(&v,&s));voyager_style=UI_STYLE_VOYAGER_LARGE;
 assert(voyager_page_alert(&v,&s));s.dual.on=true;assert(voyager_page_alert(&v,&s));s.dual.on=false;
 stored.unread=false;assert(!voyager_page_alert(&v,&s));assert(voyager_page_update(&s,2,false));assert(!s.pager_alert_id);
 assert(!voyager_page_update(&s,0,false));stored.id=3;stored.unread=true;assert(voyager_page_update(&s,3,true));
 s.locked=true;assert(voyager_page_alert(&v,&s));s.locked=false;
 return 0;""")
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)
        (path/'route.c').write_text(stubs+'\n'+a.group(0)+'\n'+renderer+'\n'+state+'\n'+main)
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-function',str(path/'route.c'),'-o',str(path/'route')],check=True)
        subprocess.run([str(path/'route')],check=True)
    print('PASS: patched firmware renderer activates on 220x310 DM32 logical viewport; full panel, real page identity, alert text, bounds, TX deferral, read/dismiss and Aurora fallback checked.')
if __name__=='__main__':check(Path(sys.argv[1]), '--ui-only' not in sys.argv)
