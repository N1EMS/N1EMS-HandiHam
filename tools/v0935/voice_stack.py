def apply(root):
 def edit(rel,a,b):
  p=root/rel;s=p.read_text()
  assert s.count(a)==1,(rel,a[:80],s.count(a))
  p.write_text(s.replace(a,b))
 r='core/radio/';u='core/ui/'
 # Do not enlarge the generic RTOS request or every caller's stack frame.
 edit(r+'radio_sm.h','\n#if CONFIG_BEEP\n\tchar speech[96];\n#endif\n} radio_req_t;','\n} radio_req_t;')
 edit(r+'radio_sm.h','void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms);','''void radio_sm_request(radio_sm_t *sm, const radio_req_t *req, uint32_t now_ms);
#if CONFIG_BEEP
void radio_sm_speech(const char *text, uint32_t now_ms);
#endif''')
 p=root/r/'radio_sm.c';s=p.read_text()
 a='''#if CONFIG_BEEP
 if(req->type==RREQ_HH_SPEECH){
  memcpy(hh_ui_speech,req->speech,sizeof hh_ui_speech);
  hh_ui_speech[sizeof hh_ui_speech-1]=0;hh_ui_at=now_ms;return;
 }
#endif'''
 assert s.count(a)==1;s=s.replace(a,'')
 a='static uint32_t hh_ui_at;'
 assert s.count(a)==1;s=s.replace(a,a+'''
void radio_sm_speech(const char *text,uint32_t now_ms) {
 memcpy(hh_ui_speech,text,sizeof hh_ui_speech);
 hh_ui_speech[sizeof hh_ui_speech-1]=0;hh_ui_at=now_ms;
}''')
 s=s.replace('settings_t st;settings_read(&st);\n if(((st.sound_flags','settings_read(&st_copy);\n if(((st_copy.sound_flags')
 p.write_text(s)
 # Mailbox is latest-state only, protected by scheduler suspension as in existing radio data API.
 edit(r+'radio_task.c','static QueueHandle_t requests;','''static QueueHandle_t requests;
#if CONFIG_BEEP
static char speech_mailbox[96],speech_delivery[96];
static bool speech_ready;
static void speech_take(void) {
 vTaskSuspendAll();
 bool ready=speech_ready;
 if(ready){memcpy(speech_delivery,speech_mailbox,sizeof speech_delivery);speech_ready=false;}
 (void)xTaskResumeAll();
 if(ready)radio_sm_speech(speech_delivery,hal_millis());
}
#endif''')
 edit(r+'radio_task.c',''' radio_req_t req={.type=RREQ_HH_SPEECH};
 for(unsigned i=0;i+1<sizeof req.speech && text[i];i++)req.speech[i]=text[i];
 send(&req,0);''',''' vTaskSuspendAll();
 unsigned i=0;
 for(;i+1<sizeof speech_mailbox && text[i];i++)speech_mailbox[i]=text[i];
 speech_mailbox[i]=0;speech_ready=true;
 (void)xTaskResumeAll();''')
 edit(r+'radio_task.c','\t\t\tradio_sm_poll(&sm, hal_millis());','''#if CONFIG_BEEP
            speech_take();
#endif
\t\t\tradio_sm_poll(&sm, hal_millis());''')
 # Announce after render rather than nesting this work inside the drawing stack.
 edit(u+'ui_app.c','\n#if CONFIG_BEEP\n\thh_announce(NULL);\n#endif\n#if CONFIG_VOLUME_BAR','\n#if CONFIG_VOLUME_BAR')
 edit(u+'ui_app.c','static void hh_announce(const input_event_t *ev) {','static __attribute__((noinline)) void hh_announce(const input_event_t *ev) {')
 edit(u+'ui_app.c',' char text[96];sbuf_t b;sb_init(&b,text,sizeof text);',' static char text[96];static sbuf_t b;sb_init(&b,text,sizeof text);')
 edit(u+'ui_app.c','   ui_item_t it;list_item(d,f->focus,&it);','   static ui_item_t it;list_item(d,f->focus,&it);')
 edit(u+'ui_app.c','static void hh_handle_key(const input_event_t *ev)','static __attribute__((noinline)) void hh_handle_key(const input_event_t *ev)')
 edit(u+'ui_app.c','void ui_app_key(const input_event_t *ev) {','''#if CONFIG_BEEP
void ui_app_speech_tick(void) { hh_announce(NULL); }
#endif
void ui_app_key(const input_event_t *ev) {''')
 edit(u+'ui_app.h','void ui_app_draw(void);','''void ui_app_draw(void);
#if CONFIG_BEEP
void ui_app_speech_tick(void);
#endif''')
 edit(u+'ui.c','\t\tui_app_status(&status);\n\t}\n}', '''#if CONFIG_BEEP
        ui_app_speech_tick();
#endif
\t\tui_app_status(&status);
\t}
}''')
 # Small real stack reservation for the new input/announcement frame, not a relaxed checker.
 edit(u+'ui.c','#define UI_TASK_STACK_WORDS\t504','#define UI_TASK_STACK_WORDS\t568')
 # Word tokenizer is radio-task only, use fixed scratch rather than on stack.
 edit(r+'beep.c','   char word[32]; unsigned k=0;','   static char word[32]; unsigned k=0;')
