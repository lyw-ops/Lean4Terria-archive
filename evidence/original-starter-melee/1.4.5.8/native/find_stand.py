#!/usr/bin/env python3
"""For each locked chest of the seed42 copy, find a stand point (player tiles sx..sx+1, rows floor-3..floor-1 free of
solid tiles and lava/water, floor tiles solid) from which a chest cell is inside the right-click reach
(x: sx-5 .. sx+1+5, y: floor-3-3 .. floor-1+3). Prefers the nearest point.  -> work/stands.json"""
import json
from banklib import *
T = json.load(open("work/seed42_chest_tiles.json"))
want = [c for c in T if c["locked"]]
s = CStream(); host_base(s)
s.dump_arr("solid", "Terraria.Main", "tileSolid", "bool"); s.dump_arr("stop", "Terraria.Main", "tileSolidTop", "bool")
for c in want: s.dump2("b%d" % c["file_index"], c["x"] - 9, c["y"] - 7, c["x"] + 10, c["y"] + 8)
# world must be loaded for tiles: use the seed42 copy
s = CStream(); host_base(s, os.path.join(HERE, "work", "seed42_tree.wld"))
s.dump_arr("solid", "Terraria.Main", "tileSolid", "bool"); s.dump_arr("stop", "Terraria.Main", "tileSolidTop", "bool")
for c in want: s.dump2("b%d" % c["file_index"], c["x"] - 9, c["y"] - 7, c["x"] + 10, c["y"] + 8)
res, _ = run_named("find_stand", s); r = dict(res)
solid = set(v for v in r["solid"] if not isinstance(v, tuple)); top = set(v for v in r["stop"] if not isinstance(v, tuple))
out = {}
for c in want:
    x0, y0 = c["x"] - 9, c["y"] - 7; cells = cells2(r["b%d" % c["file_index"]], x0, y0, c["x"] + 10, c["y"] + 8)
    def blocked(x, y):
        t = cells.get((x, y)); return t is None or (t["active"] and t["type"] in solid and t["type"] not in top) or t["liquid"] > 0
    def floor_ok(x, y):
        t = cells.get((x, y)); return t is not None and t["active"] and (t["type"] in solid or t["type"] in top) and not t["inActive"]
    best = None
    for sx in range(x0 + 1, c["x"] + 9):
        for fl in range(y0 + 4, c["y"] + 8):
            if not (floor_ok(sx, fl) and floor_ok(sx + 1, fl)): continue
            if any(blocked(x, y) for x in (sx, sx + 1) for y in range(fl - 3, fl)): continue
            if any(cells[(x, y)]["active"] and cells[(x, y)]["type"] in (21, 467) for x in (sx, sx + 1) for y in range(fl - 3, fl)): continue
            reach = [(x, y) for x in (c["x"], c["x"] + 1) for y in (c["y"], c["y"] + 1) if sx - 5 <= x <= sx + 6 and fl - 6 <= y <= fl + 2]
            if not reach: continue
            d = abs(sx - c["x"]) + abs(fl - c["y"])
            if best is None or d < best[0]: best = (d, sx, fl, reach)
    out[c["file_index"]] = dict(chest=[c["x"], c["y"]], tile=c["tile"], frameX=c["frameX"], style=c["frameX"] // 36,
                                stand=None if best is None else dict(x=best[1], floor=best[2], reachable_cells=best[3]))
json.dump(out, open("work/stands.json", "w"), indent=1)
for k, v in out.items(): print(k, v["tile"], v["style"], v["chest"], v["stand"] and (v["stand"]["x"], v["stand"]["floor"]))
