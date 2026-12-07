from pathlib import Path
import os, shutil
def apply(root):
 def edit(rel,a,b):
  p=root/rel;s=p.read_text()
  assert s.count(a)==1,(rel,a[:100],s.count(a))
  p.write_text(s.replace(a,b))
 radio='core/radio/'
 ui='core/ui/'
 bank={'clear':'voice_clear.inc','compact':'voice_compact.inc','minimum':'voice_minimum.inc'}[os.environ.get('HH_VOICE_BANK','clear')]
 shutil.copy2(Path(__file__).with_name(bank),root/radio/'hh_voice.inc')
 p=root/radio/'beep.c';s=p.read_text()
 s=s.replace('static unsigned hh_pos, hh_word, hh_n;','static unsigned hh_pos, hh_word, hh_n, hh_phase;')
 s=s.replace('static uint8_t hh_req[48], hh_cb[48], hh_req_n;','static uint8_t hh_req[96], hh_cb[96], hh_req_n;')
 a=s.index(' for (; *text && n<sizeof hh_req; ++text) {');b=s.index(' if(n) { hh_req_n=n;',a)
 s=s[:a]+''' // Match complete English words first; spell unknown callsigns or labels clearly.
 while (*text && n<sizeof hh_req) {
  unsigned char c=(unsigned char)*text;
  if(c=='.') { hh_req[n++]=23; text++; continue; }
  if(c>='0' && c<='9') { hh_req[n++]=24+c-'0'; text++; continue; }
  if((c>='A' && c<='Z')||(c>='a' && c<='z')) {
   char word[32]; unsigned k=0;
   const char *start=text;
   while (((*text>='A'&&*text<='Z')||(*text>='a'&&*text<='z')||(*text>='0'&&*text<='9')) && k+1<sizeof word) {
    unsigned char x=(unsigned char)*text++;word[k++]=(char)(x>='a'&&x<='z'?x-32:x);
   }
   word[k]=0;bool found=false;
   for(unsigned j=0;j<sizeof hh_words/sizeof *hh_words;j++) {
    if(strcmp(word,hh_words[j].word)==0) { hh_req[n++]=hh_words[j].id;found=true;break; }
   }
   if(!found) for(const char *q=start;q<text && n<sizeof hh_req;q++) {
    unsigned char x=(unsigned char)*q;if(x>='a'&&x<='z')x-=32;
    if(x>='A'&&x<='Z')hh_req[n++]=34+x-'A';
    else if(x>='0'&&x<='9')hh_req[n++]=24+x-'0';
   }
  } else text++;
 }
'''+s[b:]
 s=s.replace('hh_pos=hh_word=0; hh_pred=hh_idx=hh_prev=0;','hh_pos=hh_word=0; hh_phase=AUDIO_RATE_HZ; hh_pred=hh_idx=hh_prev=0;')
 a=s.index('        for(unsigned i=0;i<AUDIO_BLOCK_SAMPLES;i++) {',s.index('static bool tone_mix'));b=s.index('\n\t\treturn true;',a)
 s=s[:a]+'''        for(unsigned i=0;i<AUDIO_BLOCK_SAMPLES;i++) {
            if(hh_word>=hh_n) { cb_active=false; break; }
            unsigned clip=hh_cb[hh_word];
            if(hh_phase>=AUDIO_RATE_HZ) {
                hh_phase-=AUDIO_RATE_HZ;
                if(hh_pos>=hh_clips[clip].bytes*2u) {
                    hh_word++; hh_pos=0; hh_pred=hh_idx=hh_prev=0;
                    if(hh_word>=hh_n){cb_active=false;break;}
                    clip=hh_cb[hh_word];
                }
                unsigned k=hh_pos++, q=(hh_clips[clip].data[k/2]>>((k&1u)*4u))&15u;
                int step=hh_steps[hh_idx],d=step>>3;
                if(q&4)d+=step; if(q&2)d+=step>>1; if(q&1)d+=step>>2;
                hh_prev=hh_pred; hh_pred+=(q&8)?-d:d;
                if(hh_pred>32767)hh_pred=32767; if(hh_pred< -32768)hh_pred=-32768;
                hh_idx+=adjust[q&7]; if(hh_idx<0)hh_idx=0; if(hh_idx>88)hh_idx=88;
            }
            int32_t sample=hh_prev+(int32_t)(hh_pred-hh_prev)*hh_phase/AUDIO_RATE_HZ;
            hh_phase+=HH_CLIP_RATE;
            int32_t v=spk[i]+sample*req_level/100;
            spk[i]=(int16_t)(v>32767?32767:v< -32768?-32768:v);
        }'''+s[b:]
 # signed interpolation: AUDIO_RATE_HZ may be unsigned, force signed arithmetic
 s=s.replace('(int32_t)(hh_pred-hh_prev)*hh_phase/AUDIO_RATE_HZ','(int32_t)(hh_pred-hh_prev)*(int32_t)hh_phase/(int32_t)AUDIO_RATE_HZ')
 if '#include <string.h>' not in s:s='#include <string.h>\n'+s
 p.write_text(s)
 edit(radio+'radio_sm.c','case RADIO_MODE_POCSAG: beep_speech("POCSAG", 255); return;','case RADIO_MODE_POCSAG: b=BEEP_HH_POCSAG; break;')
 # Add speech requests with their own copied text, no borrowed UI pointers.
 edit(radio+'radio_sm.h','\tRREQ_HH_LISTEN,','\tRREQ_HH_LISTEN,\n#if CONFIG_BEEP\n\tRREQ_HH_SPEECH,\n#endif')
 edit(radio+'radio_sm.h','\tuint32_t arg2;\n} radio_req_t;','\tuint32_t arg2;\n#if CONFIG_BEEP\n\tchar speech[96];\n#endif\n} radio_req_t;')
 edit(radio+'radio.h','void radio_req_beep(uint8_t beep);','void radio_req_beep(uint8_t beep);\n#if CONFIG_BEEP\nvoid radio_req_speech(const char *text);\n#endif')
 edit(radio+'radio_task.c','void radio_req_beep(uint8_t b) { post(RREQ_BEEP, b, 0); }','''void radio_req_beep(uint8_t b) { post(RREQ_BEEP, b, 0); }
#if CONFIG_BEEP
void radio_req_speech(const char *text) {
 radio_req_t req={.type=RREQ_HH_SPEECH};
 for(unsigned i=0;i+1<sizeof req.speech && text[i];i++)req.speech[i]=text[i];
 send(&req,0);
}
#endif''')
 edit(radio+'radio_sm.c','void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms)\n{','''#if CONFIG_BEEP
static char hh_ui_speech[96];
static uint32_t hh_ui_at;
static bool hh_ui_service(radio_sm_t *sm,uint32_t now) {
 if(!hh_ui_speech[0])return false;
 if(now-hh_ui_at>5000u){hh_ui_speech[0]=0;return false;}
 if(sm->ptt || sm->standby || sm->hotspot || sm->view.state!=RS_IDLE || voice_streaming())return true;
 if(beep_busy() || now-hh_ui_at<120u)return true;
 settings_t st;settings_read(&st);
 if((st.sound_flags&SETTINGS_HH_SPEECH)>>SETTINGS_HH_SPEECH_SHIFT==3u)
  beep_speech(hh_ui_speech,255);
 hh_ui_speech[0]=0;return true;
}
#endif
void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms)
{
#if CONFIG_BEEP
 if(req->type==RREQ_HH_SPEECH){
  memcpy(hh_ui_speech,req->speech,sizeof hh_ui_speech);
  hh_ui_speech[sizeof hh_ui_speech-1]=0;hh_ui_at=now_ms;return;
 }
#endif''')
 # Parentheses around level expression (equality precedence).
 p=root/radio/'radio_sm.c';s=p.read_text().replace('if((st.sound_flags&SETTINGS_HH_SPEECH)>>SETTINGS_HH_SPEECH_SHIFT==3u)','if(((st.sound_flags&SETTINGS_HH_SPEECH)>>SETTINGS_HH_SPEECH_SHIFT)==3u)')
 s=s.replace('beep_service(shared, now_ms);\n\t/* Coalesce','beep_service(shared, now_ms);\n\tbool hh_ui_busy=hh_ui_service(sm,now_ms);\n\t/* Coalesce')
 s=s.replace('&& !shared && !beep_busy()) {','&& !shared && !beep_busy() && !hh_ui_busy) {',1)
 # utility screen gets service without interrupting active RF; declaration before utility poll
 s=s.replace('static void hh_listen_end(radio_sm_t *,uint32_t);','static void hh_listen_end(radio_sm_t *,uint32_t);\n#if CONFIG_BEEP\nstatic bool hh_ui_service(radio_sm_t *,uint32_t);\n#endif')
 s=s.replace('beep_service(voice_streaming(),now);','beep_service(voice_streaming(),now);\n hh_ui_service(sm,now);')
 p.write_text(s)
 # UI central action wrapper, screen/title/focus/value and volume announcement.
 p=root/ui/'ui_app.c';s=p.read_text()
 s=s.replace('void ui_app_key(const input_event_t *ev)\n{','static void hh_handle_key(const input_event_t *ev)\n{',1)
 a='// Auto power off (Settings > Power saving):'
 assert s.count(a)==1
 s=s.replace(a,UI_HOOK+'\n'+a)
 # Render-driven notifications cover asynchronous screen pushes and knob changes.
 s=s.replace('\tdraw_screen();\n#if CONFIG_VOLUME_BAR','\tdraw_screen();\n#if CONFIG_BEEP\n\thh_announce(NULL);\n#endif\n#if CONFIG_VOLUME_BAR')
 p.write_text(s)
UI_HOOK=r'''
#if CONFIG_BEEP
static const char *const hh_actions[ACT_COUNT]={
 [ACT_NONE]="Not used",[ACT_NAV_UP]="Up",[ACT_NAV_DOWN]="Down",[ACT_NAV_LEFT]="Left",[ACT_NAV_RIGHT]="Right",
 [ACT_SELECT]="Select",[ACT_BACK]="Back",[ACT_QUICK]="Quick settings",[ACT_CONTEXT]="Context",
 [ACT_DIGIT_0]="0",[ACT_DIGIT_1]="1",[ACT_DIGIT_2]="2",[ACT_DIGIT_3]="3",[ACT_DIGIT_4]="4",
 [ACT_DIGIT_5]="5",[ACT_DIGIT_6]="6",[ACT_DIGIT_7]="7",[ACT_DIGIT_8]="8",[ACT_DIGIT_9]="9",
 [ACT_PTT]="Transmit released",[ACT_MONITOR]="Monitor",[ACT_TALK_TARGET]="Talk target",[ACT_EMERGENCY]="Emergency",
 [ACT_ENC_STEP]="Channel",[ACT_USER_1]="User 1",[ACT_USER_2]="User 2",[ACT_USER_3]="User 3",[ACT_USER_4]="User 4",
 [ACT_POWER]="Power",[ACT_ZONE_UP]="Zone up",[ACT_ZONE_DOWN]="Zone down",[ACT_SCAN]="Scan",
 [ACT_LOCK]="Lock",[ACT_CALL_BACK]="Call back",[ACT_HOME_ZONE]="Home zone",[ACT_COPY_VFO]="Copy VFO",
 [ACT_VOLUME]="Volume",[ACT_VFO_TOGGLE]="VFO channel",[ACT_DUAL_WATCH]="Dual watch",[ACT_AB]="A B",
 [ACT_TONE_BURST]="Tone burst",[ACT_TALK_LABEL]="Talk label",[ACT_HOME_KEY_1]="Home key 1",
 [ACT_HOME_KEY_2]="Home key 2",[ACT_HOME_KEY_3]="Home key 3",[ACT_HOME_KEY_4]="Home key 4",
 [ACT_DMR_REPLAY]="Replay",[ACT_SCAN_SKIP]="Scan skip",[ACT_MONITOR_TOGGLE]="Monitor"
};
static void hh_announce(const input_event_t *ev) {
 static uint8_t prev_scr=255;
 static uint16_t prev_focus=65535,prev_arg=65535;
 static int16_t prev_vol=-1;
 static char prev_text[96];
 bool volume_changed=false;
 if(ui_svc_setting_get(UI_SET_VOICE_PROMPTS)!=3){prev_scr=255;prev_text[0]=0;return;}
 if(soft_off || !view)return;
 const ui_frame_t *f=ui_frame();
 const ui_scr_def_t *d=ui_scr[f->scr];
#if CONFIG_STARTUP_PIN
 if(f->scr==SCR_PIN){prev_scr=255;return;} // never announce a PIN or its digits
#endif
 if(f->scr==SCR_KEY_TEXT){prev_scr=255;return;} // crypto key entry
 if(ev && (ev->action==ACT_PTT || ev->action==ACT_TONE_BURST) && ev->gesture!=GESTURE_UP)return;
 bool changed_screen=f->scr!=prev_scr || f->arg!=prev_arg;
 bool changed_focus=f->focus!=prev_focus;
 if(!ev && !changed_screen && !changed_focus && view->volume==prev_vol)return;
 char text[96];sbuf_t b;sb_init(&b,text,sizeof text);
 if(!ev && prev_vol>=0 && view->volume>=0 && view->volume!=prev_vol) {
  volume_changed=true;
  sb_str(&b,"Volume ");sb_u32(&b,(unsigned)view->volume,1);
 } else if(f->scr==SCR_HOME) {
  if(changed_screen) sb_str(&b,"Home");
  else if(ev && ev->action<ACT_COUNT && hh_actions[ev->action])sb_str(&b,hh_actions[ev->action]);
 } else {
  if(changed_screen) {
   const char *prefix=tr(d->prefix),*title=d->title?d->title():NULL;
   if(prefix && *prefix){sb_str(&b,prefix);sb_str(&b," ");}
   if(title && *title)sb_str(&b,title);
   else if(!prefix || !*prefix)sb_str(&b,f->scr==SCR_MESSAGE_READ?"Full message":d->name);
   sb_str(&b," ");
  }
  if((d->flags&SF_LIST) && d->count && d->item && f->focus<d->count()){
   ui_item_t it;list_item(d,f->focus,&it);
   if(f->scr==SCR_MESSAGES && (it.flags&UI_ITEM_PREVIEW)) {
    /* Inbox navigation announces position and unread status, not spelled message text. */
    sb_str(&b,"Message ");sb_u32(&b,(unsigned)f->focus+1u,1);
    sb_str(&b,(it.flags&UI_ITEM_WARN)?" Unread":" Read");
   } else {
    sb_str(&b,it.label);sb_str(&b," ");sb_str(&b,it.value);
   }
  } else if(ev && !changed_screen && ev->action<ACT_COUNT && hh_actions[ev->action])sb_str(&b,hh_actions[ev->action]);
  else if(!changed_screen && d->draw && ev)sb_str(&b,f->scr==SCR_MESSAGE_READ?"Full message":d->name);
 }
 if(ev && ui_st.toast && toast_until==now+TOAST_MS){sb_init(&b,text,sizeof text);sb_str(&b,ui_st.toast);}
 prev_scr=f->scr;prev_arg=f->arg;prev_focus=f->focus;prev_vol=view->volume;
 if(text[0] && (ev||changed_screen||changed_focus||volume_changed)){
  radio_req_speech(text);str_copy(prev_text,sizeof prev_text,text);
 }
}
#endif
void ui_app_key(const input_event_t *ev) {
#if CONFIG_BEEP
 bool private_entry=false;
#if CONFIG_STARTUP_PIN
 private_entry=stack[sp].scr==SCR_PIN;
#endif
#if CONFIG_CHANNEL_EDIT && (CONFIG_AIR_AES || CONFIG_NXDN)
 private_entry=private_entry||stack[sp].scr==SCR_KEY_TEXT;
#endif
#endif
 hh_handle_key(ev);
#if CONFIG_BEEP
 if(private_entry)return;
 if(ev->gesture==GESTURE_PRESS || ev->gesture==GESTURE_LONG || ev->gesture==GESTURE_REPEAT ||
    ev->action==ACT_ENC_STEP || ev->gesture==GESTURE_UP)hh_announce(ev);
#endif
}
'''
# SCR_KEY_TEXT only exists with selected feature configuration.
UI_HOOK=UI_HOOK.replace(' if(f->scr==SCR_KEY_TEXT){prev_scr=255;return;}', '#if CONFIG_CHANNEL_EDIT && (CONFIG_AIR_AES || CONFIG_NXDN)\n if(f->scr==SCR_KEY_TEXT){prev_scr=255;return;}\n#endif')
