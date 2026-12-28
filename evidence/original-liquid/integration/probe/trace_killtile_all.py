"""Vanilla KillTile(x, y, false, false, false) on real instances of every single-cell type the liquid code
kills, each from Main.rand = new UnifiedRandom(seed): draws taken and items created.
Output ../trace/killtile_all.vanilla.json (input for replay's kill-check)."""
import sys, os, json
sys.path.insert(0, "tools")
import wld_probe as W
from intlib import *
import rec
TYPES = [3, 24, 61, 71, 73, 74, 110, 113, 201, 4, 51]
data = open(WORLD, "rb").read()
r = W.R(data); fh = W.parse_file_header(r); r.p = fh["section_offsets_raw"][0]
wh, _ = W.parse_world_header(r); X, Y = wh["maxTilesX"], wh["maxTilesY"]
r.p = fh["section_offsets_raw"][1]; t, _ = W.parse_tiles(r, X, Y, fh["frame_important"])
picked, taken = [], set()
for ty in TYPES:
    n = 0
    for x in range(10, X - 10, 3):
        if n >= 20: break
        for y in range(10, Y - 10):
            i = x * Y + y
            if t.type[i] == ty and not any((x + dx, y + dy) in taken for dx in range(-2, 3) for dy in range(-2, 3)):
                picked.append((ty, x, y, t.frame_x[i], t.frame_y[i], t.wall[i])); taken.add((x, y)); n += 1
                break
s = IStream(); boot(s)
s.items("i_start")
for k, (ty, x, y, fx, fy, w) in enumerate(picked):
    s.seedrand(9000 + k); s.rng("a%d" % k)
    s.callm2s("c", "Terraria.WorldGen", "KillTile", [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", False)])
    s.rng("b%d" % k); s.items("i%d" % k)
data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "trace_kt_all", s.end(), check=False)
if not ok: raise SystemExit("\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:3000])
by = dict(s.decode(data)); seed = lambda p: [by["%s.s%d" % (p, i)] for i in range(56)]
out, prev_items = [], {i for i, _, _ in by["i_start"]}
for k, (ty, x, y, fx, fy, w) in enumerate(picked):
    items = by["i%d" % k]; new = [[tt, n] for i, tt, n in items if i not in prev_items]; prev_items = {i for i, _, _ in items}
    out.append(dict(type=ty, x=x, y=y, frame=[fx, fy], wall=w, seed=9000 + k,
                    draws=rec.draws(0, seed("a%d" % k), seed("b%d" % k))[0], seedArrayAfter=seed("b%d" % k), items=new))
json.dump(out, open(os.path.join(HERE, "..", "trace", "killtile_all.vanilla.json"), "w"))
from collections import Counter
print(len(out), "kills;", Counter(o["type"] for o in out))
print("draws by type:", {ty: sorted(Counter(o["draws"] for o in out if o["type"] == ty).items()) for ty in TYPES})
