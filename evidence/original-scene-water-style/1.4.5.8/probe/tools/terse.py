#!/usr/bin/env python3
"""terse.py <file.il> : print an IL listing compactly (one short token per instruction, ';' separated)."""
import re, sys
R = [("Terraria.SceneMetrics::", "SM."), ("Terraria.Main::", "M."), ("Microsoft.Xna.Framework.", ""),
     ("Terraria.Tile::", "T."), ("get_SceneMetrics()", "SMx"), ("Terraria.", ""), ("callvirt", "cv"), ("ldc.i4", "#"),
     ("ldfld", "f"), ("ldsfld", "sf"), ("stloc", "st"), ("ldloc", "ld")]
out = []
for line in open(sys.argv[1]):
    m = re.match(r"\s+IL_([0-9a-f]+)\s+(.*)$", line.rstrip())
    if not m: continue
    s = re.sub(r"\s+", " ", m.group(2))
    for a, b in R: s = s.replace(a, b)
    out.append("%s:%s" % (m.group(1).lstrip("0") or "0", s))
print(" ; ".join(out))
