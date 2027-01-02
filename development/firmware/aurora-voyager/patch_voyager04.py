#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""UI-only patch. All radio/control/codec source remains untouched."""
from pathlib import Path
import sys
from patch_display import patch as base_patch, replace

TICKER=r'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
static bool ticker_active;
bool ui_voyager_ticker_active(void){return ticker_active;}
static void voyager_ticker(const radio_view_t *v,const ui_state_t *s,int y)
{
    const font_t *f=&font_8x16;
    char line[96]; sbuf_t b; sb_init(&b,line,sizeof line);
    for(uint8_t i=0;i<ui_recent_count();i++){
        const ui_recent_t *r=ui_recent_get(i);
        if(!r || r->out || r->mode!=v->ch.mode) continue;
        sb_str(&b,"Last ");if(r->name[0]){sb_str(&b,r->name);sb_str(&b,"  ");}
        sb_u32(&b,r->src,1);sb_str(&b,r->group?"  TG ":"  ID ");sb_u32(&b,r->dst,1);
        break;
    }
#if CONFIG_P25 || CONFIG_NXDN || CONFIG_YSF || CONFIG_M17 || CONFIG_DSTAR
    if(!line[0]){
        int i=classic_air_index(v);
        if(i>=0 && classic_recent[i].caller[0]){
            sb_str(&b,"Last ");sb_str(&b,classic_recent[i].caller);
            if(classic_recent[i].target[0]){sb_str(&b,"  ");sb_str(&b,classic_recent[i].target);}
        }
    }
#endif
    if(!line[0])return;
    int w=gfx_width()-16,tw=gfx_text_width(f,line);
    static uint32_t last_hash,started;
    uint32_t hash=2166136261u;
    for(const unsigned char *p=(const unsigned char*)line;*p;p++)hash=(hash^*p)*16777619u;
    if(hash!=last_hash){last_hash=hash;started=s->now_ms;}
    if(tw<=w){gfx_text(f,8,y,line,ui_col.dim);return;}
    ticker_active=true;
    uint32_t elapsed=s->now_ms-started;
    int travel=tw+32,offset=elapsed<1000u?0:(int)(((elapsed-1000u)/50u)%(uint32_t)travel);
    gfx_clip(8,y,w,f->h);
    gfx_text(f,8-offset,y,line,ui_col.dim);
    if(travel-offset<w)gfx_text(f,8+travel-offset,y,line,ui_col.dim);
    gfx_clip_off();
}
#endif
'''
TILES=r'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
static void voyager_tiles(const ui_list_t *l,int y,int bottom)
{
    int rows=(bottom-y>=195)?3:2,pitch=(bottom-y)/rows,w=gfx_width()/2;
    uint16_t page=(uint16_t)(rows*2);
    uint16_t top=(uint16_t)((l->focus/page)*page);
    if(l->top)*l->top=top;
    for(uint16_t i=top;i<l->count && i<top+page;i++){
        ui_item_t it={0};l->item(i,&it);
        int x=((i-top)%2)*w+3,ty=y+((i-top)/2)*pitch+2,cw=w-6;
        bool focus=i==l->focus;
        color_t fg=focus?ui_col.focus_fg:(it.flags&UI_ITEM_DIM)?ui_col.dim:ui_col.fg;
        color_t bg=focus?((it.flags&UI_ITEM_EDIT)?ui_col.warn:ui_col.focus):hh_card_color(1);
        gfx_round_fill(x,ty,cw,pitch-4,bg);
        const font_t *f=&font_8x16,*small=ui_layout.tiny;
        char key[2]={it.num,0},fit[64];
        if(it.num)gfx_text(small,x+4,ty+2,key,fg);
        const char *rest=wrap_line(f,it.label,cw-8,fit,sizeof fit);
        int ly=ty+3+small->h;
        gfx_text(f,x+4,ly,fit,fg);
        ly+=f->h;
        if(*rest && ly+f->h+(it.value[0]?small->h:0)<=ty+pitch-4){
            gfx_text_fit(f,rest,cw-8,fit,sizeof fit);gfx_text(f,x+4,ly,fit,fg);ly+=f->h;
        }
        if(it.value[0] && ly+small->h<=ty+pitch-4){
            gfx_text_fit(small,it.value,cw-8,fit,sizeof fit);gfx_text(small,x+4,ly,fit,fg);
        }
    }
    if(top)gfx_fill(gfx_width()-3,y,3,3,ui_col.dim);
    if(top+page<l->count)gfx_fill(gfx_width()-3,bottom-4,3,3,ui_col.dim);
}
#endif
'''
# Use only the owner's supplied emblem from the first transformation.
from patch_brand import DRAW
MARK='static const color_t ORANGE=RGB565(41,191,187);\n'+DRAW+r''' 
static int draw_wordmark(const font_t *f,int y)
{
    const char *s="HandiHam Voyager";
    gfx_text(f,(gfx_width()-gfx_text_width(f,s))/2,y,s,ui_col.fg);
    return f->h;
}
'''
PAGER_LIVE=r'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    if(voyager_style!=UI_STYLE_VOYAGER_AURORA && ui_style_available()){
        extern const char *hh_pager_status;
        int y=ui_draw_top(v,s,"POCSAG",NULL)+7, usable=gfx_width()-16;
        const font_t *big=FONT_LARGEST;
        if(big->h>32)big=&font_12x24;
        char buf[80],fit[64];sbuf_t b;
        if(!v->vfo){
            const char *rest=wrap_line(big,v->ch.name,usable,fit,sizeof fit);
            gfx_text(big,8,y,fit,ui_col.fg);y+=big->h;
            if(*rest){gfx_text_fit(big,rest,usable,fit,sizeof fit);gfx_text(big,8,y,fit,ui_col.fg);y+=big->h;}
        }
        sb_init(&b,buf,sizeof buf);sb_freq(&b,v->ch.rx_hz);
        const font_t *ff=gfx_text_width(big,buf)<=usable?big:&font_12x24;
        gfx_text(ff,8,y+5,buf,ui_col.fg);y+=ff->h+10;
        gfx_text_fit(&font_12x24,v->pager_on?"Pager RX":hh_pager_status,usable,fit,sizeof fit);
        gfx_text(&font_12x24,8,y,fit,v->pager_on?ui_col.rx:ui_col.warn);y+=30;
        sb_init(&b,buf,sizeof buf);
        if(v->pager_count){sb_str(&b,"CAP ");sb_u32(&b,v->pager_cap,1);}else sb_str(&b,"RX only");
        gfx_text(&font_8x16,8,y,buf,ui_col.dim);y+=22;
        const char *msg=v->pager_count?v->pager_text:"No activity yet";
        while(*msg && y+16<=ui_layout.hint_y){
            msg=wrap_line(&font_8x16,msg,usable,fit,sizeof fit);
            gfx_text(&font_8x16,8,y,fit,ui_col.fg);y+=16;
        }
        ui_draw_banner(s);ui_draw_bottom(s,s->locked?home_hint(v,s):"Hold OK: inbox");
        return;
    }
#endif
'''
DUAL_LIVE=r'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    /* Only idle dual watch gets the new pane arrangement. Live RX/TX,
     * encryption, VFO entry and compact modes keep their full donor views. */
    if(voyager_style!=UI_STYLE_VOYAGER_AURORA && ui_style_available() &&
       v->state==RS_IDLE && !s->entry && !s->home_compact_dual &&
       !s->dual.pane[0].rx && !s->dual.pane[1].rx &&
       !s->dual.pane[0].tx_voice_lock && !s->dual.pane[1].tx_voice_lock){
        int top=L->strip_h+4,ph=(L->hint_y-top-4)/2,usable=gfx_width()-16;
        for(int i=0;i<2;i++){
            const ui_dual_pane_t *p=&s->dual.pane[i];
            int y=top+i*(ph+4);
            char buf[64],fit[64];sbuf_t b;
            hh_panel(y,ph,hh_card_color(s->dual.sel==i?0:1),s->dual.sel==i?ui_col.chnum:ui_col.line);
            sb_init(&b,buf,sizeof buf);sb_str(&b,i?"B  ":"A  ");sb_str(&b,ui_mode_name(p->mode));
            sb_str(&b,p->busy?"  Busy":p->tx_hz?(s->dual.sel==i?"  PTT":""):"  RX only");
            gfx_text_fit(&font_8x16,buf,usable,fit,sizeof fit);gfx_text(&font_8x16,8,y+4,fit,ui_col.dim);
            gfx_text_fit(&font_12x24,p->vfo?"VFO":p->name,usable,fit,sizeof fit);
            gfx_text(&font_12x24,8,y+24,fit,ui_col.fg);
            sb_init(&b,buf,sizeof buf);sb_freq(&b,p->rx_hz);
            gfx_text(gfx_text_width(&font_12x24,buf)<=usable?&font_12x24:&font_8x16,8,y+52,buf,ui_col.fg);
            sb_init(&b,buf,sizeof buf);sb_str(&b,p->detail);
            if(p->target[0]){sb_str(&b,"  ");sb_str(&b,p->target);}
            gfx_text_fit(&font_8x16,buf,usable,fit,sizeof fit);
            if(ph>=102)gfx_text(&font_8x16,8,y+79,fit,ui_col.dim);
            hh_thin_meter(8,y+ph-8,usable,p->rssi_dbm);
        }
        ui_draw_banner(s);ui_draw_bottom(s,dual_hint(v,s));
        return;
    }
#endif
'''

DISPLAY_COMMIT=r''' 
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
static void voyager_commit_display(const uint8_t profile[4])
{
    /* Match the normal front-panel setting transaction. Navigation reads
     * the persisted style; applying only the renderer cache loses it. */
    static const uint8_t ids[]={UI_SET_CLASSIC_STYLE,UI_SET_THEME,UI_SET_LARGE_TEXT};
    for(unsigned i=0;i<sizeof ids;i++){
        if(ui_svc_setting_get(ids[i])!=profile[i+1])
            (void)ui_svc_setting_set(ids[i],profile[i+1]);
        ui_apply_setting(ids[i],profile[i+1]);
    }
}
#endif
'''

def patch(root):
    base_patch(root)
    p=root/'core/ui/ui_screens.c';s=p.read_text()
    a=s.index('// The mark: a hexagon with a skyline')
    b=s.index('#if CONFIG_SPLASH_IMAGE',a)
    s=s[:a]+MARK+'\n'+s[b:]
    s=replace(s,'const char *word = "HandiHam by N1EMS";','const char *word = "HandiHam Voyager";')
    s=replace(s,'gfx_text(wf, x0 + sw, y + (row_h - wf->h) / 2, "Radio", gfx_bpp() == 1 ? ui_col.fg : AMBER);\n\t\tgfx_text(wf, x0 + sw + gfx_text_width(wf, "Radio") + 1, y + (row_h - wf->h) / 2, "Foundry", ui_col.fg);','gfx_text(wf,x0+sw,y+(row_h-wf->h)/2,word,ui_col.fg);')
    s=replace(s,'// Voyager homes share the original live status strip', '#endif\n'+TICKER+'\n#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII\n// Voyager homes share the original live status strip')
    s=replace(s,'ui_layout.activity_y=y;ui_layout.activity_h=bottom-y;\n    if(ui_layout.activity_h>=2*label->h) draw_activity(v,s);','if(y<=bottom-label->h-2) voyager_ticker(v,s,bottom-label->h-2);')
    s=replace(s,'const ui_layout_t saved_layout=ui_layout;','ticker_active=false;\n    const ui_layout_t saved_layout=ui_layout;')
    s=replace(s,'void ui_draw_list(const radio_view_t *v, const ui_state_t *s, const ui_list_t *l)\n{',TILES+'\nvoid ui_draw_list(const radio_view_t *v, const ui_state_t *s, const ui_list_t *l)\n{')
    s=replace(s,'int y_end = list_bottom(s);\n\tint row_h = L->row_h;','''int y_end = list_bottom(s);
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    if(voyager_style!=UI_STYLE_VOYAGER_AURORA && ui_style_available() && l->grid && !l->body && l->count && y_end-y>=120) {
        voyager_tiles(l,y,y_end);ui_draw_banner(s);ui_draw_bottom(s,l->hint);return;
    }
#endif
    int row_h = L->row_h;''')
    # Activate live Voyager paging and dual-watch rendering, retaining dedicated safety states.
    s=replace(s,'static void hh_pager_home(const radio_view_t *v, const ui_state_t *s)\n{\n    const ui_layout_t *L = &ui_layout;\n    char buf[80]; sbuf_t b;\n    gfx_clear(ui_col.bg);','static void hh_pager_home(const radio_view_t *v, const ui_state_t *s)\n{\n    const ui_layout_t *L = &ui_layout;\n    char buf[80]; sbuf_t b;\n    gfx_clear(ui_col.bg);'+PAGER_LIVE)
    s=replace(s,'void ui_draw_home_dual(const radio_view_t *v, const ui_state_t *s)\n{\n\tconst ui_layout_t *L = &ui_layout;\n\tint w = gfx_width();\n\tgfx_clear(ui_col.bg);\n\tui_draw_top(v, s, NULL, NULL);','void ui_draw_home_dual(const radio_view_t *v, const ui_state_t *s)\n{\n\tconst ui_layout_t *L = &ui_layout;\n\tint w = gfx_width();\n\tgfx_clear(ui_col.bg);\n\tui_draw_top(v, s, NULL, NULL);'+DUAL_LIVE)
    p.write_text(s)
    p=root/'core/ui/ui_screens.h';s=p.read_text();s=replace(s,'void ui_visual_style_set(uint8_t style);','void ui_visual_style_set(uint8_t style);\n#if !CONFIG_UI_KAWAII\nbool ui_voyager_ticker_active(void);\n#endif');p.write_text(s)
    p=root/'core/ui/ui_app.c';s=p.read_text()
    s=replace(s,'l.grid = CONFIG_UI_KAWAII && (f->scr == SCR_HUB || f->scr == SCR_TOOLS || f->scr == SCR_SETTINGS);','l.grid = CONFIG_UI_COLOR && (f->scr == SCR_HUB || f->scr == SCR_TOOLS || f->scr == SCR_SETTINGS || f->scr == SCR_GROUP);')
    s=replace(s,'if (now - last_refresh >= (fast ? REFRESH_FAST_MS : REFRESH_MS)) {','''uint32_t interval=fast?REFRESH_FAST_MS:REFRESH_MS;
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    if(stack[sp].scr==SCR_HOME && ui_voyager_ticker_active())interval=100u;
#endif
    if(now-last_refresh>=interval){''');p.write_text(s)
    p=root/'core/ui/ui_app.c';s=p.read_text()
    if '#include "codeplug/codeplug_kv.h"' not in s:
        s=replace(s,'#include "codeplug/codeplug_modes.h"','#include "codeplug/codeplug_kv.h"\n#include "codeplug/codeplug_modes.h"')
    s=replace(s,'void ui_app_init(void)\n{',DISPLAY_COMMIT+'\nvoid ui_app_init(void)\n{')
    anchor='for (uint8_t i = 0; i < sizeof ui_ids; i++)\n\t\tui_apply_setting(ui_ids[i], ui_svc_setting_get(ui_ids[i]));'
    s=replace(s,anchor,anchor+r"""
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    /* CPS-injected display profile; do not write to RF calibration or other settings. */
    uint8_t profile[4];
    if(codeplug_kv_get(0x8001u,profile,sizeof profile)==4 &&
       profile[0]==1 && profile[1]>=UI_STYLE_VOYAGER &&
       profile[1]<=UI_STYLE_VOYAGER_AURORA && profile[2]<UI_THEME_COUNT &&
       profile[3]<=1){
        voyager_commit_display(profile);
    }
#endif
""")
    p.write_text(s)
    p=root/'core/ui/ui_menus.c';s=p.read_text();s=replace(s,'TRN(TITLE_MESSAGES, "Messages"), TRN(TITLE_RECENT, "Recent"),','TRN(TITLE_MESSAGES, "Messages"), TRX(VOYAGER_LAST_HEARD, "Last Heard"),');p.write_text(s)
if __name__=='__main__':patch(Path(sys.argv[1]))
