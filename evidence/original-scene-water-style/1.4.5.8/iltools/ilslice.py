#!/usr/bin/env python3
"""Constant-folding slicer for a cil_probe IL listing: projectile fields with known values (type, aiStyle, ...)
are constants; locals that only hold constants propagate; conditional branches on constants are folded.
Prints the reachable instructions in offset order, marking folded branches.
usage: ilslice.py <il file> <type> [field=value ...] > out"""
import re, sys
from collections import defaultdict
path, ptype = sys.argv[1], int(sys.argv[2])
KNOWN = {"type": ptype}
for kv in sys.argv[3:]:
    k, v = kv.split("="); KNOWN[k] = int(v)
ARRAYS = {}   # e.g. projPet -> {960: 1}
INS = []
for line in open(path):
    m = re.match(r"\s+IL_([0-9a-f]+)\s+(\S+)\s*(.*)$", line)
    if m: INS.append((int(m.group(1), 16), m.group(2), m.group(3).strip()))
IDX = {off: i for i, (off, _, _) in enumerate(INS)}
def target(arg):
    m = re.match(r"IL_([0-9a-f]+)", arg); return int(m.group(1), 16) if m else None
COND = {"beq", "bne.un", "blt", "bgt", "ble", "bge", "blt.un", "bgt.un", "ble.un", "bge.un", "brtrue", "brfalse"}
TOP, ARG0 = ("T",), ("ARG0",)
OPMAP = {"op5f": "and", "op60": "or", "op61": "xor", "op5a": "mul"}
def norm(op):
    op = OPMAP.get(op, op)
    return op[:-2] if op.endswith(".s") else op
def locnum(op, arg):
    if op.startswith(("ldloc.", "stloc.")) and op[6:].isdigit(): return int(op[6:])
    return int(arg)
def step(i, state):
    """abstract execution of instruction i: returns list of (next index, state)"""
    off, op, arg = INS[i]; o = norm(op); stack, loc = list(state[0]), dict(state[1])
    def pop():
        return stack.pop() if stack else TOP
    def push(v): stack.append(v)
    nxt = i + 1
    if o.startswith("ldc.i4"):
        v = arg if arg else o.split(".")[-1]
        try: push(int(v.replace("m1", "-1"), 0) if v != "m1" else -1)
        except ValueError: push(TOP)
    elif o == "ldarg.0": push(ARG0)
    elif o == "ldfld":
        obj = pop(); f = arg.split("::")[-1]
        push(KNOWN[f] if obj == ARG0 and f in KNOWN and "Projectile::" in arg else TOP)
    elif o.startswith("ldloc") and not o.startswith("ldloca"): push(loc.get(locnum(o, arg), TOP))
    elif o.startswith("stloc"): loc[locnum(o, arg)] = pop()
    elif o in ("ceq", "cgt", "clt", "cgt.un", "clt.un", "add", "sub", "mul", "and", "or", "xor"):
        b, a = pop(), pop()
        if isinstance(a, int) and isinstance(b, int):
            push({"ceq": int(a == b), "cgt": int(a > b), "clt": int(a < b), "cgt.un": int(a > b), "clt.un": int(a < b),
                  "add": a + b, "sub": a - b, "mul": a * b, "and": a & b, "or": a | b, "xor": a ^ b}[o])
        else: push(TOP)
    elif o == "dup": v = pop(); push(v); push(v)
    elif o == "pop": pop()
    elif o in ("br", "leave"): return [(IDX[target(arg)], (tuple(stack), loc))], None
    elif o in ("ret", "throw", "endfinally"): return [], None
    elif o in COND:
        if o in ("brtrue", "brfalse"): a = pop(); b = 0; cond = None
        else: b, a = pop(), pop()
        t = IDX[target(arg)]; st = (tuple(stack), loc)
        if isinstance(a, int) and (o in ("brtrue", "brfalse") or isinstance(b, int)):
            taken = {"brtrue": a != 0, "brfalse": a == 0, "beq": a == b, "bne.un": a != b, "blt": a < b, "bgt": a > b, "ble": a <= b,
                     "bge": a >= b, "blt.un": a < b, "bgt.un": a > b, "ble.un": a <= b, "bge.un": a >= b}[o]
            return [((t if taken else nxt), st)], ("taken" if taken else "not taken")
        return [(t, st), (nxt, st)], None
    elif o == "switch":
        a = pop(); ts = [IDX[int(x, 16)] for x in re.findall(r"IL_([0-9a-f]+)", arg)]
        st = (tuple(stack), loc)
        if isinstance(a, int): return [((ts[a] if 0 <= a < len(ts) else nxt), st)], "case %d" % a
        return [(t, st) for t in ts] + [(nxt, st)], None
    else:
        stack = []   # unknown stack effect: forget the stack (values below are not needed for local patterns)
        if o.startswith(("ldsfld", "ldfld", "call", "callvirt", "ldloca", "ldflda", "ldsflda", "ldelem", "newobj", "conv", "ldc.r", "ldarg", "ldnull", "ldstr", "ldlen", "neg", "div", "rem", "op")): push(TOP)
    return [(nxt, (tuple(stack), loc))], None

def merge(a, b):
    if a is None: return b
    sa, la = a; sb, lb = b
    s = tuple(x if x == y else TOP for x, y in zip(sa, sb)) if len(sa) == len(sb) else ()
    l = {k: (la.get(k, TOP) if la.get(k, TOP) == lb.get(k, TOP) else TOP) for k in set(la) | set(lb)}
    return (s, l)
states = {0: ((), {})}; work = [0]; reach = set(); note = {}
while work:
    i = work.pop()
    if i >= len(INS): continue
    reach.add(i)
    outs, n = step(i, states[i])
    if n: note[i] = n
    else: note.pop(i, None)
    for j, st in outs:
        old = states.get(j); new = merge(old, st)
        if old != new: states[j] = new; work.append(j)
kept = sorted(reach)
print("# %d of %d instructions reachable for type %d (%s)" % (len(kept), len(INS), ptype, KNOWN))
prev = None
for i in kept:
    off, op, arg = INS[i]
    if prev is not None and i != prev + 1: print("  ...")
    print("  IL_%04x %-10s %s%s" % (off, op, arg, ("    ; FOLDED " + note[i]) if i in note else ""))
    prev = i
