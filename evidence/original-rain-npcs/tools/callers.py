"""List methods (optionally limited to type prefix) whose IL references a token whose name contains NEEDLE."""
import sys
sys.path.insert(0, __import__('os').path.dirname(__file__))
from cil_probe import Assembly, decode
asm = Assembly(sys.argv[1]); needle = sys.argv[2]; prefix = sys.argv[3] if len(sys.argv) > 3 else ""
for t, m, rid, rva in asm.methods():
    if not rva or not t.startswith(prefix): continue
    try:
        for o, name, v, kind in decode(asm.body(rva)):
            if kind == "tok":
                try: s = asm.token(v)
                except Exception: continue
                if needle in s: print(f"{t}::{m} IL_{o:04x} {name} {s}")
    except Exception as e: print("ERR", t, m, e, file=sys.stderr)
