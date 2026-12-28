"""Dump the liquid-death tables from the initialized 1.4.5.8 runtime:
Main.tileWaterDeath / tileLavaDeath / tileFrameImportant, and TileObjectData.CheckWaterDeath(type, style) /
CheckLavaDeath(type, style) for styles 0..31.  Output: ../out/death_tables.json"""
import json, os
from intlib import *
TYPES, STYLES = 754, 32
s = IStream(); boot(s)
for f in ("tileWaterDeath", "tileLavaDeath", "tileFrameImportant"):
    s.dump_arr(f, "Terraria.Main", f, "bool")
for t in range(TYPES):
    for st in range(STYLES):
        s.callm2s("w", "Terraria.ObjectData.TileObjectData", "CheckWaterDeath", [("i32", t), ("i32", st)], ret="bool")
        s.callm2s("l", "Terraria.ObjectData.TileObjectData", "CheckLavaDeath", [("i32", t), ("i32", st)], ret="bool")
data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), "death_tables", s.end(), check=True)
res = s.decode(data)
arrs = {tag: [i for i, b in enumerate(v) if b] for tag, v in res if tag in ("tileWaterDeath", "tileLavaDeath", "tileFrameImportant")}
calls = [v for tag, v in res if tag in ("w", "l")]
water = {}; lava = {}
k = 0
for t in range(TYPES):
    water[t] = []; lava[t] = []
    for st in range(STYLES):
        water[t].append(calls[k]); lava[t].append(calls[k + 1]); k += 2
uniform = lambda d: {t: v[0] for t, v in d.items() if all(x == v[0] for x in v)}
out = dict(source="TerrariaServer.exe 1.4.5.8, after Main.Initialize and world load",
           tileWaterDeath=arrs["tileWaterDeath"], tileLavaDeath=arrs["tileLavaDeath"], tileFrameImportant=arrs["tileFrameImportant"],
           waterDeath_uniform_true=sorted(t for t, v in uniform(water).items() if v),
           lavaDeath_uniform_true=sorted(t for t, v in uniform(lava).items() if v),
           waterDeath_by_style={t: [st for st, x in enumerate(v) if x] for t, v in water.items() if not all(x == v[0] for x in v)},
           lavaDeath_by_style={t: [st for st, x in enumerate(v) if x] for t, v in lava.items() if not all(x == v[0] for x in v)})
json.dump(out, open(os.path.join(HERE, "..", "out", "death_tables.json"), "w"), indent=0)
print("water uniform true", len(out["waterDeath_uniform_true"]), "lava uniform true", len(out["lavaDeath_uniform_true"]),
      "style-dependent water", len(out["waterDeath_by_style"]), "lava", len(out["lavaDeath_by_style"]))
print("style-dependent water types", sorted(map(int, out["waterDeath_by_style"]))[:40])
print("style-dependent lava types", sorted(map(int, out["lavaDeath_by_style"]))[:60])
