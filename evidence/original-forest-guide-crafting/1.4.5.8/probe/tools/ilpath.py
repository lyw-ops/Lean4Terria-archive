#!/usr/bin/env python3
"""ilpath.py <file.il> preds <IL_xxxx>   : instructions that reach the label (fall-through or branch)
   ilpath.py <file.il> range <IL_a> <IL_b> : print the listing between two offsets"""
import re, sys
lines = [l.rstrip("\n") for l in open(sys.argv[1]) if l.strip().startswith("IL_")]
ins = []
for l in lines:
    m = re.match(r"\s*IL_([0-9a-f]+)\s+(\S+)\s*(.*)", l)
    ins.append((int(m.group(1), 16), m.group(2), m.group(3).strip(), l.strip()))
idx = {o: i for i, (o, _, _, _) in enumerate(ins)}
END = ("ret", "br", "br.s", "throw", "leave", "leave.s", "rethrow")
def preds(t):
    out = []
    i = idx[t]
    if i > 0 and ins[i - 1][1] not in END: out.append(("fall", ins[i - 1][3]))
    for o, op, arg, l in ins:
        if op.startswith("b") or op.startswith("leave") or op == "switch":
            if ("IL_%04x" % t) in arg.split() or ("IL_%04x" % t) in arg: out.append(("jump", l))
    return out
if sys.argv[2] == "preds":
    for k, l in preds(int(sys.argv[3][3:], 16)): print(k, l)
else:
    a, b = int(sys.argv[3][3:], 16), int(sys.argv[4][3:], 16)
    for o, op, arg, l in ins:
        if a <= o <= b: print(l)
