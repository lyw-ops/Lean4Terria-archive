#!/usr/bin/env python3
"""Vanilla 1.4.5.8 tables the platform framing and drawing read (initialised runtime): Main.tileSolid, Main.tileStone,
TileID.Sets.Platforms / BlocksStairs / FrameImportantEchoCulling.  -> work/pf_tables.json"""
import json, shutil
from wall_place import *
NT = 754
FW = os.path.join(HERE, "work", "pf_world.wld"); shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), FW); os.chmod(FW, 0o644)
s = CStream(); setup_native(s, [], 2057, 296, FW)
for t in range(NT):
    for fld in ("tileSolid", "tileStone"):
        sf2reg(s, "Terraria.Main", fld); regidx(s, t); s.callm2("%s.%d" % (fld, t), "reg", "ToString", [], ret="str")
    for fld in ("Platforms", "BlocksStairs", "FrameImportantEchoCulling"):
        sf2reg(s, "Terraria.ID.TileID+Sets", fld); regidx(s, t); s.callm2("%s.%d" % (fld, t), "reg", "ToString", [], ret="str")
res, _ = run_named("pf_tables", s); r = dict(res)
out = {fld: [t for t in range(NT) if r["%s.%d" % (fld, t)]["ret"] == "True"] for fld in ("tileSolid", "tileStone", "Platforms", "BlocksStairs", "FrameImportantEchoCulling")}
json.dump(out, open("work/pf_tables.json", "w"))
print({k: (len(v), v[:20]) for k, v in out.items()})
