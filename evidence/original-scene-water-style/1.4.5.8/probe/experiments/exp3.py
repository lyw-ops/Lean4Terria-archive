from swlib import *
s = CStream(); setup_native(s, [], world=SWORLD)
s.dump_arr("forest", "Terraria.ID.SurfaceBackgroundID+Sets", "IsForest", 0)
s.dump_arr("dsand", "Terraria.ID.TileID+Sets", "isDesertBiomeSand", 0)
s.dump_arr("treeX", "Terraria.Main", "treeX", 1)
for f in ("treeBG1","treeBG2","treeBG3","treeBG4","corruptBG","crimsonBG","hallowBG","desertBG","jungleBG","oceanBG","snowBG","mushroomBG"):
    s.b += bytes([64]) + bstr("Terraria.WorldGen, TerrariaServer") + bstr(f) + bytes([1]); s.plan.append((f, "<i"))
s.getf("bgStyle", "Main", "bgStyle", "i32"); s.getf("bgDelay", "Main", "bgDelay", "i32")
s.setf("Main", "ignoreErrors", "bool", True)
scall(s, "upd", "Terraria.Main", "UpdateSceneMetrics")
s.callm2("dbg", "maininst", "DrawBG", [])
s.getf("bgStyle2", "Main", "bgStyle", "i32"); s.getf("bgDelay2", "Main", "bgDelay", "i32")
r, log = run_work("exp3", s); print({k: v for k, v in r.items() if k != "dsand"}); print([i for i, b in enumerate(r["dsand"][1] if isinstance(r["dsand"], tuple) else r["dsand"]) if b])
