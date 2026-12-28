"""Evaluate ApplyTileLight's compiled type-dispatch tree (IL_002d..IL_06c6, V_4 = tile.type)
for every UInt16 type; print type ranges -> first non-dispatch IL label.  Provenance only."""
import re, sys, json
from pathlib import Path
src = next(Path(sys.argv[1]).glob("TileLightScanner.ApplyTileLight-100672134.il"))
ins, at = [], {}
for line in src.read_text().splitlines():
    m = re.match(r"IL_([0-9a-f]{4}): (\S+)(?: (.*))?$", line)
    if m: at[int(m.group(1),16)] = len(ins); ins.append((int(m.group(1),16), m.group(2), m.group(3) or ""))
START, END = 0x002d, 0x06cb
def lab(s): return int(s.split("IL_")[1][:4],16)
def ci4(op, opd):
    if op.startswith("ldc.i4.") and op != "ldc.i4.s": return int(op[7:]) if op[7:] != "m1" else -1
    return int(opd)
def run(t):
    pc, st = at[START], []
    while True:
        off, op, opd = ins[pc]
        if not (START <= off < END): return off
        if op == "ldloc.s": st.append(t)
        elif op.startswith("ldc.i4"): st.append(ci4(op, opd))
        elif op == "sub": b=st.pop(); a=st.pop(); st.append((a-b) & 0xffffffff)
        elif op == "switch":
            v = st.pop(); tg = [int(x[3:],16) for x in opd.split(",")]
            if v < len(tg): pc = at[tg[v]]; continue
        elif op in ("br","br.s"): pc = at[lab(opd)]; continue
        else:
            b=st.pop(); a=st.pop(); u=lambda x: x & 0xffffffff
            c = {"bgt.un":u(a)>u(b),"bgt.un.s":u(a)>u(b),"ble.un":u(a)<=u(b),"ble.un.s":u(a)<=u(b),
                 "beq":a==b,"beq.s":a==b,"bne.un":a!=b,"bne.un.s":a!=b}[op]
            if c: pc = at[lab(opd)]; continue
        pc += 1
res = {}
for t in range(65536): res.setdefault(run(t), []).append(t)
print(json.dumps({f"IL_{k:04x}": v for k, v in sorted(res.items()) if k != 0x45a8}))
print("epilogue count", len(res.get(0x45a8, [])), file=sys.stderr)
