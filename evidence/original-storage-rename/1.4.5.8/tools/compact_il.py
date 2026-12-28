#!/usr/bin/env python3
"""compact_il.py <in.il> [skip-substring...] : one line per method, short operands"""
import re, sys
t = open(sys.argv[1]).read(); skip = sys.argv[2:]
seen = set()
for b in t.split("== ")[1:]:
    lines = b.splitlines(); head = lines[0].split(" (")[0]
    if head in seen or any(s in head for s in skip): continue
    seen.add(head)
    ops = []
    for l in lines[1:]:
        m = re.match(r"\s+IL_(\w+) (\S+)\s*(.*)", l)
        if not m: continue
        off, op, arg = m.groups()
        for a, c in [("Terraria.GameContent.UI.States.UIVirtualKeyboard::", "VK."), ("Terraria.GameContent.UI.Elements.", ""),
                     ("Terraria.UI.", ""), ("Microsoft.Xna.Framework.", ""), ("Terraria.", ""), ("typespec::", "ts."), ("System.", "")]:
            arg = arg.replace(a, c)
        ops.append(f"{off}:{op} {arg}".strip())
    print("## " + head.replace("Terraria.GameContent.UI.", "").replace("Terraria.UI.", "") + "\n" + " | ".join(ops))
