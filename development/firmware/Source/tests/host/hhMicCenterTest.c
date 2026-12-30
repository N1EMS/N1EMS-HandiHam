/* SPDX-License-Identifier: MIT */
#include <stdio.h>
#include <stdint.h>
#include "radio/mic_gain_pcm.h"
#include "dmr/ambe/ambeVoice.h"
static unsigned failures,checks;
#define CHECK(x) do { ++checks; if(!(x)) { ++failures; printf("FAIL line %d: %s\n",__LINE__,#x); } } while(0)
static hal_radio_t hw;
const board_t board={.radio=&hw};
static uint8_t result;
void ambeVoiceSetMicGain(uint8_t step){result=step;}
int main(void){
 static const uint16_t old[]={81,102,128,161,203,256,322,406,511,1019,1615};
 CHECK(MIC_GAIN_DEFAULT==10 && MIC_GAIN_DISPLAY_ZERO==10 && MIC_GAIN_STEPS==14);
 for(unsigned s=0;s<=10;s++){CHECK(mic_gain_step_q8(s)==old[s]);radio_set_mic_gain(s);CHECK(result==s && radio_mic_gain()==s);}
 for(unsigned s=11;s<=14;s++){CHECK(mic_gain_step_q8(s)>mic_gain_step_q8(s-1));radio_set_mic_gain(s);CHECK(result==s);}
 CHECK(mic_gain_step_q8(14)==4057);
 CHECK(mic_gain_step_q8(255)==4057);
 radio_set_mic_gain(255);CHECK(result==14);
 radio_set_mic_gain_with_agc(14,true);CHECK(result==5);
 for(int i=-32768;i<=32767;i+=71){
   int16_t sample=(int16_t)i;
   for(unsigned s=0;s<=14;s++){
      uint16_t g=mic_gain_limit_q8(&sample,1,hh_trim_combine_q8(mic_gain_step_q8(s),2033));
      int32_t y=(int32_t)sample*g/256;
      CHECK(y>=-32768 && y<=32767);
   }
 }
 printf("Mic center %u checks, %u failures\n",checks,failures);return failures?1:0;
}
