#include <assert.h>
#include "radio/hh_listen.h"
int main(void) {
 assert(hh_service_n(HH_FRS)==22 && hh_service_n(HH_GMRS)==30 && hh_service_n(HH_MURS)==5);
 assert(hh_service_hz(HH_FRS,0)==462562500 && hh_service_hz(HH_FRS,6)==462712500);
 assert(hh_service_hz(HH_FRS,7)==467562500 && hh_service_hz(HH_FRS,13)==467712500);
 assert(hh_service_hz(HH_FRS,14)==462550000 && hh_service_hz(HH_FRS,21)==462725000);
 assert(hh_service_hz(HH_GMRS,22)==467550000 && hh_service_hz(HH_GMRS,29)==467725000);
 assert(hh_service_hz(HH_MURS,0)==151820000 && hh_service_hz(HH_MURS,4)==154600000);
 return 0;
}
