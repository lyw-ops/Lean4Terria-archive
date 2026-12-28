import shutil
from wall_place import *
FW = os.path.join(HERE, "work", "pf_world.wld")
shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), FW); os.chmod(FW, 0o644)
s = CStream(); setup_native(s, [], 2057, 296, FW)
for x in range(2054, 2063):
    for y in range(287, 293): s.tile(dict(x=x, y=y, type=0, active=False))
s.tile(dict(x=2058, y=290, type=19)); s.tile(dict(x=2059, y=290, type=19))
s.callm2("tf0", "static", "TileFrame", [("i32", 2058), ("i32", 290), ("bool", False), ("bool", False)], static_type="Terraria.WorldGen")
s.dump2("a", 2058, 290, 2058, 290)
sf2reg(s, "Terraria.Main", "tile"); s.callm2("_t", "reg", "Get", [("i32", 2059), ("i32", 290)], ret="reg")
s.callm2("pc", "reg", "invisibleBlock", [("bool", True)])
s.callm2("tf1", "static", "TileFrame", [("i32", 2058), ("i32", 290), ("bool", False), ("bool", False)], static_type="Terraria.WorldGen")
s.dump2("b", 2058, 290, 2058, 290)
s.callm2("show", "static", "ShouldShowInvisibleBlocksAndWalls", [], ret="bool", static_type="Terraria.Main")
for t in (19, 427, 51, 1, 0):
    sf2reg(s, "Terraria.ID.TileID+Sets", "FrameImportantEchoCulling"); regidx(s, t); s.callm2("ec%d" % t, "reg", "ToString", [], ret="str")
    sf2reg(s, "Terraria.Main", "tileStone"); regidx(s, t); s.callm2("st%d" % t, "reg", "ToString", [], ret="str")
res, log = run_named("pf_probe", s); r = dict(res)
print("before", cells2(r["a"], 2058, 290, 2058, 290)[(2058, 290)]["frameX"], "after", cells2(r["b"], 2058, 290, 2058, 290)[(2058, 290)]["frameX"], "show", r["show"]["ret"])
print({k: r[k]["ret"] for k in r if k.startswith("ec") or k.startswith("st")})
