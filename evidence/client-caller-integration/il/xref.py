"""List methods of an assembly whose IL mentions a member name (read-only)."""
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
import cil_probe, io, contextlib
asm = cil_probe.Assembly(sys.argv[2])
needle = sys.argv[3]
seen = set()
for t, m, rid, rva in asm.methods():
    if (t, m) in seen: continue
    seen.add((t, m))
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            cil_probe.cmd_il(asm, t, m)
    except BaseException as e:
        continue
    for line in buf.getvalue().splitlines():
        if needle in line:
            print(t + "::" + m, line.strip())
