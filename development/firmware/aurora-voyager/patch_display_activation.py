"""Activate the CPS display profile on codeplug reload, not just UI startup."""
from pathlib import Path
import sys
from patch_voyager04 import replace

SYNC = r'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
static bool voyager_display_seen;
static uint32_t voyager_display_cp, voyager_display_kv;

static void voyager_display_sync(bool idle)
{
    if(!idle) return;
    const uint32_t cp=codeplug_serial(), kv=codeplug_kv_serial();
#if CONFIG_ZONE_WRITE
    if(zone_edit_busy()) return;
#endif
    if(voyager_display_seen && cp==voyager_display_cp && kv==voyager_display_kv)
        return;
    uint8_t profile[4];
    const int length=codeplug_kv_get(0x8001u,profile,sizeof profile);
    /* Do not consume a notification if a newer update raced this read. */
    if(cp!=codeplug_serial() || kv!=codeplug_kv_serial()) return;
#if CONFIG_ZONE_WRITE
    if(zone_edit_busy()) return;
#endif
    voyager_display_seen=true;
    voyager_display_cp=cp;
    voyager_display_kv=kv;
    if(length==4 && profile[0]==1 && profile[1]>=UI_STYLE_VOYAGER &&
       profile[1]<=UI_STYLE_VOYAGER_FIRE && profile[2]<UI_THEME_COUNT &&
       profile[3]<=1)
        voyager_commit_display(profile);
}
#endif
'''
BOOT=r'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    /* CPS-injected display profile; do not write to RF calibration or other settings. */
    uint8_t profile[4];
    if(codeplug_kv_get(0x8001u,profile,sizeof profile)==4 &&
       profile[0]==1 && profile[1]>=UI_STYLE_VOYAGER &&
       profile[1]<=UI_STYLE_VOYAGER_FIRE && profile[2]<UI_THEME_COUNT &&
       profile[3]<=1){
        voyager_commit_display(profile);
    }
#endif
'''
def patch(root):
    p=root/'core/ui/ui_app.c'
    s=p.read_text()
    s=replace(s,'void ui_app_init(void)\n{',SYNC+'\nvoid ui_app_init(void)\n{')
    s=replace(s,BOOT,'''
#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    /* The UI task reads the profile once storage is online, and on CPS reloads. */
    voyager_display_seen=false;
#endif
''')
    s=replace(s,'\tui_classic_recent_update(v, now);','''#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII
    /* CPS completion changes the codeplug serial. Defer during active RF. */
    voyager_display_sync(v->state==RS_IDLE);
#endif
\tui_classic_recent_update(v, now);''')
    p.write_text(s)

if __name__=='__main__':patch(Path(sys.argv[1]))
