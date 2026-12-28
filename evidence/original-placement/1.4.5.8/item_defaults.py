import json,sys
from pathlib import Path
from placelib import PStream,boot,new_miner,run_host,HOST,OSX

lab, world = (Path(p).resolve() for p in sys.argv[1:])
s = PStream()
boot(s, world)
new_miner(s)
ids = [2,3,11,12,13,14,56,61,116,129,169,173,172,174,176,593,664,699,700,701,702,880]
for item in ids:
    s.setinv(0,item,2)
    s.defsnap([("item0",name,t) for name,t in (
        ("createTile","i32"),("placeStyle","i32"),("useTime","i32"),("useAnimation","i32"),
        ("tileBoost","i32"),("autoReuse","bool"),("consumable","bool"))])
    s.snap("item"+str(item))
for table in ("IsBeam", "BreakableWhenPlacing", "IsVine", "IsADripTile",
              "DoesntGetReplacedWithTileReplacement", "DoesntPlaceWithTileReplacement"):
    s.dump_arr(table, "Terraria.ID.TileID+Sets", table, "bool")
for table in ("tileRope","tileCut","tileAlch","tileFrameImportant"):
    s.dump_arr(table,"Terraria.Main",table,"bool")
raw, log, ok = run_host(HOST, OSX, str(lab), "item-defaults", s.end(), check=False)
if not ok:
    sys.exit(log[-3500:])
r=dict(s.decode(raw))
print(json.dumps(r,separators=(",",":")))
