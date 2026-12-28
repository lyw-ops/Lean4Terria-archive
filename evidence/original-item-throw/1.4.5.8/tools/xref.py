#!/usr/bin/env python3
"""xref.py <cil_probe dir> <assembly> <op,...> <pattern>... : every IL site whose token text contains a pattern"""
import sys
sys.path.insert(0, sys.argv[1])
from cil_probe import Assembly, decode
asm = Assembly(sys.argv[2]); ops = set(sys.argv[3].split(",")); pats = sys.argv[4:]
for t, m, rid, rva in asm.methods():
    if not rva: continue
    try: ins = list(decode(asm.body(rva)))
    except Exception: continue
    for o, name, v, kind in ins:
        if kind == "tok" and name in ops:
            txt = asm.token(v)
            if any(p in txt for p in pats): print("%s::%s IL_%04x %s %s" % (t, m, o, name, txt))
