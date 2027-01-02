# SPDX-License-Identifier: MIT
import subprocess,tempfile,pathlib,unittest
from patch_display import RENDER, STYLE_AVAILABLE
STUB=r'''
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#define CONFIG_UI_COLOR 1
#define CONFIG_UI_KAWAII 0
#define CONFIG_DUAL_WATCH 1
#define CONFIG_AIR 1
#define CONFIG_DMR_TRUNK 1
#define CONFIG_P25 1
#define CONFIG_NXDN 1
enum {UI_STYLE_VOYAGER=4,UI_STYLE_VOYAGER_LARGE,UI_STYLE_VOYAGER_AURORA,UI_STYLE_VOYAGER_FIRE};
enum {RS_IDLE,RS_RX,RS_TX,RADIO_MODE_POCSAG=7,CODEPLUG_KIND_POCSAG=7,RADIO_MODE_P25=8,RADIO_MODE_NXDN=9};
typedef struct {int w,h;} font_t;
static const font_t font_12x24={12,24},font_8x16={8,16},font_16x32={16,32};
#define FONT_LARGEST (&font_16x32)
typedef struct {int strip_h,hint_y,talk_y,activity_y,activity_h;const font_t *medium;} ui_layout_t;
static ui_layout_t ui_layout={24,296,0,0,0,&font_12x24};
static struct {int bg,dim,fg;} ui_col;
static unsigned voyager_style=UI_STYLE_VOYAGER;
typedef struct {bool entry,monitor,hotspot,aprs_tx,tx_auto,am_unavailable,bcast_fault,vfo,temporary;int state,channel_number;
char zone_name[20]; struct {int mode,kind,rx_hz;bool rx_only;char name[32];} ch;
struct{int sys;}t3;struct{int trunk;}p25,nxdn;} radio_view_t;
typedef struct {bool entry,scanning,large_text,home_no_zone,label_first;struct{bool on;}dual;} ui_state_t;
typedef struct {char *s;size_t n;} sbuf_t;
static void sb_init(sbuf_t*b,char*s,size_t n){b->s=s;b->n=n;s[0]=0;}
static void sb_str(sbuf_t*b,const char*s){strncat(b->s,s,b->n-strlen(b->s)-1);}
static void sb_u32(sbuf_t*b,unsigned v,int n){(void)n;char s[20];snprintf(s,sizeof s,"%u",v);sb_str(b,s);}
static void sb_freq(sbuf_t*b,int hz){char x[24];snprintf(x,sizeof x,"%d.%05d",hz/1000000,hz%1000000/10);sb_str(b,x);}
static int viewport_w=220,viewport_h=310,pixel_depth=4;
static int gfx_width(void){return viewport_w;}static int gfx_height(void){return viewport_h;}static int gfx_bpp(void){return pixel_depth;}
static int gfx_text_width(const font_t*f,const char*s){return f->w*(int)strlen(s);}
static void gfx_clear(int c){(void)c;}
static bool freq_seen;
static int gfx_text(const font_t*f,int x,int y,const char*s,int c){(void)c;assert(x>=0&&y>=0&&x+gfx_text_width(f,s)<=viewport_w&&y+f->h<=ui_layout.hint_y);if(!strcmp(s,"146.52000"))freq_seen=true;return x+gfx_text_width(f,s);}
static void gfx_text_fit(const font_t*f,const char*s,int w,char*out,size_t n){size_t len=strlen(s),max=w/f->w;if(len>max)len=max;if(len>n-1)len=n-1;memcpy(out,s,len);out[len]=0;}
static const char *wrap_line(const font_t*f,const char*p,int w,char*out,size_t n){gfx_text_fit(f,p,w,out,n);return p+strlen(out);}
static int ui_draw_top(const radio_view_t*v,const ui_state_t*s,const char*a,const char*b){(void)v;(void)s;(void)a;(void)b;return 24;}
static const char *mode_word(const radio_view_t*v){(void)v;return "FM";}
static void hh_signal(const radio_view_t*v,int y){(void)v;assert(y>=0&&y+7<=ui_layout.hint_y);}
static void draw_talk(const radio_view_t*v,bool first){(void)v;(void)first;assert(ui_layout.talk_y+ui_layout.medium->h<=ui_layout.hint_y);}
static void draw_activity(const radio_view_t*v,const ui_state_t*s){(void)v;(void)s;assert(ui_layout.activity_y+ui_layout.activity_h==ui_layout.hint_y);}
static void ui_draw_banner(const ui_state_t*s){(void)s;}
static void ui_draw_bottom(const ui_state_t*s,const char*h){(void)s;(void)h;}
static const char *home_hint(const radio_view_t*v,const ui_state_t*s){(void)v;(void)s;return "Menu";}
'''
MAIN=r'''
int main(void){
 radio_view_t v={0};ui_state_t s={0};v.ch.rx_hz=146520000;v.channel_number=1;strcpy(v.zone_name,"Fire");strcpy(v.ch.name,"LEEDS GRETNA FIRE");v.ch.rx_only=true;
 assert(ui_style_available());
 assert(voyager_home(&v,&s)&&freq_seen);
 viewport_w=240;viewport_h=320;freq_seen=false;assert(voyager_home(&v,&s)&&freq_seen);
 viewport_w=220;viewport_h=310;freq_seen=false;assert(voyager_home(&v,&s)&&freq_seen);
 pixel_depth=1;assert(!voyager_home(&v,&s));pixel_depth=4;
 viewport_w=160;viewport_h=128;assert(!voyager_home(&v,&s));viewport_w=220;viewport_h=310;
 voyager_style=UI_STYLE_VOYAGER_LARGE;freq_seen=false;assert(voyager_home(&v,&s)&&freq_seen);
 voyager_style=UI_STYLE_VOYAGER_AURORA;assert(!voyager_home(&v,&s));
 voyager_style=UI_STYLE_VOYAGER;s.dual.on=true;assert(!voyager_home(&v,&s));s.dual.on=false;
 v.ch.mode=RADIO_MODE_POCSAG;assert(!voyager_home(&v,&s));v.ch.mode=0;
 v.state=RS_RX;assert(!voyager_home(&v,&s));v.state=RS_IDLE;s.scanning=true;assert(!voyager_home(&v,&s));
 return 0;
}
'''
class TestDisplay(unittest.TestCase):
    def test_idle_layout_and_fallback(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d);(p/'display.c').write_text(STUB+STYLE_AVAILABLE+'\n'+RENDER+MAIN)
            subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror',str(p/'display.c'),'-o',str(p/'test')],check=True)
            subprocess.run([str(p/'test')],check=True)
if __name__=='__main__':unittest.main()
