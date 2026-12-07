#include <assert.h>
#include <string.h>
#include "aprs/aprs_fmt.h"
int main(void) {
 aprs_report_t r={0}; r.pos.lat=368500000;r.pos.lon=-763000000;
 r.pos.course=APRS_COURSE_NONE;r.pos.speed_kn=APRS_SPEED_NONE;r.pos.alt_m=APRS_ALT_NONE;
 r.pos.sym_table='/';r.pos.sym_code='X';r.comment="FOUND SUBJECT";
 char p[96],item[110]=")#TEST1234"; size_t n=aprs_build_position(&r,p,sizeof p);
 assert(n && p[0]=='!'); memcpy(item+10,p,n);
 aprs_parsed_t v; ax25_addr_t dst={0};
 assert(aprs_parse(&dst,(const uint8_t*)item,n+10,&v));
 assert(v.type==APRS_T_ITEM && v.has_pos && !v.killed && !strcmp(v.name,"#TEST1234"));
 assert(v.text_len==strlen("FOUND SUBJECT") && !memcmp(v.text,"FOUND SUBJECT",v.text_len));
 assert(v.pos.lat==r.pos.lat && v.pos.lon==r.pos.lon);
 return 0;
}
