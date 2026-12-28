#!/usr/bin/env python3
"""Vanilla 1.4.5.8 tile tables behind foreground hammering, read from the initialised runtime (server assembly after
Main.Initialize): Main.tileSolid / tileSolidTop / tileFrameImportant / tileHammer, TileID.Sets.Platforms / IsLivingFire /
Boulders / IsATreeTrunk / Falling, TileID.Count, Main.maxTilesX/Y of the fixture world and the Wooden Hammer (2746)
stats.  -> work/fg_tables.json"""
import json
from voidlib import *
from craftlib import CStream

NT = 754
import shutil; FW = os.path.join(HERE, "work", "fg_world.wld"); shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), FW); os.chmod(FW, 0o644)
s = CStream(); setup_native(s, [], 2057, 296, FW)
for t in range(NT):
    for fld in ("tileSolid", "tileSolidTop", "tileFrameImportant", "tileHammer"):
        sf2reg(s, "Terraria.Main", fld); regidx(s, t); s.callm2("%s.%d" % (fld, t), "reg", "ToString", [], ret="str")
    for fld in ("Platforms", "IsLivingFire", "Boulders", "IsATreeTrunk", "Falling"):
        sf2reg(s, "Terraria.ID.TileID+Sets", fld); regidx(s, t); s.callm2("%s.%d" % (fld, t), "reg", "ToString", [], ret="str")
sf2reg(s, "Terraria.Main", "tileSolid"); s.callm2("len", "reg", "get_Length", [], ret="i32")
s.setinv(0, 2746, 1)
for f in ("hammer", "useTime", "useAnimation", "tileBoost", "autoReuse", "pick", "axe"):
    item_field(s, "inventory", 0, f, "item.%s" % f)
res, _ = run_named("fg_tables", s); r = dict(res)
truth = lambda k: r[k]["ret"] == "True"
out = {"tile_count_array_length": r["len"]["ret"], "wooden_hammer": {f: r["item.%s" % f]["ret"] for f in ("hammer", "useTime", "useAnimation", "tileBoost", "autoReuse", "pick", "axe")}}
for fld in ("tileSolid", "tileSolidTop", "tileFrameImportant", "tileHammer", "Platforms", "IsLivingFire", "Boulders", "IsATreeTrunk", "Falling"):
    out[fld] = [t for t in range(NT) if truth("%s.%d" % (fld, t))]
json.dump(out, open("work/fg_tables.json", "w"), indent=0)
print({k: (len(v) if isinstance(v, list) else v) for k, v in out.items()})
