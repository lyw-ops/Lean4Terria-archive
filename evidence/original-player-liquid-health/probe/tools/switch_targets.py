"""Print the targets of selected cases of the first `switch` in a method (default target too).
usage: switch_targets.py ASM Type Method case..."""
import sys, struct
sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0])
from cil_probe import Assembly, decode
asm = Assembly(sys.argv[1])
for t, m, rid, rva in asm.methods():
    if t == sys.argv[2] and m == sys.argv[3] and rva:
        code = asm.body(rva)
        for o, name, v, kind in decode(code):
            if name == "switch":
                cnt = v; base = o + 5 + 4 * cnt
                for c in sys.argv[4:]:
                    rel = struct.unpack_from("<i", code, o + 5 + 4 * int(c))[0]
                    print("case %s -> IL_%04x" % (c, base + rel))
                print("default -> IL_%04x" % base)
                break
        break
