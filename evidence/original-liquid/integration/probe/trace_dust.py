"""Draws taken by one vanilla KillTile_MakeTileDust call, per tile type, on synthetic single tiles in the sky
(x 1000.., y 100; frame (fx, fy) given), each from Main.rand = new UnifiedRandom(seed).  -> ../trace/dust_draws.json"""
import sys, os, json
from intlib import *
import rec
CASES = [(t, fx, fy) for t in (3, 24, 61, 71, 73, 74, 110, 113, 201, 4, 51) for fx, fy in ((0, 0), (18, 0), (144, 0))] + \
        [(t, 0, 0) for t in (5, 52, 62, 115, 205, 382, 528, 636, 32, 69, 352, 80, 27, 20, 185, 186, 187, 2, 0, 59, 60, 23, 109, 199)]
s = IStream(); boot(s)
for k, (t, fx, fy) in enumerate(CASES):
    x, y = 1000 + 3 * k, 100
    s.fill(x - 1, y - 1, x + 1, y + 1)
    s.tile(dict(x=x, y=y, type=t, active=True, frameX=fx, frameY=fy))
    s.seedrand(11000 + k); s.rng("a%d" % k)
    s.callm2s("c", "Terraria.WorldGen", "KillTile_MakeTileDust", [("i32", x), ("i32", y), ("tile", (x, y))])
    s.rng("b%d" % k)
data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "trace_dust", s.end(), check=False)
if not ok: raise SystemExit("\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:3000])
by = dict(s.decode(data)); seed = lambda p: [by["%s.s%d" % (p, i)] for i in range(56)]
out = [dict(type=t, frame=[fx, fy], draws=rec.draws(0, seed("a%d" % k), seed("b%d" % k))[0]) for k, (t, fx, fy) in enumerate(CASES)]
json.dump(out, open(os.path.join(HERE, "..", "trace", "dust_draws.json"), "w"), indent=0)
from collections import defaultdict
d = defaultdict(set)
for o in out: d[o["type"]].add(o["draws"])
print(dict(d))
