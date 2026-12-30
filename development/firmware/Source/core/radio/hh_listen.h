#ifndef HH_LISTEN_H
#define HH_LISTEN_H
#include <stdint.h>
enum { HH_EXIT, HH_FM, HH_WX, HH_MARINE, HH_FRS, HH_GMRS, HH_MURS };
enum { HH_OPEN, HH_PREV, HH_NEXT, HH_SEEK_DOWN, HH_SEEK_UP, HH_STOP, HH_BEST, HH_CH16, HH_TONE_NEXT, HH_TONE_PREV, HH_PRIORITY, HH_SAVE_PRIORITY, HH_WX_ALERT, HH_SELECT=100 };
static const uint32_t hh_wx_hz[]={162550000u,162400000u,162475000u,162425000u,162450000u,162500000u,162525000u};
/* Shared international simplex voice channels; no DSC or duplex TX. */
static const uint8_t hh_marine_ch[]={6,8,9,10,11,12,13,14,15,16,17,67,68,69,71,72,73,74,77};
static const uint32_t hh_marine_hz[]={156300000u,156400000u,156450000u,156500000u,156550000u,156600000u,156650000u,156700000u,156750000u,156800000u,156850000u,156375000u,156425000u,156475000u,156575000u,156625000u,156675000u,156725000u,156875000u};
#define HH_WX_N (sizeof hh_wx_hz/sizeof *hh_wx_hz)
#define HH_MARINE_N (sizeof hh_marine_hz/sizeof *hh_marine_hz)
/* FCC 95.563, 95.1763, 95.2763: receive only. */
static inline uint32_t hh_service_hz(unsigned k,unsigned i)
{
 if(k==HH_WX) return hh_wx_hz[i];
 if(k==HH_MARINE) return hh_marine_hz[i];
 if(k==HH_MURS) { static const uint32_t f[]={151820000u,151880000u,151940000u,154570000u,154600000u}; return f[i]; }
 if(i<7) return 462562500u+i*25000u;
 if(i<14) return 467562500u+(i-7)*25000u;
 if(i<22) return 462550000u+(i-14)*25000u;
 return 467550000u+(i-22)*25000u;
}
static inline unsigned hh_service_n(unsigned k)
{
 return k==HH_WX?HH_WX_N:k==HH_MARINE?HH_MARINE_N:k==HH_FRS?22:k==HH_GMRS?30:k==HH_MURS?5:206;
}
static inline const char *hh_service_name(unsigned k)
{
 return k==HH_FM?"Broadcast FM":k==HH_WX?"NOAA Weather":k==HH_MARINE?"Marine (RX)":k==HH_FRS?"FRS (RX)":k==HH_GMRS?"GMRS (RX)":"MURS (RX)";
}
#endif
