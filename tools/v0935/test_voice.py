import re,sys,tempfile,subprocess
from pathlib import Path
root=Path(sys.argv[1])
here=Path(__file__).resolve().parent
s=(root/'core/ui/ui_app.c').read_text()
hal=(root/'hal/hal_input.h').read_text()
enum=hal[hal.index('ACT_NONE'):hal.index('ACT_COUNT')]
actions=set(re.findall(r'\bACT_[A-Z0-9_]+\b',re.sub(r'//.*','',enum)))
a=s[s.index('static const char *const hh_actions'):s.index('void hh_announce')]
mapped=set(re.findall(r'\[(ACT_[A-Z0-9_]+)\]=',a))
mapped.discard("ACT_COUNT")
assert actions==mapped,(actions-mapped,mapped-actions)
nav=(root/'core/ui/ui_nav.h').read_text()
screens=set(re.findall(r'\bSCR_[A-Z0-9_]+\b',re.sub(r'//.*','',nav[nav.index('SCR_HOME'):nav.index('SCR_COUNT')])))
assert all(x in (root/'core/ui/ui_menus.c').read_text() or x in s for x in screens)
assert 'd->name' in s and 'd->title?d->title()' in s and 'list_item(d,f->focus,&it)' in s
assert 'if(private_entry)return;' in s
beep=(root/'core/radio/beep.c').read_text()
f=beep[beep.index('void beep_speech('):beep.index('static beep_gen_t cb_gen')]
mix=beep[beep.index('        static const int8_t adjust[8]'):beep.index('\n\t\treturn true;',beep.index('        static const int8_t adjust[8]'))]
for bank in ('voice_clear.inc','voice_compact.inc','voice_minimum.inc'):
 with tempfile.TemporaryDirectory() as tmp:
  p=Path(tmp)/'voice_test.c'
  p.write_text('''#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <assert.h>
#include <stdio.h>
#define AUDIO_RATE_HZ 8000u
#define AUDIO_BLOCK_SAMPLES 160
#define BEEP_HH_SPELL 1
static bool beep_busy(void){return false;}
static void beep_play(int b,int level,bool shared){(void)b;(void)level;(void)shared;}
#include "'''+str(here/bank)+'''"
static unsigned hh_pos,hh_word,hh_n,hh_phase;
static int hh_pred,hh_idx,hh_prev;
static uint8_t hh_req[96],hh_cb[96],hh_req_n;
static bool cb_active;
static int req_level=75;
'''+f+'''
static void decode(int16_t *spk) {
'''+mix+'''
}
int main(void){
 unsigned n=sizeof hh_clips/sizeof *hh_clips;
 assert(n>=60);
 for(unsigned j=0;j<n;j++){
  hh_word=0;hh_n=1;hh_cb[0]=j;hh_pos=0;hh_phase=AUDIO_RATE_HZ;hh_pred=hh_idx=hh_prev=0;cb_active=true;
  unsigned loops=0,nonzero=0;
  while(cb_active){int16_t b[AUDIO_BLOCK_SAMPLES]={0};decode(b);for(unsigned i=0;i<AUDIO_BLOCK_SAMPLES;i++)if(b[i])nonzero++;assert(++loops<1000);}
  assert(nonzero>100);
  unsigned expected=(hh_clips[j].bytes*2*AUDIO_RATE_HZ+HH_CLIP_RATE-1)/HH_CLIP_RATE;
  assert(loops*AUDIO_BLOCK_SAMPLES>=expected && loops*AUDIO_BLOCK_SAMPLES<=expected+2*AUDIO_BLOCK_SAMPLES);
 }
 beep_speech("POCSAG 146.520",255);assert(hh_req_n==8 && hh_req[0]==6 && hh_req[4]==23);
 beep_speech("Full",255);assert(hh_req_n==1 && hh_req[0]==12);
 beep_speech("N1EMS",255);assert(hh_req_n==5);
 beep_speech("Recent",255);assert(hh_req_n==1);
 beep_speech("Recents",255);assert(hh_req_n==1);
 beep_speech("Message 1 Unread",255);assert(hh_req_n==3);
 beep_speech("Full message",255);assert(hh_req_n==2);
 const char *const titles[]={"Contacts","Messages","Recent","Zones","Channels","Tools","Settings","Scan","Volume","Weather","Pager","Read","Unread","Save","Cancel","Radio","Sound","Display","Voice","Prompts"};
 for(unsigned i=0;i<sizeof titles/sizeof titles[0];i++){
   beep_speech(titles[i],255);assert(hh_req_n==1);
 }
 beep_speech("Last caller",255);assert(hh_req_n==2);
 beep_speech("Dual watch",255);assert(hh_req_n==2);
 printf("%u clips decoded at %u Hz, duration and token checks passed\\n",n,HH_CLIP_RATE);
}
''')
  exe=Path(tmp)/'test'
  subprocess.run(['gcc','-std=c11','-Wall','-Wextra','-Wno-misleading-indentation',str(p),'-o',str(exe)],check=True)
  subprocess.run([str(exe)],check=True)
print(f'All {len(actions)} logical input action mappings and {len(screens)} screen definitions audited. Physical key and screen rendering tests require radio.')
