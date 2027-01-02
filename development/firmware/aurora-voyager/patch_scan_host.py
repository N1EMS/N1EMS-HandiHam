#!/usr/bin/env python3
"""Adapt the existing host-only simulator to the new codeplug API."""
from pathlib import Path
import sys

STUB = """
/* Voyager: the legacy host simulator has no physical-zone KV storage.
 * Unconfigured P2/P3 remain absent. Real firmware uses core/codeplug/codeplug.c.
 * The separate priority engine/storage tests exercise nonzero P2/P3. */
#include <stdint.h>
#include "codeplug/codeplug.h"
void codeplug_voyager_extra_priority(uint16_t index,uint16_t extra[2])
{
    (void)index;
    extra[0]=0;
    extra[1]=0;
}
"""

def patch(root):
    root=Path(root)
    stub=root/'tests/host/sim/codeplug_copy_stub.c'
    header=root/'core/codeplug/codeplug.h'
    impl=root/'core/codeplug/codeplug.c'
    decl='void codeplug_voyager_extra_priority(uint16_t index,uint16_t extra[2]);'
    if decl not in header.read_text() or 'void codeplug_voyager_extra_priority(' not in impl.read_text():
        raise ValueError('Voyager codeplug API not patched')
    s=stub.read_text()
    if 'codeplug_voyager_extra_priority' in s:
        raise ValueError('Host stub already contains Voyager priority API; refusing duplicate')
    stub.write_text(s.rstrip()+'\n'+STUB)
    print('Host simulator updated: absent extra priorities, production implementation unchanged.')

if __name__=='__main__':
    patch(sys.argv[1])
