// SPDX-License-Identifier: MIT
// Copyright (c) 2026 Jason M. Valley (HandiHam changes)
#include "ui_systems.h"
#include "codeplug/codeplug_kv.h"
#include <string.h>
// D0 is reserved for R5. D1 directory; D2..DB records, one per bank.
#define DIR_KEY 0x00D1u
#define BANK_KEY(s) (DIR_KEY+(s))
#define DIR_LEN (1u+16u*HH_SYSTEMS+(CODEPLUG_CHANNELS_MAX+1u)/2u)
#define REC_LEN 20u
static uint8_t directory[DIR_LEN];
static uint8_t records[1u+HH_BANK_MEMBERS*REC_LEN];
static unsigned cached, count;
static uint8_t serial;
static bool loaded, blocked;
static char target_name[17];
static char *bank_name(unsigned s){return (char*)&directory[1u+16u*(s-1u)];}
static void load(void){
 uint8_t now=codeplug_kv_serial();
 if(loaded&&serial==now)return;
 int len=codeplug_kv_get(DIR_KEY,directory,sizeof directory);
 blocked=len>=0&&(len!=(int)sizeof directory||directory[0]!=1);
 if(len<0||blocked){memset(directory,0,sizeof directory);directory[0]=1;strcpy(bank_name(1),"Talkgroups");}
 for(unsigned i=1;i<=HH_SYSTEMS;i++)bank_name(i)[15]=0;
 serial=now;loaded=true;cached=0;count=0;
}
static bool save(void){
 if(blocked)return false;
 if(!codeplug_kv_set(DIR_KEY,directory,sizeof directory)){loaded=false;return false;}
 serial=codeplug_kv_serial();cached=0;count=0;return true;
}
bool hh_system_active(unsigned s){load();return s&&s<=HH_SYSTEMS&&bank_name(s)[0];}
unsigned hh_system_channel(uint16_t ch){
 if(!ch||ch>CODEPLUG_CHANNELS_MAX)return 0;
 load();ch--;unsigned s=(directory[1u+16u*HH_SYSTEMS+ch/2u]>>(4u*(ch%2u)))&15u;
 return hh_system_active(s)?s:0;
}
const char *hh_system_name(unsigned s){return hh_system_active(s)?bank_name(s):"All contacts";}
unsigned hh_system_next(unsigned s){
 load();for(unsigned n=s+1;n<=HH_SYSTEMS;n++)if(hh_system_active(n))return n;return 0;
}
bool hh_system_assign(uint16_t ch,unsigned s){
 if(!ch||ch>CODEPLUG_CHANNELS_MAX||(s&&!hh_system_active(s)))return false;
 load();ch--;unsigned shift=4u*(ch%2u);uint8_t *v=&directory[1u+16u*HH_SYSTEMS+ch/2u];
 *v=(uint8_t)((*v&~(15u<<shift))|(s<<shift));return save();
}
bool hh_system_rename(unsigned s,const char *name){
 if(!hh_system_active(s)||!name||!name[0])return false;
 memset(bank_name(s),0,16);strncpy(bank_name(s),name,15);return save();
}
unsigned hh_system_add(void){
 load();for(unsigned s=1;s<=HH_SYSTEMS;s++)if(!bank_name(s)[0]){
  strcpy(bank_name(s),"New bank");
  if(save())return s;return 0;
 }return 0;
}
static void bank_load(unsigned s){
 load();if(cached==s)return;
 cached=s;count=0;
 if(!hh_system_active(s))return;
 int len=codeplug_kv_get(BANK_KEY(s),records,sizeof records);
 if(len<1||(unsigned)len>sizeof records||records[0]!=1||(len-1)%REC_LEN)return;
 count=(unsigned)(len-1)/REC_LEN;
}
unsigned hh_system_count(unsigned s){bank_load(s);return count;}
static uint32_t key_at(unsigned i){
 const uint8_t *p=&records[1u+REC_LEN*i];
 return (uint32_t)p[0]|((uint32_t)p[1]<<8)|((uint32_t)p[2]<<16)|((uint32_t)p[3]<<24);
}
bool hh_system_member(unsigned s,unsigned i,contact_t *out){
 bank_load(s);if(i>=count||!out)return false;
 uint32_t k=key_at(i);if(!(k&0xFFFFFFu)||k>0x1FFFFFFu)return false;
 memset(out,0,sizeof *out);out->id=k&0xFFFFFFu;
 out->type=(k&0x1000000u)?CONTACT_GROUP:CONTACT_PRIVATE;
 memcpy(out->name,&records[1u+REC_LEN*i+4u],16u);out->name[15]=0;return true;
}
bool hh_system_has(unsigned s,uint32_t id,bool group){
 if(!s)return true;
 bank_load(s);if(!id||id>0xFFFFFFu)return false;
 uint32_t k=id|(group?0x1000000u:0u);
 for(unsigned i=0;i<count;i++)if(key_at(i)==k)return true;return false;
}
const char *hh_system_target_name(unsigned s,uint32_t id,bool group){
 if(!s)return NULL;
 bank_load(s);uint32_t k=id|(group?0x1000000u:0u);
 for(unsigned i=0;i<count;i++)if(key_at(i)==k){memcpy(target_name,&records[1u+REC_LEN*i+4u],16);target_name[15]=0;return target_name;}
 return NULL;
}
