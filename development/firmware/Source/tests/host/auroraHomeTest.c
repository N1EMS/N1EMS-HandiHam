// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "sim/ui_sim.h"
#include "ui/ui_screens.h"
#include "ui/gfx.h"
#include "codeplug/codeplug_modes.h"

static unsigned errors, checks;
static void expect(bool ok, const char *what, const char *mode, int large, int theme) {
    checks++;
    if (!ok) { fprintf(stderr, "FAIL %s %s large=%d theme=%d\n", what, mode, large, theme); errors++; }
}
int main(int argc, char **argv) {
    const sim_geom_t *geom=sim_geom_find("240x320i10x5");
    const struct { int mode; const char *name; bool am, bc, pager; } modes[] = {
        {RADIO_MODE_DMR,"DMR",0,0,0}, {RADIO_MODE_FM,"FM",0,0,0}, {RADIO_MODE_FM,"AM",1,0,0},
        {RADIO_MODE_FM,"Broadcast",0,1,0}, {RADIO_MODE_P25,"P25",0,0,0}, {RADIO_MODE_NXDN,"NXDN",0,0,0},
        {RADIO_MODE_YSF,"YSF",0,0,0}, {RADIO_MODE_DSTAR,"DSTAR",0,0,0}, {RADIO_MODE_POCSAG,"POCSAG",0,0,1}
    };
    const int themes[]={UI_THEME_DARK,UI_THEME_LIGHT,UI_THEME_NIGHT};
    for (unsigned t=0;t<sizeof themes/sizeof themes[0];t++) for(int large=0;large<2;large++) {
        for(unsigned i=0;i<sizeof modes/sizeof modes[0];i++){
            sim_reset(geom,SIM_MAP_K);ui_theme_set(themes[t]);ui_layout_init();
            radio_view_t v=*sim_view();
            ui_state_t st={.large_text=large,.hints=true,.battery_pct=85,.home_hint="OK Menu",.now_ms=1000};
            v.ch.mode=modes[i].mode;v.ch.kind=modes[i].pager?CODEPLUG_KIND_POCSAG:CODEPLUG_KIND_NONE;
            v.am=modes[i].am;v.bcast=modes[i].bc;v.ch.rx_only=v.am||v.bcast||modes[i].pager;
            v.ch.rx_hz=v.ch.tx_hz=v.am?121900000:v.bcast?98700000:modes[i].pager?439987500:446075000;
            snprintf(v.ch.name,sizeof v.ch.name,"%s Test",modes[i].name);
            v.state=RS_IDLE;v.rssi_dbm=0;v.pager_on=modes[i].pager;
            v.dmr.active=false;
            const ui_layout_t orig=ui_layout;
            int top=orig.strip_h+6;
            int meter=top+orig.small->h+orig.large->h+4+(large?orig.large->h:orig.medium->h)+6;
            ui_draw_home(&v,&st);
            expect(gfx_get_pixel(3,top+2)!=gfx_get_pixel(0,top+2),"card",modes[i].name,large,themes[t]);
            color_t idle=gfx_get_pixel(10,meter+3);
            v.rssi_dbm=-100;ui_draw_home(&v,&st);
            expect(gfx_get_pixel(10,meter+3)!=idle,"closed squelch RSSI lit",modes[i].name,large,themes[t]);
            if (i==0 || i==1) {
                // The radio publishes the last foreground sample during a
                // pager probe. Every segment must be unchanged across probes.
                int bw=(gfx_width()-14-27)/10;
                color_t before[10];
                for (int j=0;j<10;j++) before[j]=gfx_get_pixel(7+j*(bw+3)+bw/2,meter+3);
                v.bpw_enabled=true;
                for (int cycle=0;cycle<4;cycle++) {
                    v.bpw_listening=(cycle%2)==0;
                    ui_draw_home(&v,&st);
                    for (int j=0;j<10;j++)
                        expect(gfx_get_pixel(7+j*(bw+3)+bw/2,meter+3)==before[j],
                            "foreground RSSI unchanged through background pager cycle",modes[i].name,large,themes[t]);
                }
                v.rssi_dbm=0;v.bpw_listening=true;ui_draw_home(&v,&st);
                expect(gfx_get_pixel(10,meter+3)==idle,"no invented RSSI in probe",modes[i].name,large,themes[t]);
                v.bpw_listening=false;v.rssi_dbm=-83;ui_draw_home(&v,&st);
                expect(gfx_get_pixel(7+5*(bw+3)+bw/2,meter+3)!=before[5],"fresh RSSI after probe",modes[i].name,large,themes[t]);
                v.bpw_enabled=false;
            }
            v.state=RS_RX;v.rssi_dbm=-83;
            if (v.ch.mode==RADIO_MODE_P25) {v.p25.flags=RADIO_P25_RX|RADIO_P25_PLAYED;v.p25.src=1234;v.p25.dst=99;v.p25.nac=0x293;}
            if (v.ch.mode==RADIO_MODE_NXDN) {v.nxdn.flags=RADIO_NXDN_RX|RADIO_NXDN_PLAYED;v.nxdn.src=25;v.nxdn.dst=10;v.nxdn.ran=1;}
            if (v.ch.mode==RADIO_MODE_YSF) {v.ysf.flags=RADIO_YSF_RX;strcpy(v.ysf.src,"N1EMS");strcpy(v.ysf.dest,"ALL");}
            if (modes[i].pager) {v.pager_count=1;v.pager_cap=123456;strcpy(v.pager_text,"Test pager message with words to wrap.");}
            ui_draw_home(&v,&st);
            expect(gfx_get_pixel(10,meter+3)!=idle,"RSSI lit",modes[i].name,large,themes[t]);
            expect(gfx_get_pixel(7+9*((gfx_width()-14-27)/10+3)+(gfx_width()-14-27)/20,meter+3)==idle,"RSSI partial not full",modes[i].name,large,themes[t]);
            expect(!memcmp(&orig,&ui_layout,sizeof orig),"layout restored",modes[i].name,large,themes[t]);
            char issues[8][160];
            int n=sim_layout_issues(issues,8);
            if(n)for(int k=0;k<n&&k<8;k++)fprintf(stderr,"LAYOUT %s: %s\n",modes[i].name,issues[k]);
            expect(n==0,"no clipping or overlapping text",modes[i].name,large,themes[t]);
            if(argc>1 && t==0) {char file[256];snprintf(file,sizeof file,"%s/%s-%s.png",argv[1],modes[i].name,large?"large":"normal");assert(sim_save_png(file,2));}
            v.rssi_dbm=0;ui_draw_home(&v,&st);
            expect(gfx_get_pixel(10,meter+3)==idle,"unknown RSSI empty",modes[i].name,large,themes[t]);
        }
    }
    sim_reset(geom,SIM_MAP_K); ui_theme_set(UI_THEME_DARK); ui_layout_init();
    radio_view_t v=*sim_view(); ui_state_t st={.battery_pct=85,.hints=true,.now_ms=12000,.home_hint="OK Menu"};
    v.state=RS_RX; v.rssi_dbm=-90; v.ch.mode=RADIO_MODE_P25;
    v.p25.flags=RADIO_P25_RX; v.p25.src=12345; v.p25.dst=91; strcpy(v.air_src_name,"P25CALL");
    ui_classic_recent_update(&v,10000);
    v.ch.mode=RADIO_MODE_NXDN; v.nxdn.flags=RADIO_NXDN_RX; v.nxdn.src=54321; v.nxdn.dst=10; strcpy(v.air_src_name,"NXCALL");
    ui_classic_recent_update(&v,11000);
    v.ch.mode=RADIO_MODE_YSF; v.ysf.flags=RADIO_YSF_RX; strcpy(v.ysf.src,"YSFCALL"); strcpy(v.ysf.dest,"ALL"); v.ysf.dgid=21;
    ui_classic_recent_update(&v,11500);
    v.ch.mode=RADIO_MODE_DSTAR; v.dstar.rx=true; strcpy(v.dstar.source,"DSTCALL");
    ui_classic_recent_update(&v,11700);
    v.state=RS_IDLE; v.rssi_dbm=-101;
    const struct { int mode; const char *caller; const char *other; } recents[]={
        {RADIO_MODE_P25,"P25CALL 12345","NXCALL 54321"},
        {RADIO_MODE_NXDN,"NXCALL 54321","P25CALL 12345"},
        {RADIO_MODE_YSF,"YSFCALL","DSTCALL"},
        {RADIO_MODE_DSTAR,"DSTCALL","YSFCALL"}
    };
    for(unsigned i=0;i<sizeof recents/sizeof recents[0];i++) {
        v.ch.mode=recents[i].mode;ui_draw_home(&v,&st);
        expect(sim_text_height("Last heard")>0,"last heard title",recents[i].caller,0,0);
        expect(sim_text_height(recents[i].caller)>0,"remember correct mode",recents[i].caller,0,0);
        expect(sim_text_height(recents[i].other)==0,"no cross-mode caller",recents[i].caller,0,0);
        if(argc>1){char file[256];snprintf(file,sizeof file,"%s/last-%u.png",argv[1],i);assert(sim_save_png(file,2));}
    }
    ui_classic_recent_reset();v.ch.mode=RADIO_MODE_P25;ui_draw_home(&v,&st);
    expect(sim_text_height("No calls heard yet")>0,"recents reset","P25",0,0);
    // Actual UI task flow, not just a direct renderer call.
    sim_reset(geom,SIM_MAP_K);
    char err[256];
    expect(sim_run("dlmode:p25 p25rx:54321,99 p25rxend",err,sizeof err),"P25 app flow","P25",0,0);
    expect(sim_text_height("Last heard")>0,"P25 app records caller","P25",0,0);
    expect(sim_run("dlmode:nxdn nxdnrx:1,10",err,sizeof err),"NXDN app flow","NXDN",0,0);
    // Both panes continue to display their own samples below the squelch threshold.
#if CONFIG_DUAL_WATCH
    sim_reset(geom,SIM_MAP_K);ui_theme_set(UI_THEME_DARK);ui_layout_init();
    v=*sim_view();memset(&st,0,sizeof st);st.battery_pct=85;st.hints=true;
    st.dual.on=true;st.dual.rx=UI_DUAL_NONE;st.dual.last=UI_DUAL_NONE;
    v.state=RS_IDLE;
    for(int i=0;i<2;i++){
        ui_dual_pane_t *p=&st.dual.pane[i];p->mode=i?RADIO_MODE_FM:RADIO_MODE_DMR;
        p->number=i+1;p->rx_hz=p->tx_hz=446075000;p->rssi_dbm=i?-100:-80;p->power=1;
        strcpy(p->name,i?"FM":"DMR");strcpy(p->zone,"Test");strcpy(p->target,i?"":"TG 91");strcpy(p->detail,i?"25k":"CC 1 TS 2");
    }
    ui_draw_home(&v,&st);
    char issues[8][160];int n=sim_layout_issues(issues,8);
    if(n)for(int i=0;i<n&&i<8;i++)fprintf(stderr,"DUAL %s\n",issues[i]);
    expect(n==0,"dual pane layout","DUAL",0,0);
    if(argc>1){char f[256];snprintf(f,sizeof f,"%s/dual.png",argv[1]);assert(sim_save_png(f,2));}
#endif
    printf("Aurora home: %u checks; %u failures\n",checks,errors);
    return errors!=0;
}
