/* HandiHam experimental selective call, 8 kHz PCM, Q14 Goertzel. */
typedef struct { uint32_t freq; uint8_t n,tx; uint16_t hz[5],ms[5],blocks[5]; int32_t coef[5]; } hh_sel_cfg;
static const hh_sel_cfg hh_sel_configs[] = { @ROWS@ };
static const hh_sel_cfg *hh_sel_find(uint32_t hz) {
 for (unsigned i=0;i<sizeof(hh_sel_configs)/sizeof(hh_sel_configs[0]);i++) if(hh_sel_configs[i].freq==hz) return &hh_sel_configs[i];
 return NULL;
}
static struct { int32_t a[5],b[5]; uint32_t energy; unsigned samples,step,run,gap; bool latched; } hh_sel;
static void hh_sel_reset(void) { memset(&hh_sel,0,sizeof(hh_sel)); }
static bool hh_sel_feed(const hh_sel_cfg *c,const int16_t *pcm,unsigned n) {
 bool hit=false;
 for(unsigned j=0;j<n;j++) {
  int32_t x=pcm[j]/32; hh_sel.energy+=(uint32_t)(x*x);
  for(unsigned k=0;k<c->n;k++) {
   int32_t v=x+(int32_t)(((int64_t)c->coef[k]*hh_sel.a[k])>>14)-hh_sel.b[k];
   hh_sel.b[k]=hh_sel.a[k]; hh_sel.a[k]=v;
  }
  if(++hh_sel.samples<160) continue;
  int best=-1; int64_t peak=0,second=0;
  for(unsigned k=0;k<c->n;k++) {
   bool duplicate=false; for(unsigned i=0;i<k;i++) if(c->hz[i]==c->hz[k]) duplicate=true; if(duplicate) continue;
   int64_t a=hh_sel.a[k],b=hh_sel.b[k];
   int64_t p=a*a+b*b-((a*b*c->coef[k])>>14);
   if(p>peak){second=peak;peak=p;best=(int)k;} else if(p>second) second=p;
  }
  if(hh_sel.energy<1600 || peak<(int64_t)hh_sel.energy*35 || peak<second*2) best=-1;
  if(hh_sel.latched) { if(best<0){if(++hh_sel.gap>=10){hh_sel.latched=false;hh_sel.gap=0;}}else hh_sel.gap=0; }
  else {
   unsigned k=hh_sel.step;
   if(best>=0 && c->hz[best]==c->hz[k]) { hh_sel.run++; hh_sel.gap=0; }
   else if(hh_sel.run>=c->blocks[k] && k+1<c->n && best>=0 && c->hz[best]==c->hz[k+1]) {hh_sel.step++;hh_sel.run=1;hh_sel.gap=0;}
   else if(best<0 && hh_sel.run>=c->blocks[k] && ++hh_sel.gap<=2) { /* short gap */ }
   else {hh_sel.step=0;hh_sel.run=(best>=0 && c->hz[best]==c->hz[0]);hh_sel.gap=0;}
   if(hh_sel.step+1==c->n && hh_sel.run>=c->blocks[c->n-1]) {hit=true;hh_sel.latched=true;hh_sel.step=hh_sel.run=hh_sel.gap=0;}
  }
  memset(hh_sel.a,0,sizeof(hh_sel.a));memset(hh_sel.b,0,sizeof(hh_sel.b));hh_sel.energy=hh_sel.samples=0;
 }
 return hit;
}
