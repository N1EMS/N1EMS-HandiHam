#ifndef HH_AUDIO_H
#define HH_AUDIO_H
#include <stdint.h>
const int16_t *hh_audio_mic(const int16_t *mic);
void hh_audio_rx(const int16_t *spk);
#include <stdbool.h>
unsigned hh_fm_flags(void);
bool hh_fm_requested(void);
void hh_fm_ptt(bool on);
void hh_fm_fail(void);
unsigned hh_fm_pending(void);
bool hrc_hh_rx_start(void);
void hrc_hh_rx_share(bool enabled);
void hrc_hh_rx_diag(uint32_t *owner,uint32_t *halves,uint32_t *dropped);
void hrc_hh_rx_stop(void);
const int16_t *hrc_hh_rx_frame(void);
bool hrc_hh_tx_start(void);
bool hrc_hh_tx_active(void);
unsigned hrc_hh_tx_space(void);
void hrc_hh_tx_write(const int16_t *pcm);
#endif
