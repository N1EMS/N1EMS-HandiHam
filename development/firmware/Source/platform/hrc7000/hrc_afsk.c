// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// HR_C7000 APRS AFSK (hrc_afsk.h, hal_afsk.h, docs/spec/aprs.md 5).
//
// Transmit: the tones as 8 kHz PCM (afsk_mod, phase continuous) through the prompt FIFO, which feeds the FM modulator
// while transmitting (modem-hrc7000.md 8.4); the board's tx_route mutes the microphone. The DTMF tone generator that
// makes the 1750 Hz burst would need no PCM, but its deviation field tops out near 1.5 kHz, short of APRS's 3 kHz.
// Timer 4 tops the FIFO up every 2 ms, in 32-sample chunks while it has room; after the last chunk it waits a few
// ticks for the FIFO to play out before tx_busy goes false. Speaker PCM stays off the FIFO meanwhile
// (hrc_audio_pcm_hold): its chunks would land between the tones.
//
// Receive: the HR_C7000 copies its demodulated FM audio to the CPU (fm_rx_audio.c); the board's listen hook keeps the
// receiver's audio on the HR_C7000's input. Needs the DMR glue's system interrupt (CONFIG_DMR).
#include "config.h"
#if CONFIG_APRS_AFSK
#include "hrc_afsk.h"
#include "platform.h"
#include "audio_pcm.h"
#include "prompt_fifo.h"
#include "fm_rx_audio.h"
#include "aprs/afsk.h"
#include "FreeRTOS.h"
#if CONFIG_DEBUGLINK
#include "debuglink/hh_audio.h"
#endif

#define TICK_US		2000u	// FIFO top-up period: 16 samples' time, half a chunk
#define DRAIN_TICKS	8u	// after the last chunk: 16 ms for what the FIFO still holds

static hrc7000_t *modem;
static const hrc_afsk_board_t *hooks;
static afsk_mod_t mod;
static const uint8_t *tones;
static uint16_t nbits;
static int16_t amp;
static uint16_t space_hz;	// the space tone of this transmission: Bell 202's, or MDC-1200's
static volatile bool busy;
static bool routed;
static bool done;
static uint8_t drain;
static bool irq_set;

// Generate and push chunks while the FIFO has room (interrupt context, or task level before the timer starts). A chunk
// the full FIFO refused waits in chunk[] for the next tick: the modulator's phase has moved past it
static int16_t chunk[C7_PROMPT_CHUNK];
static bool pending;
#define HH_VOICE_RING 512u
static int16_t *voice_pcm;
static volatile uint16_t voice_head,voice_tail;
static volatile bool voice_mode;
bool hrc_hh_tx_active(void){return voice_mode;}
unsigned hrc_hh_tx_space(void){
 return voice_mode?HH_VOICE_RING-(uint16_t)(voice_head-voice_tail):0;
}
void hrc_hh_tx_write(const int16_t *pcm){
 if(!voice_mode||hrc_hh_tx_space()<160u)return;
 uint16_t h=voice_head;
 for(unsigned i=0;i<160;i++){
  /* Conservative initial FM deviation limit, pending bench calibration. */
  int32_t v=pcm[i]/32;
  if(v>350)v=350;
  if(v< -350)v=-350;
  voice_pcm[(h+i)&(HH_VOICE_RING-1u)]=(int16_t)v;
 }
 hrc_barrier();voice_head=(uint16_t)(h+160u);
}

static void fill(void)
{
	for (;;) {
		if (!pending) {
			if (done) {
				return;
			}
			size_t n;
            if(voice_mode){
             uint16_t t=voice_tail;
             for(n=0;n<C7_PROMPT_CHUNK;n++){
              if(t!=voice_head){chunk[n]=voice_pcm[t&(HH_VOICE_RING-1u)];t++;}
              else chunk[n]=0;
             }
             hrc_barrier();voice_tail=t;
            }else n = afsk_mod_fsk(&mod, tones, nbits, amp, AFSK_MARK_HZ, space_hz, chunk, C7_PROMPT_CHUNK);
			if (n == 0) {
				done = true;
				return;
			}
			for (size_t i = n; i < C7_PROMPT_CHUNK; i++) {
				chunk[i] = 0;
			}
			pending = true;
		}
		if (!hrc_prompt_push(modem, chunk)) {	// waits after the FIFO showed room (prompt_fifo.h)
			return;
		}
		pending = false;
	}
}

static void tick(void)
{
	hrc_timer_ack(TIMER_AFSK);
	if (!busy) {
		return;
	}
	fill();
	if (done && !pending && ++drain >= DRAIN_TICKS) {
		hrc_timer_stop(TIMER_AFSK);
		busy = false;
	}
}

void hrc_afsk_attach(hrc7000_t *m, const hrc_afsk_board_t *b)
{
	modem = m;
	hooks = b;
}

// The FIFO to the modulator: speaker PCM held off it first, so no beep chunk lands between the tones
static bool route(bool on)
{
	if (on) {
		hrc_audio_pcm_hold(true);
		routed = hooks->tx_route(true);
		if (!routed) {
			hrc_audio_pcm_hold(false);
		}
		return routed;
	}
	hooks->tx_route(false);
	hrc_audio_pcm_hold(false);
	routed = false;
	return true;
}

bool hrc_hh_tx_start(void)
{
 if(modem==NULL||busy||routed)return false;
 voice_pcm=pvPortMalloc(HH_VOICE_RING*sizeof(int16_t));
 if(!voice_pcm)return false;
 if(!route(true)){vPortFree(voice_pcm);voice_pcm=NULL;return false;}
 voice_head=voice_tail=0;done=pending=false;drain=0;voice_mode=true;
 if(!irq_set){hrc_irq_register(IRQ_TIMER4,tick);hrc_irq_enable(IRQ_TIMER4,true);irq_set=true;}
 busy=true;hrc_timer_periodic(TIMER_AFSK,TICK_US);return true;
}
static bool tx_start(const uint8_t *t, uint16_t n, uint16_t baud, uint16_t mark, uint16_t space, uint8_t level)
{
	// 1200 baud with the mark at 1200 Hz: Bell 202 (space 2200 Hz), or MDC-1200 (space 1800 Hz, core/mdc)
	if (modem == NULL || busy || n == 0 || baud != AFSK_BAUD || mark != AFSK_MARK_HZ ||
	    (space != AFSK_SPACE_HZ && space != 1800u)) {
		return false;
	}
	if (!route(true)) {
		return false;
	}
	tones = t;
	nbits = n;
	space_hz = space;
	int32_t a = (int32_t)level * hooks->amp_per_level;
	amp = (int16_t)(a > 32000 ? 32000 : a);
	afsk_mod_init(&mod, 8000u);
	done = false;
	pending = false;
	drain = 0;
	if (!irq_set) {
		hrc_irq_register(IRQ_TIMER4, tick);
		hrc_irq_enable(IRQ_TIMER4, true);
		irq_set = true;
	}
	fill();
	busy = true;
	hrc_timer_periodic(TIMER_AFSK, TICK_US);
	return true;
}

static bool tx_busy(void)
{
	return busy;
}

static void tx_stop(void)
{
	uint32_t s = hrc_irq_save();
	hrc_timer_stop(TIMER_AFSK);
	busy = false;
	voice_mode=false;
	hrc_irq_restore(s);
	if(voice_pcm){vPortFree(voice_pcm);voice_pcm=NULL;}
	if (routed) {
		route(false);
	}
}

#if CONFIG_APRS_RX && CONFIG_DMR
static unsigned hh_rx_owner; /* 0 none, 1 APRS/MDC, 2 console */
static int16_t *hh_rx_pcm;
static uint16_t hh_rx_filled;
static bool hh_share;
void hrc_hh_rx_diag(uint32_t *owner,uint32_t *halves,uint32_t *dropped){
 *owner=hh_rx_owner;hrc_fm_rx_stats(halves,dropped);
}
void hrc_hh_rx_share(bool enabled){
 hh_share=enabled;
 if(!enabled && hh_rx_owner!=2 && hh_rx_pcm){vPortFree(hh_rx_pcm);hh_rx_pcm=NULL;hh_rx_filled=0;}
}
static uint16_t rx_read_shared(int16_t *pcm,uint16_t max){
 uint16_t n=hrc_fm_rx_read(pcm,max);
#if CONFIG_DEBUGLINK
 if(hh_share && hh_rx_owner==1 && (hh_fm_flags()&1u)){
  if(!hh_rx_pcm)hh_rx_pcm=pvPortMalloc(160u*sizeof(int16_t));
  if(hh_rx_pcm)for(uint16_t i=0;i<n;i++){
   hh_rx_pcm[hh_rx_filled++]=pcm[i];
   if(hh_rx_filled==160u){hh_audio_rx(hh_rx_pcm);hh_rx_filled=0;}
  }
 }
#endif
 return n;
}
static bool rx_open(void)
{
	if (hooks->listen != NULL) {
		hooks->listen(true);
	}
	if (!hrc_fm_rx_start()) {
		if (hooks->listen != NULL) {
			hooks->listen(false);
		}
		return false;
	}
	return true;
}

static void rx_close(void)
{
	hrc_fm_rx_stop();
	if (hooks->listen != NULL) {
		hooks->listen(false);
	}
}
void hrc_hh_rx_stop(void)
{
 if(hh_rx_owner!=2)return;
 hh_rx_owner=0;
 rx_close();
 vPortFree(hh_rx_pcm);hh_rx_pcm=NULL;hh_rx_filled=0;
}
bool hrc_hh_rx_start(void)
{
 if(hh_rx_owner==2)return true;
 if(hh_rx_owner!=0||hooks==NULL)return false;
 if(hh_rx_pcm){vPortFree(hh_rx_pcm);hh_rx_pcm=NULL;hh_rx_filled=0;}
 hh_rx_pcm=pvPortMalloc(160u*sizeof(int16_t));
 if(!hh_rx_pcm)return false;
 if(!rx_open()){vPortFree(hh_rx_pcm);hh_rx_pcm=NULL;return false;}
 hh_rx_owner=2;hh_rx_filled=0;return true;
}
const int16_t *hrc_hh_rx_frame(void)
{
 if(hh_rx_owner!=2||!hh_rx_pcm)return NULL;
 hh_rx_filled+=hrc_fm_rx_read(hh_rx_pcm+hh_rx_filled,160u-hh_rx_filled);
 if(hh_rx_filled<160u)return NULL;
 hh_rx_filled=0;return hh_rx_pcm;
}
static bool rx_start(void)
{
 if(hh_rx_owner==1)return true;
 hrc_hh_rx_stop();
 if(!rx_open())return false;
 hh_rx_owner=1;return true;
}
static void rx_stop(void)
{
 if(hh_rx_owner!=1)return;
 hh_rx_owner=0;rx_close();
 if(hh_rx_pcm){vPortFree(hh_rx_pcm);hh_rx_pcm=NULL;hh_rx_filled=0;}
}
#endif

const hal_afsk_t hrc_afsk = {
	.tx_start = tx_start,
	.tx_busy = tx_busy,
	.tx_stop = tx_stop,
#if CONFIG_APRS_RX && CONFIG_DMR
	.rx_rate_hz = HRC7000_FM_RX_RATE,
	.rx_start = rx_start,
	.rx_read = rx_read_shared,
	.rx_stop = rx_stop,
#endif
};
#endif
