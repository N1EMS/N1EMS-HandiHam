from pathlib import Path
import sys, math
root=Path(sys.argv[1]); here=Path(__file__).parent
p=root/'core/radio/radio_sm.c'; s=p.read_text()
def rep(a,b):
 global s
 if s.count(a)!=1: raise RuntimeError('Anchor: '+a[:100])
 s=s.replace(a,b)
a=s.index('/* HandiHam experimental selective call'); b=s.index('static bool mdc_rx_wanted',a)
d=(here/'decoder.inc').read_text(); d=d[d.index('static struct'):]
header='''typedef struct { uint8_t n,tx,rx,gate,reset,alert,gain; uint16_t hz[5],ms[5],blocks[5],timeout,all_hz,all_blocks; int32_t coef[5],all_coef; uint8_t all_alert,all_tx; } hh_sel_cfg;
static hh_sel_cfg hh_cfg;
static bool hh_open;
static uint32_t hh_until;
static const hh_sel_cfg *hh_sel_find(uint32_t hz) { (void)hz; return hh_cfg.n ? &hh_cfg : NULL; }
'''
rep(s[a:b],header+d+'\n')
# load once on tune; no storage access in PCM loop
coef=','.join(str(round(32768*math.cos(2*math.pi*x/8000))) for x in range(300,3001,10))
load='''static void hh_load(radio_sm_t *sm) {
 static const int16_t lut[]={COEFS};
 memset(&hh_cfg,0,sizeof hh_cfg); hh_open=false; hh_until=0;
 if(sm->view.vfo || sm->view.ch.kind!=CODEPLUG_KIND_SELECTIVE) return;
 uint8_t b[32+CODEPLUG_TAG_HEAD_MAX];
 int len=codeplug_tag_params(sm->view.channel_number,&sm->view.ch,b,32);
 if(len==2 && b[0]==3 && b[1]<6) {
  uint8_t banks[288];
  unsigned idx=b[1];
  if(codeplug_kv_get(0x0A0Cu,banks,sizeof banks)!=sizeof banks) return;
  memcpy(b,banks+idx*48,32);
 }
 else if(len!=32) return;
 if(b[0]!=1 && b[0]!=2 && b[0]!=3) return;
 unsigned n=b[1]; if(n!=2 && n!=5) return;
 if(b[2]>7 || b[3]>2 || b[4]>9 || b[5]>3) return;
 for(unsigned i=0;i<n;i++) {
  unsigned h=b[8+i*4]|((unsigned)b[9+i*4]<<8), m=b[10+i*4]|((unsigned)b[11+i*4]<<8);
  if(b[0]==1) h*=10;
  if(h<3000 || h>30000 || m<40 || m>5000 || (i && h==hh_cfg.hz[i-1])) return;
  hh_cfg.hz[i]=h; hh_cfg.ms[i]=m; hh_cfg.blocks[i]=(m*3/4+19)/20;
  unsigned k=(h-3000)/100, r=(h-3000)%100;
  hh_cfg.coef[i]=lut[k]; if(r) hh_cfg.coef[i]+=(lut[k+1]-lut[k])*(int)r/100;
 }
 hh_cfg.tx=(b[2]&2) && !sm->view.ch.rx_only; hh_cfg.rx=b[2]&1; hh_cfg.gate=(b[2]&4) && hh_cfg.rx; hh_cfg.reset=b[3]; hh_cfg.alert=b[4];
 static const uint8_t gains[]={100,30,60,0}; hh_cfg.gain=gains[b[5]];
 if(b[0]==3) {
  unsigned h=b[28]|((unsigned)b[29]<<8), secs=b[30];
  if(h>=3000 && h<=30000 && secs>=6 && secs<=30) {
   unsigned k=(h-3000)/100,r=(h-3000)%100;
   hh_cfg.all_hz=h; hh_cfg.all_blocks=secs*50;
   hh_cfg.all_coef=lut[k]; if(r) hh_cfg.all_coef+=(lut[k+1]-lut[k])*(int)r/100;
   hh_cfg.all_alert=b[31]&15; if(hh_cfg.all_alert>9) hh_cfg.all_alert=0;
   hh_cfg.all_tx=(b[31]&128)!=0;
  }
 }
 hh_cfg.timeout=b[6]|((unsigned)b[7]<<8); hh_cfg.n=n;
}
'''.replace('COEFS',coef)
rep('#include "codeplug/codeplug_tag.h"	// CODEPLUG_SYSTEM_NONE','#include "codeplug/codeplug_tag.h"	// CODEPLUG_SYSTEM_NONE\n#include "codeplug/codeplug_kv.h"')
rep('static bool mdc_rx_wanted(const radio_sm_t *sm)',load+'\nstatic bool mdc_rx_wanted(const radio_sm_t *sm)')
rep('static void mdc_rx_stop(radio_sm_t *sm);','static void mdc_rx_stop(radio_sm_t *sm);\nstatic void hh_load(radio_sm_t *sm);')
rep(' mdc_rx_stop(sm);\n#endif\n#if CONFIG_AIR\n hh_pager_status',' mdc_rx_stop(sm);\n hh_load(sm);\n#endif\n#if CONFIG_AIR\n hh_pager_status')
rep('if (ch->kind == CODEPLUG_KIND_POCSAG)\n\t\treturn','if (ch->kind == CODEPLUG_KIND_SELECTIVE) return ch->mode != RADIO_MODE_FM;\n\tif (ch->kind == CODEPLUG_KIND_POCSAG)\n\t\treturn')
rep('static void outputs(radio_sm_t *sm)','''#if RADIO_MDC_RX
static bool hh_gate(const radio_sm_t *sm);
#endif
static void outputs(radio_sm_t *sm)''')
rep('\tbool green = open;','''#if RADIO_MDC_RX
 if (open && !sm->view.monitor && !hh_gate(sm)) open=false;
#endif
\tbool green = open;''')
rep('static bool mdc_rx_wanted(const radio_sm_t *sm)','''static bool hh_gate(const radio_sm_t *sm) {
 if(sm->view.ch.kind!=CODEPLUG_KIND_SELECTIVE) return true;
 return hh_cfg.n && (!hh_cfg.gate || hh_open);
}
static bool mdc_rx_wanted(const radio_sm_t *sm)''')
rep('if (!mdc_rx_wanted(sm)) {','''if(hh_cfg.n && ((hh_cfg.reset==1 && sm->view.state!=RS_RX) || (hh_cfg.reset==2 && hh_open && (int32_t)(now_ms-hh_until)>=0))) hh_open=false;
 if (!mdc_rx_wanted(sm)) {''')
rep('beep_play(BEEP_PAGER_1, 100, false);','if(hh_cfg.gain) beep_play((beep_t)(BEEP_PAGER_1+(match==2?hh_cfg.all_alert:hh_cfg.alert)), hh_cfg.gain, false);')
rep('if (hh_sel_feed(sc, buf, n)) {','int match=hh_sel_feed(sc, buf, n); if (match) {\n                hh_open=true; hh_until=now_ms+1000u*hh_cfg.timeout;')
# only RX decode when selected; TX-only uses ordinary squelch and no decoder
rep('if (sc) {\n            int match','if (sc && sc->rx) {\n            int match')
rep('sm->view.monitor = on;', 'sm->view.monitor = on;\n#if RADIO_MDC_RX\n if (!on && hh_cfg.reset==0) hh_open=false;\n#endif')
rep('static bool save_allowed(const radio_sm_t *sm, uint32_t now_ms)\n{','static bool save_allowed(const radio_sm_t *sm, uint32_t now_ms)\n{\n if(sm->view.ch.kind==CODEPLUG_KIND_SELECTIVE) return false;')
rep('sm->roger_seg[i].hz=sc->hz[i];','sm->roger_seg[i].hz=(sc->hz[i]+5)/10;')
rep('if (chain_tone(sm->roger_seg,sc->n,0)) {','unsigned count=sc->n; if(sc->all_tx && sc->all_hz) { count=1; sm->roger_seg[0].hz=(sc->all_hz+5)/10; sm->roger_seg[0].ms=sc->all_blocks*20; }\n        if (chain_tone(sm->roger_seg,count,0)) {')
rep('sm->roger_n=sc->n;','sm->roger_n=count;')
p.write_text(s)
p=root/'core/codeplug/codeplug_modes.h'; s=p.read_text(); rep('X(11, POCSAG, "POCSAG", CONFIG_AIR)','X(11, POCSAG, "POCSAG", CONFIG_AIR) \\\n X(12, SELECTIVE, "SelCall", CONFIG_MDC1200)'); p.write_text(s)
for name in ('ui.c','ui_menus.c'):
 p=root/'core/ui'/name; p.write_text(p.read_text().replace('0x0906','0x0910'))

p=root/'core/hostlink/build_info.c'; s=p.read_text(); rep('static const char features[] =','static const char features[] =\n#if CONFIG_MDC1200\n \"SELECTIVE,\"\n#endif'); p.write_text(s)

# Selective call is analog FM, including old DMR stand-in records.
p=root/'core/codeplug/codeplug_tag.c'; s=p.read_text()
rep('ch->rx_only = (t.flags & CODEPLUG_TAG_TX) == 0;', """ch->rx_only = (t.flags & CODEPLUG_TAG_TX) == 0;
 if (t.kind == CODEPLUG_KIND_SELECTIVE) {
  if (ch->mode != RADIO_MODE_FM) ch->rx_only = true;
  ch->mode = RADIO_MODE_FM;
 }""")
p.write_text(s)
