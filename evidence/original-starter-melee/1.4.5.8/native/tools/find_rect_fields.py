import sys
sys.path.insert(0, __import__("os").path.dirname(__file__))
from cil_probe import *
a = Assembly(sys.argv[1])
n = a.rows[T_FIELD] if hasattr(a, "rows") else None
for rid in range(1, n + 1):
    flags, name, sig = a.row(T_FIELD, rid)
    if not flags & 0x10: continue
    b = a.blob_at(sig)
    if len(b) >= 2 and b[1] == 0x11:
        t, _ = a._sigtype(b, 1)
        if t == "Rectangle": print(hex(0x04000000 | rid), flags, a.field_name(rid))
