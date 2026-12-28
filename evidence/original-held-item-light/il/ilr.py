#!/usr/bin/env python3
"""ilr.py <il-file> <hex-start> <hex-end>: print a compact slice of an IL dump (read-only helper)."""
import re,sys
f,a,b=sys.argv[1],int(sys.argv[2],16),int(sys.argv[3],16)
out=[]
for l in open(f):
    m=re.match(r'\s+IL_([0-9a-f]+)\s+(\S+)\s*(.*)',l)
    if not m: continue
    o=int(m.group(1),16)
    if a<=o<b:
        arg=m.group(3).replace('Microsoft.Xna.Framework.','').replace('Terraria.','').replace('Utilities.UnifiedRandom::','Rand::')
        out.append(f"{m.group(1)} {m.group(2)} {arg}".strip())
print('\n'.join(out))
