#!/usr/bin/env python3
"""fieldtypes.py <cil_probe dir> <assembly> <type-name>... : static/instance fields declared with one of the types"""
import sys
sys.path.insert(0, sys.argv[1])
from cil_probe import Assembly, T_FIELD
asm = Assembly(sys.argv[2]); want = set(sys.argv[3:])
n = len(asm.tables[T_FIELD]) if hasattr(asm, "tables") else None
rid = 1
while True:
    try: row = asm.row(T_FIELD, rid)
    except Exception: break
    flags, name, sig = row
    blob = asm.blob_at(sig)
    try:
        t, _ = asm._sigtype(blob, 1)
        if t in want: print(("static " if flags & 0x10 else "") + asm.field_name(rid), t)
    except Exception: pass
    rid += 1
