from pathlib import Path
import ctypes as c, tempfile, wave, numpy as np
from scipy.signal import resample_poly, butter, sosfiltfilt
import re, sys, subprocess
# Fixed IDs match beep enum; indices 24..59 remain digits and letters.
words=['FM','DMR','P25','NXDN','DSTAR','YSF','POCSAG','READY','PAGE','OFF','ESSENTIAL','STANDARD','FULL','VFO A','VFO B','CHANNEL','FREQUENCY','POWER','SQUELCH','TARGET','ZONE','ON','MEGAHERTZ','POINT']+list('0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ')
spoken=['F. M.','D. M. R.','P. twenty five','N. X. D. N.','D star','Y. S. F.','pock sag','Ready','Page','Off','Essential','Standard','Full','V. F. O. A.','V. F. O. B.','Channel','Frequency','Power','Squelch','Target','Zone','On','Megahertz','Point']+['zero','one','two','three','four','five','six','seven','eight','nine']+[x+'.' for x in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ']
extra='HOME MENU BACK SELECT UP DOWN LEFT RIGHT QUICK SETTINGS TOOLS CONTACTS MESSAGES MESSAGE INBOX SCAN SCANNING VOLUME LOCK LOCKED UNLOCKED MONITOR RADIO MODE ANALOG DIGITAL RECEIVE TRANSMIT TALK GROUP LIST DUAL WATCH WEATHER NOAA MARINE PAGER BACKGROUND ALERT REPEAT ENABLED DISABLED YES NO SAVE CANCEL DONE ERROR EMPTY BATTERY LOW HIGH MEDIUM POSITION GPS APRS TEAM TRACK PIN FOUND SUBJECT EMERGENCY HAZARD RENDEZVOUS SEARCH AREA CLEARED CALL NAME NUMBER ID ENTER EDIT DELETE ADD NEXT PREVIOUS BAND TONE COLOR CODE SLOT TIME SLOT SLEEP STATUS INFO ABOUT USER KEY STAR HASH PRESS HOLD RELEASE FORWARD REVERSE HOTSPOT TEST SIGNAL SATELLITE'
for w in dict.fromkeys(extra.split()):
 if w not in words:words.append(w);spoken.append({'NOAA':'Noah','GPS':'G. P. S.','APRS':'A. P. R. S.','ID':'I. D.'}.get(w,w.lower()))
lib=c.CDLL('libflite.so.1',mode=c.RTLD_GLOBAL);lib.flite_init()
vlib=c.CDLL('libflite_cmu_us_slt.so.1');vlib.register_cmu_us_slt.argtypes=[c.c_char_p];vlib.register_cmu_us_slt.restype=c.c_void_p
voice=vlib.register_cmu_us_slt(None)
lib.flite_text_to_wave.argtypes=[c.c_char_p,c.c_void_p];lib.flite_text_to_wave.restype=c.c_void_p
lib.cst_wave_save_riff.argtypes=[c.c_void_p,c.c_char_p];lib.delete_wave.argtypes=[c.c_void_p]
steps=[7,8,9,10,11,12,13,14,16,17,19,21,23,25,28,31,34,37,41,45,50,55,60,66,73,80,88,97,107,118,130,143,157,173,190,209,230,253,279,307,337,371,408,449,494,544,598,658,724,796,876,963,1060,1166,1282,1411,1552,1707,1878,2066,2272,2499,2749,3024,3327,3660,4026,4428,4871,5358,5894,6484,7132,7845,8630,9493,10442,11487,12635,13899,15289,16818,18500,20350,22385,24623,27086,29794,32767]
adjust=[-1,-1,-1,-1,2,4,6,8]
def encode(samples):
 pred=idx=0; qs=[]; decoded=[]
 for sample in samples:
  diff=int(sample)-pred;sign=8 if diff<0 else 0;diff=abs(diff);step=steps[idx];q=0;d=step>>3
  for bit,inc in [(4,step),(2,step>>1),(1,step>>2)]:
   if diff>=inc:q|=bit;diff-=inc;d+=inc
  pred=max(-32768,min(32767,pred+(-d if sign else d)));idx=max(0,min(88,idx+adjust[q]));qs.append(q|sign);decoded.append(pred)
 if len(qs)%2:qs.append(0);decoded.append(0)
 return bytes(qs[i]|qs[i+1]<<4 for i in range(0,len(qs),2)),np.array(decoded,dtype='<i2')
def generate(out, rate=8000):
 blobs=[]; previews=[]
 with tempfile.TemporaryDirectory() as td:
  f=Path(td)/'voice.wav'
  for word, phrase in zip(words,spoken):
   ptr=lib.flite_text_to_wave(phrase.encode(),voice);assert ptr
   lib.cst_wave_save_riff(ptr,str(f).encode());lib.delete_wave(ptr)
   with wave.open(str(f),'rb') as w:
    sr=w.getframerate();a=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').astype(float)
   # Trim silence using a short RMS window; leave 35ms on both sides.
   rms=np.sqrt(np.convolve(a*a,np.ones(max(1,sr//100))/(sr//100),mode='same'))
   active=np.flatnonzero(rms>max(90,np.max(rms)*0.018))
   if len(active):a=a[max(0,active[0]-sr*18//1000):min(len(a),active[-1]+sr*18//1000)]
   # Modest tempo increase, with pitch maintained, reduces flash use.
   raw=np.round(a).astype('<i2').tobytes()
   proc=subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-f','s16le','-ar',str(sr),'-ac','1','-i','pipe:0','-af','atempo=1.20','-f','s16le','pipe:1'],input=raw,stdout=subprocess.PIPE,check=True)
   a=np.frombuffer(proc.stdout,dtype='<i2').astype(float)
   a=resample_poly(a,rate,sr);a=sosfiltfilt(butter(2,[105,min(3500,rate/2-150)],fs=rate,btype='bandpass',output='sos'),a)
   peak=max(1,np.max(np.abs(a)));a=a*min(4,24000/peak)
   fade=min(len(a)//2,rate//100);a[:fade]*=np.linspace(0,1,fade);a[-fade:]*=np.linspace(1,0,fade)
   a=np.pad(a,(0,rate*20//1000));b,d=encode(np.round(a).astype(np.int16));blobs.append(b);previews.append(d)
 s=['/* HandiHam English: US SLT statistical voice, IMA ADPCM. */',f'#define HH_CLIP_RATE {rate}u','static const int16_t hh_steps[]={'+','.join(map(str,steps))+'};']
 for i,b in enumerate(blobs):
  s.append('static const uint8_t hh_w%d[]={\n'%i+',\n'.join(','.join(map(str,b[j:j+32])) for j in range(0,len(b),32))+'\n};')
 s.append('static const struct { const uint8_t *data; unsigned bytes; } hh_clips[]={\n'+',\n'.join('{hh_w%d,sizeof hh_w%d}'%(i,i) for i in range(len(blobs)))+'\n};')
 s.append('static const struct { const char *word; uint8_t id; } hh_words[]={\n'+',\n'.join('{"%s",%d}'%(w,i) for i,w in enumerate(words) if len(w)>1 and ' ' not in w)+'\n};')
 out.write_text('\n'.join(s)+'\n')
 print(len(blobs),sum(map(len,blobs)),sum(map(len,previews))/rate)
 with wave.open(str(out.with_suffix('.wav')),'wb') as w:
  w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate)
  for p in previews:w.writeframes(p.tobytes()+b'\0\0'*(rate//5))
if __name__=='__main__':
 if len(sys.argv)>3:
  keep=int(sys.argv[3])
  # Preserve every original numeric token. Prioritize spoken navigation over rare labels.
  priority='HOME MENU BACK SELECT UP DOWN LEFT RIGHT QUICK SETTINGS TOOLS CONTACTS MESSAGES MESSAGE INBOX SCAN VOLUME LOCK MONITOR RADIO MODE RECEIVE TRANSMIT DUAL WATCH WEATHER NOAA PAGER BACKGROUND ALERT REPEAT POSITION GPS APRS TEAM TRACK EMERGENCY SAVE CANCEL YES NO DELETE ENTER EDIT NEXT PREVIOUS'.split()
  selected=list(range(60))+[words.index(w) for w in priority if w in words and words.index(w)>=60]
  selected+= [i for i in range(60,len(words)) if i not in selected]
  selected=selected[:keep]
  words[:]=[words[i] for i in selected];spoken[:]=[spoken[i] for i in selected]
 generate(Path(sys.argv[1]),int(sys.argv[2]) if len(sys.argv)>2 else 8000)
