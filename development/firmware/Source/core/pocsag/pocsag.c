#include "pocsag.h"
#include <string.h>
#define SYNC UINT32_C(0x7cd215d8)
#define IDLE UINT32_C(0x7a89c197)
static unsigned syndrome(uint32_t w){
 uint32_t v=w>>1; unsigned p=0;
 for(unsigned i=0;i<32;i++) p^=(w>>i)&1u;
 for(int i=30;i>=10;i--) if(v&(UINT32_C(1)<<i)) v^=UINT32_C(0x769)<<(i-10);
 return (unsigned)(v<<1)|p;
}
int pocsag_correct(uint32_t *w){
 unsigned s=syndrome(*w); if(!s)return 0;
 unsigned a[32];
 for(unsigned i=0;i<32;i++){a[i]=syndrome(UINT32_C(1)<<i);if(a[i]==s){*w^=UINT32_C(1)<<i;return 1;}}
 for(unsigned i=0;i<32;i++)for(unsigned j=i+1;j<32;j++)if((a[i]^a[j])==s){*w^=(UINT32_C(1)<<i)|(UINT32_C(1)<<j);return 2;}
 return -1;
}
static void finish(pocsag_t *d,bool bad){
 if(d->active && d->cb)d->cb(d->ctx,d->cap,d->function,d->data,d->bits,bad||d->truncated);
 d->active=false;d->bits=0;d->truncated=false;
}
void pocsag_init(pocsag_t *d,uint32_t cap,bool all,pocsag_cb cb,void *ctx){memset(d,0,sizeof *d);d->filter=cap;d->all=all;d->cb=cb;d->ctx=ctx;}
void pocsag_gap(pocsag_t *d){finish(d,true);d->locked=false;d->count=0;d->shift=0;d->preamble_run=0;d->preamble_seen=false;d->preamble_valid=false;}
void pocsag_bit(pocsag_t *d,unsigned b){
 d->shift=(d->shift<<1)|(b&1u);
 if(!d->locked){
  // Preamble is alternating symbols in either polarity. Do not wait for a full
  // sync word on every background probe; only a real preamble extends it.
  bool lvl=(b&1u)!=0;
  if(d->preamble_valid && lvl!=d->preamble_level) {
   if(d->preamble_run<32u)d->preamble_run++;
  } else d->preamble_run=1;
  d->preamble_valid=true;d->preamble_level=lvl;
  if(d->preamble_run>=24u)d->preamble_seen=true;
  if(d->shift==SYNC||d->shift==~SYNC){d->locked=true;d->inverted=d->shift!=SYNC;d->count=0;d->slot=0;d->syncs++;d->preamble_seen=false;}
  return;
 }
 if(++d->count!=32)return;
 d->count=0;uint32_t w=d->inverted?~d->shift:d->shift;
 if(d->slot==16){if(w==SYNC){d->slot=0;d->syncs++;}else{d->rejected++;pocsag_gap(d);}return;}
 unsigned slot=d->slot++;int n=pocsag_correct(&w);
 if(n<0){d->rejected++;finish(d,true);return;}d->corrected+=(unsigned)n;
 if(w==IDLE){finish(d,false);return;}
 if(!(w>>31)){finish(d,false);d->cap=((w>>13)&0x3ffffu)*8u+slot/2;d->function=(w>>11)&3u;d->active=d->all||d->cap==d->filter;memset(d->data,0,sizeof d->data);return;}
 if(!d->active)return;
 for(int i=30;i>=11;i--){if(d->bits==POCSAG_MAX_BITS){d->truncated=true;break;}unsigned k=d->bits++;d->data[k/8]|=((w>>i)&1u)<<(7-k%8);}
}
unsigned pocsag_text(const uint8_t *p,unsigned bits,bool numeric,char *out,unsigned size){
 static const char digits[]="0123456789*U -)(";unsigned n=0,width=numeric?4:7;
 if(!size)return 0;
 for(unsigned i=0;i+width<=bits&&n+1<size;i+=width){unsigned c=0;for(unsigned j=0;j<width;j++)c|=((p[(i+j)/8]>>(7-(i+j)%8))&1u)<<j;
 if(!numeric&&(c==0||c==3||c==4))break;
 out[n++]=numeric?digits[c]:(c>=32&&c<127?(char)c:'?');}out[n]=0;return n;
}
