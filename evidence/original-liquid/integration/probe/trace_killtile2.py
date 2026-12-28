"""Split the 3 KillTile draws of a short-grass plant (type 3): (a) KillTile(noItem=true); (b) the cell cleared
(fresh Tile) then SquareTileFrame(x, y, true); (c) TileFrame of each 3x3 cell one by one after clearing."""
import sys, os, json
from trace_killtile import plants
from intlib import *
import rec
ps = plants(3, 30)
s = IStream(); boot(s); plan = []
for k, (x, y, fx, fy) in enumerate(ps[:6]):
    s.seedrand(7000 + k); s.rng("a%d" % k)
    s.callm2s("c", "Terraria.WorldGen", "KillTile", [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", True)])
    s.rng("b%d" % k); plan.append(("noItem", k, x, y))
for k, (x, y, fx, fy) in enumerate(ps[6:12]):
    j = 100 + k
    s.tile(dict(x=x, y=y, type=0, active=False))
    s.seedrand(7000 + j); s.rng("a%d" % j)
    s.callm2s("c", "Terraria.WorldGen", "SquareTileFrame", [("i32", x), ("i32", y), ("bool", True)])
    s.rng("b%d" % j); plan.append(("square", j, x, y))
for k, (x, y, fx, fy) in enumerate(ps[12:15]):
    j = 200 + k
    s.tile(dict(x=x, y=y, type=0, active=False))
    s.seedrand(7000 + j); s.rng("c%d.0" % j); n = 0
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            s.callm2s("c", "Terraria.WorldGen", "TileFrame", [("i32", x + dx), ("i32", y + dy), ("bool", dx == 0 and dy == 0), ("bool", False)])
            n += 1; s.rng("c%d.%d" % (j, n))
    s.dump_tiles("t%d" % j, x - 1, y - 1, x + 1, y + 1)
    plan.append(("frames", j, x, y))
data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "trace_kt2", s.end(), check=False)
if not ok: raise SystemExit("\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:3000])
by = dict(s.decode(data))
seed = lambda p: [by["%s.s%d" % (p, i)] for i in range(56)]
out = []
for kind, j, x, y in plan:
    if kind in ("noItem", "square"):
        out.append(dict(kind=kind, x=x, y=y, draws=rec.draws(0, seed("a%d" % j), seed("b%d" % j))[0]))
    else:
        cur, inext, per = seed("c%d.0" % j), 0, []
        for n in range(1, 10):
            nxt = seed("c%d.%d" % (j, n)); d, inext = rec.draws(inext, cur, nxt); per.append(d); cur = nxt
        raw = by["t%d" % j]; types = []
        for i in range(9):
            t, fl = struct.unpack_from("<HB", raw, i * 12); types.append(t if fl & 1 else None)
        out.append(dict(kind=kind, x=x, y=y, draws_per_cell_columnwise=per, types_columnwise=types))
json.dump(out, open(os.path.join(HERE, "..", "trace", "killtile_3_split.json"), "w"), indent=1)
for o in out: print(o)
