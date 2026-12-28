#!/usr/bin/env python3
"""strsites.py <cil_probe dir> <assembly> <literal>... : methods that ldstr one of the literals"""
import sys
sys.path.insert(0, sys.argv[1])
from cil_probe import Assembly, decode
asm = Assembly(sys.argv[2]); want = set(sys.argv[3:])
for t, m, rid, rva in asm.methods():
    if not rva: continue
    try: ins = list(decode(asm.body(rva)))
    except Exception: continue
    for o, name, v, kind in ins:
        if name == "ldstr":
            s = asm.userstring(v & 0xFFFFFF)
            if s in want: print("%s::%s IL_%04x %r" % (t, m, o, s))
