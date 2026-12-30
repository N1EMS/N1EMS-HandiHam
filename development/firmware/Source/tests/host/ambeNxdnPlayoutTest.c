// SPDX-License-Identifier: MIT
// Copyright (c) 2026 The RadioFoundry Authors
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
// Exercise actual receive sink and audio callback under NXDN burst timing.
#include <stdio.h>
#include <string.h>
#include "dmr/ambe/ambeVoice.h"
#include "dmr/ambe/ambeFec.h"

static int failures, checks;
#define CHECK(c,...) do { ++checks; if (!(c)) { ++failures; printf("FAIL line %d: ", __LINE__); printf(__VA_ARGS__); puts(""); } } while (0)
static audio_block_cb_t cb;
static bool routed, pending;
static unsigned route_on, route_off;
static int16_t mic[160], spk[160];
static bool start(audio_block_cb_t f, void *ctx) { (void)ctx; cb=f; return true; }
static void stop(void) { cb=NULL; }
static void speaker(bool on) { routed=on; if(on) ++route_on; else ++route_off; }
static bool speaker_pending(void) { return pending; }
static bool present(void) { return true; }
static void reset(void) {}
static void encode(const int16_t *p, uint8_t *b) { (void)p; memset(b,0,VOCODER_BITS); }
static void decode(const uint8_t *b, int16_t *p)
{
    unsigned v=0;
    for(unsigned i=0;i<7;i++) v |= (unsigned)(b[i]&1u)<<i;
    // Preserve a distinct signed frame marker. Simulates very different
    // adjacent/concealed frames while making ordering observable.
    int16_t sample=(int16_t)((v&1u)? (1000+(int)v*100) : -(1000+(int)v*100));
    for(unsigned i=0;i<160;i++) p[i]=sample;
}
static const hal_audio_t audio={.start=start,.stop=stop,.speaker_pcm=speaker,.spk_pending=speaker_pending};
static const hal_vocoder_t voc={.present=present,.reset=reset,.encode=encode,.decode=decode};
uint16_t radio_tx_trim_factor_q8(void) { return 256u; }
const int16_t *hh_audio_mic(const int16_t *p) { return p; }
void hh_audio_rx(const int16_t *p) { (void)p; }
static int16_t sample(unsigned v) { return (int16_t)((v&1u)?(1000+(int)v*100):-(1000+(int)v*100)); }
static void block(void) { cb(mic,spk,NULL); }
static void push(const dmr_voice_sink_t *s,unsigned v)
{
    uint8_t b[VOCODER_BITS]={0}, f[AMBE_FRAME_BYTES];
    for(unsigned i=0;i<7;i++) b[i]=(uint8_t)((v>>i)&1u);
    ambeFecEncode(b,f); s->frame(f,s->ctx);
}
static void packet(const dmr_voice_sink_t *s,unsigned start_v)
{
    for(unsigned i=0;i<4;i++) push(s,start_v+i);
}
static void begin(const dmr_voice_sink_t *s)
{
    ambeVoiceStop(); pending=false; routed=false; route_on=route_off=0;
    ambeVoiceResetStats(); s->begin(NULL,s->ctx);
}
int main(void)
{
    ambeVoiceInit(&audio,&voc);
#ifdef LEGACY_SINK
    const dmr_voice_sink_t *s=ambeVoiceSink();
#else
    const dmr_voice_sink_t *s=ambeVoiceNxdnSink();
#endif
    begin(s);
    packet(s,1);
    for(unsigned i=0;i<5;i++){block(); CHECK(!routed && spk[159]==0,"single packet must not start playout");}
    packet(s,5);
    unsigned received=1;
    for(unsigned group=2;group<20;group++){
        unsigned elapsed=(group&1u)?5:3; // 60/100 ms, average 80 ms
        for(unsigned j=0;j<elapsed;j++){
            block(); CHECK(routed && spk[159]==sample(received),"frame %u order (%d)",received,spk[159]);
            ++received;
        }
        packet(s,group*4+1);
    }
    s->end(s->ctx);
    while(received<=80){block(); CHECK(spk[159]==sample(received),"tail frame %u order",received); ++received;}
    pending=true; block(); CHECK(routed,"PCM tail must not be cut while pending");
    pending=false; block(); CHECK(!routed,"speaker off after actual PCM tail drains");
    ambe_voice_stats_t st; ambeVoiceGetStats(&st);
    CHECK(st.rx_underruns==0 && st.rx_overflows==0 && st.rx_frames==80,
          "bursty RX: %u underrun, %u overflow, %u good",st.rx_underruns,st.rx_overflows,st.rx_frames);
    printf("80-frame jittered NXDN call: underruns=%u overflows=%u decoded=%u peak_queue=%u\n",
          st.rx_underruns,st.rx_overflows,st.rx_frames,st.rx_queue_max);
    // A real erasure: re-prime while concealing, never toggle the route.
    begin(s); packet(s,1); packet(s,5);
    for(unsigned i=0;i<8;i++) block();
    block(); // queue empty; one underrun event
    packet(s,9); block();
    CHECK(spk[159]!=sample(9),"do not resume with one thin packet");
    block(); block(); // sustained loss eventually mutes
    packet(s,13); block();
    CHECK(spk[159]==sample(9),"resume in order after second packet");
    CHECK(spk[0]!=sample(9) && spk[7]==sample(9),"one-ms recovery edge fade");
    CHECK(routed && route_on==1 && route_off==0,"speaker stays routed through starvation");
    ambeVoiceGetStats(&st); CHECK(st.rx_underruns==1,"one starvation episode, got %u",st.rx_underruns);
    // The next good block must be unchanged, not crossfaded on every frame.
    block();CHECK(spk[0]==sample(10) && spk[159]==sample(10),"normal frame unchanged");
    s->end(s->ctx); while(routed) block();
    // DMR behavior still starts at three frames, and the old 8-frame
    // queue limit is unchanged despite the larger physical RX allocation.
    s=ambeVoiceSink(); begin(s);
    push(s,1);push(s,2);block();CHECK(!routed,"DMR two-frame prime");
    push(s,3);block();CHECK(routed && spk[0]==sample(1),"DMR three-frame prime unchanged");
    for(unsigned i=0;i<8;i++)push(s,4+i);
    ambeVoiceGetStats(&st);CHECK(st.rx_overflows==2,"DMR logical queue remains eight (got %u)",st.rx_overflows);
    ambeVoiceStop();
    printf("ambeNxdnPlayoutTest: %d checks, %d failures\n",checks,failures);return failures!=0;
}
