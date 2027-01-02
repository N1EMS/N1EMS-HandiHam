#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Guarded DM32 color-UI changes. Never operate on the original donor."""
import sys,pathlib
def replace(s,old,new):
    if s.count(old)!=1: raise ValueError('Unsupported source anchor: '+old[:95])
    return s.replace(old,new,1)
STYLE_AVAILABLE="bool ui_style_available(void){return gfx_width()>=200 && gfx_height()>=300 && gfx_bpp()!=1;}"
RENDER=r'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
// Voyager homes share the original live status strip, RSSI source and alert
// overlays. Only the ordinary idle channel view changes; call, dual watch,
// pager, VFO entry and fault views retain their dedicated renderers.
static bool voyager_home(const radio_view_t *v, const ui_state_t *s)
{
    if (voyager_style == UI_STYLE_VOYAGER_AURORA || !ui_style_available() || s->entry || v->state!=RS_IDLE || v->monitor ||
        v->hotspot || v->aprs_tx || v->tx_auto || v->am_unavailable ||
        v->bcast_fault || v->vfo || v->temporary || s->scanning) return false;
#if CONFIG_DMR_TRUNK
    if (v->t3.sys) return false;
#endif
#if CONFIG_P25
    if (v->ch.mode==RADIO_MODE_P25 && v->p25.trunk) return false;
#endif
#if CONFIG_NXDN
    if (v->ch.mode==RADIO_MODE_NXDN && v->nxdn.trunk) return false;
#endif
#if CONFIG_DUAL_WATCH
    if(s->dual.on) return false;
#endif
#if CONFIG_AIR
    if(v->ch.mode==RADIO_MODE_POCSAG || v->ch.kind==CODEPLUG_KIND_POCSAG) return false;
#endif
    const bool xl=voyager_style==UI_STYLE_VOYAGER_LARGE || s->large_text;
    const font_t *name=xl ? FONT_LARGEST : &font_12x24;
    if(name->h>32)name=&font_12x24;
    const font_t *freq=name;
    const font_t *label=&font_8x16;
    const int w=gfx_width();
    const int bottom=ui_layout.hint_y;
    if (bottom-ui_layout.strip_h < 2*name->h+freq->h+3*label->h+40) return false;
    char line[64],buf[64]; sbuf_t b;
    gfx_clear(ui_col.bg);
    int y=ui_draw_top(v,s,NULL,NULL)+5;
    sb_init(&b,buf,sizeof buf); sb_str(&b,"CH "); sb_u32(&b,v->channel_number,1);
    if (!s->home_no_zone && v->zone_name[0]) {sb_str(&b,"  "); sb_str(&b,v->zone_name);}
    gfx_text_fit(label,buf,w-16,line,sizeof line); gfx_text(label,8,y,line,ui_col.dim);
    y+=label->h+6;
    const char *p=v->ch.name;
    for(int n=0;n<2 && *p;n++) {
        if(n==1) {gfx_text_fit(name,p,w-16,line,sizeof line); p="";}
        else p=wrap_line(name,p,w-16,line,sizeof line);
        gfx_text(name,8,y,line,ui_col.fg); y+=name->h;
    }
    y+=6;
    sb_init(&b,buf,sizeof buf); sb_freq(&b,v->ch.rx_hz);
    // Frequency is never shortened. Fall back to a smaller complete number.
    if(gfx_text_width(freq,buf)>w-16) freq=&font_12x24;
    gfx_text(freq,8,y,buf,ui_col.fg); y+=freq->h+4;
    sb_init(&b,buf,sizeof buf);sb_str(&b,mode_word(v));sb_str(&b,"  MHz");
    if(v->ch.rx_only) sb_str(&b,"  RX ONLY");
    gfx_text_fit(label,buf,w-16,line,sizeof line);gfx_text(label,8,y,line,ui_col.dim);
    y+=label->h+6;
    hh_signal(v,y);y+=13;
    ui_layout.talk_y=y;ui_layout.medium=label;
    if(y+label->h<=bottom) draw_talk(v,s->label_first);
    y+=label->h+3;
    ui_layout.activity_y=y;ui_layout.activity_h=bottom-y;
    if(ui_layout.activity_h>=2*label->h) draw_activity(v,s);
    ui_draw_banner(s);ui_draw_bottom(s,home_hint(v,s));
    return true;
}
#endif

'''
def patch(root):
    files={}
    def get(f):
        p=root/'core/ui'/f
        return p.read_text()
    def put(f,s):files[f]=s
    s=get('ui_svc.h');put('ui_svc.h',replace(s,'UI_STYLE_FACTORY, UI_STYLE_COUNT','UI_STYLE_FACTORY, UI_STYLE_VOYAGER, UI_STYLE_VOYAGER_LARGE, UI_STYLE_VOYAGER_AURORA, UI_STYLE_COUNT'))
    s=get('ui_screens.h');s=replace(s,'#if CONFIG_UI_KAWAII\nbool ui_style_available(void);\nvoid ui_visual_style_set(uint8_t style);','#if CONFIG_UI_COLOR\nbool ui_style_available(void);\nvoid ui_visual_style_set(uint8_t style);\n#endif\n#if CONFIG_UI_KAWAII');put('ui_screens.h',s)
    s=get('ui_screens.c')
    s=replace(s,'#define centered_home() false\n#endif','#define centered_home() false\n#if CONFIG_UI_COLOR\nstatic uint8_t voyager_style=UI_STYLE_VOYAGER;\n/* gfx_width/height are the logical viewport, not physical panel dimensions. DM32 is 220x310 with the bezel insets. */\n'+STYLE_AVAILABLE+'\nvoid ui_visual_style_set(uint8_t style){voyager_style=(style>=UI_STYLE_VOYAGER && style<UI_STYLE_COUNT)?style:UI_STYLE_VOYAGER;}\n#endif\n#endif')
    s=replace(s,'static void draw_home(const radio_view_t *v, const ui_state_t *s)\n{',RENDER+'static void draw_home(const radio_view_t *v, const ui_state_t *s)\n{')
    anchor='if (v->ch.mode == RADIO_MODE_POCSAG || v->ch.kind == CODEPLUG_KIND_POCSAG) { hh_pager_home(v, s); return; }\n#endif'
    s=replace(s,anchor,anchor+'\n#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII\n    if (voyager_home(v,s)) return;\n#endif')
    # Ensure layout restored for custom renderer in every palette, including high contrast.
    s=replace(s,'void ui_draw_home(const radio_view_t *v, const ui_state_t *s)\n{','void ui_draw_home(const radio_view_t *v, const ui_state_t *s)\n{\n#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII\n    const ui_layout_t saved_layout=ui_layout;\n    if (voyager_home(v,s)) { ui_layout=saved_layout; return; }\n#endif')
    # Only wrapper invokes custom renderer; avoid duplicate paths and explicitly exclude dual/pager at entry.
    s=replace(s,anchor+'\n#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII\n    if (voyager_home(v,s)) return;\n#endif',anchor)
    put('ui_screens.c',s)
    s=get('ui_app.c')
    s=replace(s,'#if CONFIG_UI_KAWAII\n    if (sp == 0)',' #if CONFIG_UI_COLOR\n    if (sp == 0)')
    s=replace(s,'#if CONFIG_UI_KAWAII\n\t\t\t\t\t  UI_SET_CLASSIC_STYLE, UI_SET_HOME_NAME_FIRST,','#if CONFIG_UI_COLOR\n\t\t\t\t\t  UI_SET_CLASSIC_STYLE,\n#endif\n#if CONFIG_UI_KAWAII\n\t\t\t\t\t  UI_SET_HOME_NAME_FIRST,')
    s=replace(s,'#if CONFIG_UI_KAWAII\n\tcase UI_SET_CLASSIC_STYLE:\n\t\tui_visual_style_set((uint8_t)v);\n\t\tbreak;','#if CONFIG_UI_COLOR\n\tcase UI_SET_CLASSIC_STYLE:\n\t\tui_visual_style_set((uint8_t)v);\n\t\tbreak;\n#endif\n#if CONFIG_UI_KAWAII')
    put('ui_app.c',s)
    s=get('ui_svc_storage.c')
    s=replace(s,'#if CONFIG_UI_KAWAII\n\tcase UI_SET_CLASSIC_STYLE:\n\t\tsettings_read(&st);\n\t\treturn st.classic_style < UI_STYLE_COUNT ? st.classic_style : UI_STYLE_PINK;','#if CONFIG_UI_COLOR\n\tcase UI_SET_CLASSIC_STYLE:\n\t\tsettings_read(&st);\n#if CONFIG_UI_KAWAII\n\t\treturn st.classic_style < UI_STYLE_COUNT ? st.classic_style : UI_STYLE_PINK;\n#else\n\t\treturn st.classic_style>=UI_STYLE_VOYAGER && st.classic_style<UI_STYLE_COUNT ? st.classic_style : UI_STYLE_VOYAGER;\n#endif\n#endif\n#if CONFIG_UI_KAWAII')
    s=replace(s,'#if CONFIG_UI_KAWAII\n\tcase UI_SET_CLASSIC_STYLE:\n\t\tst = settings_begin();','#if CONFIG_UI_COLOR\n\tcase UI_SET_CLASSIC_STYLE:\n\t\tst = settings_begin();')
    s=replace(s,'\t\tst->classic_style = value >= 0 && value < UI_STYLE_COUNT ? (uint8_t)value : UI_STYLE_PINK;\n\t\tsettings_end(hal_millis());\n\t\treturn true;','#if CONFIG_UI_KAWAII\n\t\tst->classic_style = value >= 0 && value < UI_STYLE_COUNT ? (uint8_t)value : UI_STYLE_PINK;\n#else\n\t\tst->classic_style = value >= UI_STYLE_VOYAGER && value < UI_STYLE_COUNT ? (uint8_t)value : UI_STYLE_VOYAGER;\n#endif\n\t\tsettings_end(hal_millis());\n\t\treturn true;\n#endif\n#if CONFIG_UI_KAWAII')
    put('ui_svc_storage.c',s)
    s=get('ui_menus.c')
    s=replace(s,'TRN(SET_VALUE_STYLE_CENTERED, "Centered Home"), TRX(SET_VALUE_STYLE_FACTORY, "Factory Classic") };\n#endif','TRN(SET_VALUE_STYLE_CENTERED, "Centered Home"), TRX(SET_VALUE_STYLE_FACTORY, "Factory Classic") };\n#else\nstatic const int16_t v_style[] = {UI_STYLE_VOYAGER,UI_STYLE_VOYAGER_LARGE,UI_STYLE_VOYAGER_AURORA};\nstatic const tr_id_t n_style[] = {TRX(VOYAGER_STYLE_NORMAL,"Voyager"),TRX(VOYAGER_STYLE_LARGE,"Voyager Large"),TRX(VOYAGER_STYLE_AURORA,"Aurora")};\n#endif')
    s=replace(s,'#if CONFIG_UI_COLOR && CONFIG_UI_KAWAII\n\tLIST(TRN(SET_LABEL_VISUAL_STYLE, "Visual style"), "classic theme pink centered home estilo", UI_SET_CLASSIC_STYLE,\n\t\tv_style, n_style),','#if CONFIG_UI_COLOR\n\tLIST(TRN(SET_LABEL_VISUAL_STYLE, "Visual style"), "classic theme pink centered home estilo", UI_SET_CLASSIC_STYLE,\n\t\tv_style, n_style),\n#endif\n#if CONFIG_UI_COLOR && CONFIG_UI_KAWAII')
    s=replace(s,'#if CONFIG_UI_KAWAII\n\tif (s->type == ST_LIST && s->id == UI_SET_CLASSIC_STYLE)\n\t\treturn !ui_style_available();','#if CONFIG_UI_COLOR\n\tif (s->type == ST_LIST && s->id == UI_SET_CLASSIC_STYLE)\n\t\treturn !ui_style_available();\n#endif\n#if CONFIG_UI_KAWAII')
    put('ui_menus.c',s)
    for f,s in files.items():(root/'core/ui'/f).write_text(s)
if __name__=='__main__':patch(pathlib.Path(sys.argv[1]))
