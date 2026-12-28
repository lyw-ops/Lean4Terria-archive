from swlib import *
s = CStream(); setup_native(s, [], world=SWORLD)
scall(s, "upd", "Terraria.Main", "UpdateSceneMetrics")
for c in ("X", "Y"): sm_reg(s); regf(s, "<TileCenter>k__BackingField"); regfield(s, "tc" + c, c, "i32")
for c in ("X", "Y"): sm_reg(s); regf(s, "<Center>k__BackingField"); regfield(s, "c" + c, c, "f32")
for t in (0, 1, 2, 3, 5, 53): sm_reg(s); regfarr(s, "cnt%d" % t, "_tileCounts", t, "i32")
scall(s, "area", "Terraria.Main", "GetAreaToLight", ret="reg")
for c in ("X", "Y", "Width", "Height"): regfield(s, "a" + c, c, "i32") if c == "X" else None
r, log = run_work("exp2", s); print(r)
