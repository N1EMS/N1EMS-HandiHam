// SPDX-License-Identifier: MIT
#include <assert.h>
#include <stdio.h>
#include "radio/hh_auto_tx.h"
int main(void) {
  unsigned checks=0;
  const uint32_t f[]={144000000,148000000,222000000,225000000,420000000,450000000,902000000,928000000,
  143999999,148000001,221999999,225000001,419999999,450000001,901999999,928000001,
  453050000,464500000,467762500,469562500,156800000,121900000,0};
  for(unsigned i=0;i<sizeof f/sizeof f[0];i++)for(unsigned j=0;j<sizeof f/sizeof f[0];j++)
   for(unsigned ro=0;ro<2;ro++)for(unsigned cv=0;cv<2;cv++){
    assert(hh_auto_aprs_allowed(ro,f[i],f[j])==(!ro && i<8 && j<8));checks++;
    assert(hh_auto_vox_allowed(ro,cv,f[i],f[j])==(!ro && (cv || (i<8 && j<8))));checks++;
   }
  printf("Automatic TX policy: %u checks passed\n",checks);
}
