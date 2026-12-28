"""ASCII map of a tile rectangle of the seed42 copy. usage: terrain.py x0 y0 x1 y1
# solid, = platform(19), C chest(21/467), D dresser(88), o other non-solid tile, w wall only, . air"""
import sys, json
from craftlib import *
x0, y0, x1, y1 = map(int, sys.argv[1:5])
s = CStream(); setup_native(s, [(0, 3506, 1)])
s.dump_arr("solid", "Terraria.Main", "tileSolid", "bool")
s.dump2("b", x0, y0, x1, y1)
res, _ = run_named("terrain", s); r = dict(res)
solid = set(v for v in r["solid"] if not isinstance(v, tuple)); c = cells2(r["b"], x0, y0, x1, y1)
def ch(t):
    if not t["active"]: return "w" if t["wall"] else "."
    if t["type"] in (21, 467): return "C"
    if t["type"] == 88: return "D"
    if t["type"] == 19: return "="
    return "#" if t["type"] in solid else "o"
print("     " + "".join(str((x // 10) % 10) if x % 10 == 0 else " " for x in range(x0, x1 + 1)))
for y in range(y0, y1 + 1): print("%4d " % y + "".join(ch(c[(x, y)]) for x in range(x0, x1 + 1)))
