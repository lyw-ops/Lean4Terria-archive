#!/usr/bin/env python3
"""xref.py <assembly> <substring> [<substring> ...] : list methods whose IL references a token whose
printed form contains any substring (callers of a method, readers/writers of a field). Read-only."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cil_probe as cp
asm = cp.Assembly(sys.argv[1]); subs = sys.argv[2:]
for t, m, rid, rva in asm.methods():
    if not rva: continue
    try: body = asm.body(rva)
    except Exception: continue
    for o, name, v, kind in cp.decode(body):
        if kind == "tok":
            s = asm.token(v)
            for q in subs:
                if q in s:
                    print("%s::%s IL_%04x %s %s" % (t, m, o, name, s))
