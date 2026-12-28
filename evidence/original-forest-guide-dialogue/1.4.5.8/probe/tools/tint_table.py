#!/usr/bin/env python3
"""Extract the AI_001_Slimes item tint table (IL_09d5..IL_154f): for `ai[1] == item` the slime colour becomes
Color((R*19 + r)/20, (G*19 + g)/20, (B*19 + b)/20, (A*19 + a)/20).  Prints `item r g b a` lines, and `default r g b a`
for the final unconditional block if there is one."""
import sys, re
L = [l for l in open(sys.argv[1]).read().splitlines() if l.startswith("  IL_")]
off = lambda l: int(l.split()[0][3:], 16)
L = [l for l in L if 0x09d5 <= off(l) < 0x154f]
item, adds, out = None, [], []
for i, l in enumerate(L):
    p = l.split()
    if len(p) >= 3 and p[1] == "ldc.r4" and i >= 1 and "op98" in L[i - 1]:
        item, adds = float(p[2]), []
    if p[1] == "mul" and i >= 1 and "ldc.i4     19" in L[i - 1]:
        if "ldc.i4" in L[i + 1] and L[i + 2].split()[1] == "add": adds.append(int(L[i + 1].split()[2]))
        elif "ldc.i4     20" in L[i + 1] and L[i + 2].split()[1] == "div": adds.append(0)
    if p[1] == "newobj" and "Color::.ctor" in l:
        out.append((item, adds)); adds = []
for it, a in out: print(("default" if it is None else "%d" % it), *a)
