from pathlib import Path
import sys,json,math
root=Path(sys.argv[1]); here=Path(__file__).resolve().parent
cfg=json.loads((here/'selective.json').read_text())
rows=[]
for c in cfg['channels']:
 f=c['tones']; d=c['duration_ms']; rx=c['minimum_ms']; hz=c['rx_hz']
 assert len(f) in (2,5) and len(f)==len(d)==len(rx) and 100000000<=hz<=1000000000
 assert all(300<=x<=3000 for x in f) and all(40<=x<=5000 for x in d+rx)
 assert all(abs(a-b)>=20 for a,b in zip(f,f[1:])), 'Adjacent tones must differ; use repeat tone for repeated digits'
 def arr(a): return '{'+','.join(str(x) for x in a)+'}'
 rows.append('{'+','.join([str(hz),str(len(f)),str(int(c['tx_on_ptt'])),arr([round(x) for x in f]),arr(d),arr([(x+19)//20 for x in rx]),arr([round(32768*math.cos(2*math.pi*x/8000)) for x in f])])+'}')
assert rows and len({c['rx_hz'] for c in cfg['channels']})==len(rows)
header=(here/'selective.inc').read_text().replace('@ROWS@',',\n'.join(rows))
p=root/'core/radio/radio_sm.c'; s=p.read_text()
def rep(a,b):
 global s
 if s.count(a)!=1: raise SystemExit('Selective patch anchor mismatch: '+a[:100])
 s=s.replace(a,b)
rep('static void mdc_rx_stop(radio_sm_t *sm)\n{',header+'\nstatic void mdc_rx_stop(radio_sm_t *sm)\n{\n\thh_sel_reset();')
rep('ch->ani_type != CODEPLUG_ANI_MDC1200 || !(ch->ani_opts & CODEPLUG_ANI_DECODE)', '(!hh_sel_find(ch->rx_hz) && (ch->ani_type != CODEPLUG_ANI_MDC1200 || !(ch->ani_opts & CODEPLUG_ANI_DECODE)))')
# header must precede wanted function
start=s.index(header); s=s[:start]+s[start+len(header):]; s=s.replace('static bool mdc_rx_wanted(const radio_sm_t *sm)',header+'\nstatic bool mdc_rx_wanted(const radio_sm_t *sm)',1)
rep('sm->view.bcast || sm->aprs_phase != APRS_RF_OFF || h == NULL','sm->view.bcast || sm->standby || sm->aprs_phase != APRS_RF_OFF || h == NULL')
rep('mdc1200_packet_t p;\n\t\tif (mdc1200_dec', '''const hh_sel_cfg *sc = hh_sel_find(sm->view.ch.rx_hz);
        if (sc) {
            if (hh_sel_feed(sc, buf, n)) {
#if CONFIG_BEEP
                beep_play(BEEP_PAGER_1, 100, false);
#endif
                changed(sm);
            }
            continue;
        }
        mdc1200_packet_t p;
\t\tif (mdc1200_dec''')
rep('static bool tune(radio_sm_t *sm, uint32_t now_ms)\n{','static bool tune(radio_sm_t *sm, uint32_t now_ms)\n{\n#if RADIO_MDC_RX\n mdc_rx_stop(sm);\n#endif')
rep('static void fm_lead_start(radio_sm_t *sm, uint32_t now_ms)\n{','''static void fm_lead_start(radio_sm_t *sm, uint32_t now_ms)
{
#if RADIO_MDC_RX
    const hh_sel_cfg *sc = hh_sel_find(sm->view.ch.rx_hz);
    if (sc && sc->tx && !sm->host_audio && board.radio->tx_tone && !sm->view.ch.no_beep) {
        for (unsigned i=0;i<sc->n;i++) {
            sm->roger_seg[i].hz=sc->hz[i]; sm->roger_seg[i].ms=sc->ms[i];
        }
        if (chain_tone(sm->roger_seg,sc->n,0)) {
            sm->roger_n=sc->n; sm->roger_i=0; sm->roger_ms=now_ms?now_ms:1; sm->roger_lead=true;
            return;
        }
    }
#endif''')
p.write_text(s)
for name in ('ui.c','ui_menus.c'):
 p=root/'core/ui'/name; p.write_text(p.read_text().replace('0x0905','0x0906'))
