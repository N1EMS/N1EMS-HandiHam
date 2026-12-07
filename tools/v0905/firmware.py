from pathlib import Path
import sys
def apply(tree):
    files={}
    def edit(rel,old,new):
        p=tree/rel
        s=files.get(p,p.read_text())
        if s.count(old)!=1: raise RuntimeError(f'Unexpected source: {rel}: {old[:80]}')
        files[p]=s.replace(old,new)
    r='core/radio/radio_sm.c'
    edit(r,'static bool pager_all;', '''static bool pager_all;
#if CONFIG_BEEP
static uint8_t pager_gain = 100, pager_last_alert, pager_repeat_gain;
static bool pager_repeat, pager_pending, pager_repeating;
static uint32_t pager_due;
#endif''')
    edit(r,'if (!radio_tone_off(sm->set.tones_off, BEEP_MESSAGE))\n     beep_play((beep_t)(BEEP_PAGER_1 + (alert < 10 ? alert : 0)), 100, beep_shared_now());', '''if (pager_gain && !radio_tone_off(sm->set.tones_off, BEEP_MESSAGE)) {
     pager_last_alert = alert < 10 ? alert : 0;
     pager_repeat_gain = pager_gain;
     pager_pending = true;
     pager_repeating = pager_repeat;
 }''')
    edit(r,'bool valid = true;\n        for (unsigned i = 0; i < 10; i++)', '''bool valid = true;
#if CONFIG_BEEP
        pager_gain = 100;
        pager_repeat = false;
#endif
        for (unsigned i = 0; i < 10; i++)''')
    edit(r,'valid = cap <= 2097151u && b[4] <= 3;', '''valid = cap <= 2097151u && (b[4] & 0xe0u) == 0 &&
                        (len == 51 || b[4] <= 3);
#if CONFIG_BEEP
                static const uint8_t gains[] = {100, 30, 60, 0};
                pager_gain = gains[(b[4] >> 3) & 3u];
                pager_repeat = (b[4] & 4u) != 0;
#endif''')
    edit(r,'\t\thh_pager_poll(&pager);','''\t\thh_pager_poll(&pager);
#if CONFIG_BEEP
    if (!hh_inbox_unread() || radio_tone_off(sm->set.tones_off, BEEP_MESSAGE)) {
        pager_pending = false;
        pager_repeating = false;
    }
    if ((pager_pending || (pager_repeating && (int32_t)(now_ms - pager_due) >= 0))
        && !sm->standby && !sm->power_off_req && !sm->ptt
        && sm->view.state == RS_IDLE && !beep_busy() && !beep_shared_now()) {
        beep_play((beep_t)(BEEP_PAGER_1 + pager_last_alert), pager_repeat_gain, false);
        pager_pending = false;
        pager_due = now_ms + 15000u;
    }
#endif''')
    for rel in ('core/ui/ui.c','core/ui/ui_menus.c'):
        p=tree/rel; s=p.read_text()
        if '0x0901' not in s: raise RuntimeError('Expected v0901 in '+rel)
        files[p]=s.replace('0x0901','0x0905')
    for p,s in files.items(): p.write_text(s)

def diagnostic(tree):
    r=tree/'core/radio/radio_sm.c'; e=tree/'core/pocsag/pocsag_embedded.c'; h=tree/'core/pocsag/pocsag_embedded.h'; u=tree/'core/ui/ui_screens.c'
    files={p:p.read_text() for p in (r,e,h,u)}
    def rep(p,a,b):
        if files[p].count(a)!=1: raise RuntimeError('Diagnostic anchor missing: '+str(p)+' '+a)
        files[p]=files[p].replace(a,b)
    rep(h,'bool hh_pager_start(', 'extern const char *hh_pager_status;\nbool hh_pager_start(')
    rep(e,'#include <string.h>', '#include <string.h>\nconst char *hh_pager_status = "Pager OFF";')
    rep(e,'!b->rx_time_us)return false;', '!b->rx_time_us){hh_pager_status="Pager HAL";return false;}')
    rep(e,'cap,all,cb,ctx))return false;', 'cap,all,cb,ctx)){hh_pager_status="Pager decoder";return false;}')
    rep(e,'if(!b->rx_start())return false;', 'if(!b->rx_start()){hh_pager_status="Pager start";return false;}')
    rep(e,'p->active=false;p->bb->rx_stop();','hh_pager_status="Pager stopped";p->active=false;p->bb->rx_stop();')
    rep(e,'p->bb=b;p->active=true;return true;', 'p->bb=b;p->active=true;hh_pager_status="Pager RX";return true;')
    rep(r,'static bool tune(radio_sm_t *sm, uint32_t now_ms)\n{\n#if CONFIG_AIR', 'static bool tune(radio_sm_t *sm, uint32_t now_ms)\n{\n#if CONFIG_AIR\n hh_pager_status = "Pager tune";')
    rep(r,'valid = len == 5 || len == 51;', 'valid = len == 5 || len == 51;\n            hh_pager_status = len < 0 ? "Pager tag" : !valid ? "Pager length" : "Pager config";')
    rep(r,'uint32_t cap = HH_PAGER_CAP;', 'hh_pager_status = "Pager config";\n        uint32_t cap = HH_PAGER_CAP;')
    # UI uses existing CONFIG_AIR guards; declare symbol locally at use sites
    rep(u,'sb_str(&b, v->pager_on ? "Pager RX " : "Pager OFF ");','extern const char *hh_pager_status;\n  sb_str(&b, v->pager_on ? "Pager RX " : hh_pager_status);')
    rep(u,'hh_home_row(L->medium, &y, v->pager_on ? "Pager RX" : "Pager OFF",','extern const char *hh_pager_status;\n    hh_home_row(L->medium, &y, v->pager_on ? "Pager RX" : hh_pager_status,')
    for p,t in files.items(): p.write_text(t)

if __name__=='__main__':
    tree=Path(sys.argv[1]); apply(tree); diagnostic(tree)

