"""Compile and exercise the actual commit and reload functions from patched UI."""
from pathlib import Path
import subprocess,tempfile,sys,unittest
from patch_voyager04 import DISPLAY_COMMIT
from patch_display_activation import SYNC

STUB=r'''
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <assert.h>
#define CONFIG_UI_COLOR 1
#define CONFIG_UI_KAWAII 0
#ifndef CONFIG_ZONE_WRITE
#define CONFIG_ZONE_WRITE 1
#endif
enum { UI_SET_CLASSIC_STYLE,UI_SET_THEME,UI_SET_LARGE_TEXT };
enum { UI_STYLE_VOYAGER=4, UI_STYLE_VOYAGER_FIRE=7, UI_THEME_COUNT=5 };
static uint8_t saved[]={6,0,0}, active[]={6,0,0}, record[]={1,7,3,1};
static uint32_t serial;
static uint8_t kv;
static int len=4, reads, writes, redraws;
static bool busy, race;
static uint32_t codeplug_serial(void){return serial;}
static uint8_t codeplug_kv_serial(void){return kv;}
#if CONFIG_ZONE_WRITE
static bool zone_edit_busy(void){return busy;}
#endif
static int codeplug_kv_get(unsigned key,uint8_t *p,unsigned n){
    assert(key==0x8001 && n==4);reads++;memcpy(p,record,n);
    if(race) ++serial;
    return len;
}
static int ui_svc_setting_get(unsigned i){return saved[i];}
static bool ui_svc_setting_set(unsigned i,int v){saved[i]=v;writes++;return true;}
static void ui_apply_setting(unsigned i,int v){active[i]=v;redraws++;}
'''
MAIN=r'''
int main(void){
    voyager_display_sync(true);
    assert(reads==1 && writes==3 && redraws==3 && active[0]==7 && active[1]==3 && active[2]==1);
    voyager_display_sync(true);assert(reads==1);
    /* User changes the front panel; an explicit CPS programming event restores its selection. */
    saved[0]=active[0]=6;
    ++serial;voyager_display_sync(true);assert(reads==2 && active[0]==7 && saved[0]==7);
    /* Layout/theme/size updates through KV only. */
    for(int i=4;i<=7;i++){
        record[1]=i;record[2]=i-4;record[3]=i&1;++kv;
        voyager_display_sync(true);
        assert(!memcmp(saved,record+1,3)&&!memcmp(active,saved,3));
    }
    record[1]=4;++serial;
    voyager_display_sync(false);assert(active[0]==7); /* RF active */
#if CONFIG_ZONE_WRITE
    busy=true;voyager_display_sync(true);assert(active[0]==7);
    busy=false;
#endif
    race=true;voyager_display_sync(true);assert(active[0]==7);
    race=false;voyager_display_sync(true);assert(active[0]==4);
    /* Corrupt records do not replace valid settings. */
    record[1]=8;++serial;voyager_display_sync(true);assert(active[0]==4);
    record[1]=6;len=3;++serial;voyager_display_sync(true);assert(active[0]==4);
    len=4;record[0]=2;++serial;voyager_display_sync(true);assert(active[0]==4);
    record[0]=1;record[2]=5;++serial;voyager_display_sync(true);assert(active[0]==4);
    record[2]=0;record[3]=2;++serial;voyager_display_sync(true);assert(active[0]==4);
    record[3]=0;len=-1;++serial;voyager_display_sync(true);assert(active[0]==4);
    /* Next startup resets the serial latch even if counters have not changed. */
    len=4;voyager_display_seen=false;voyager_display_sync(true);assert(active[0]==6);
    return 0;
}
'''
def run(code):
    for enabled in (0,1):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);(p/'test.c').write_text(STUB+code+MAIN)
            subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-Wno-unused-variable',f'-DCONFIG_ZONE_WRITE={enabled}',str(p/'test.c'),'-o',str(p/'test')],check=True)
            subprocess.run([str(p/'test')],check=True)
def check(root):
    s=(root/'core/ui/ui_app.c').read_text()
    begin=s.index('static void voyager_commit_display(')
    end=s.index('void ui_app_init(void)',begin)
    code='#if CONFIG_UI_COLOR && !CONFIG_UI_KAWAII\n'+s[begin:end]
    init=s[end:s.index('void ui_apply_setting',end)]
    assert 'voyager_display_seen=false;' in init
    tick=s[s.index('bool ui_app_tick('):]
    assert tick.index('ui_svc_poll();')<tick.index('voyager_display_sync(v->state==RS_IDLE);')<tick.index('ui_classic_recent_update(v, now);')
    run(code)
    print('PASS: actual patched display reload on CPS serial/KV notification, persistent settings, redraw, idle deferral, malformed profile rejection.')
class Test(unittest.TestCase):
    def test_reload(self):run(DISPLAY_COMMIT+SYNC)
if __name__=='__main__':
    if len(sys.argv)>1:check(Path(sys.argv[1]))
    else:unittest.main()
