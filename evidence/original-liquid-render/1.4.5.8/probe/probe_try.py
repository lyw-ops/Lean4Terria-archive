from projlib import *
M = ("px", 33000, 4650); P = ("px", 32938, 4687)
f = Session([(0, 4131, 1)], 2055, 296, (2050, 286, 2064, 297), "probe_try", chests=True)
f.proj_update = True; f.interact = [(0, "VoidLens")]
for _ in range(5): f.tick("settle", (), M)
f.tick("use", {"MouseLeft"}, M)
for _ in range(40): f.tick("drift", (), M)
f.tick("hover", (), P)
s = f.s
for g in ("gameMenu", "gamePaused", "HasInteractableObjectThatIsNotATile", "mouseRight", "mouseRightRelease"): s.gets("g." + g, "Terraria.Main", g, "bool")
s.gets("mx", "Terraria.Main", "mouseX", "i32"); s.gets("my", "Terraria.Main", "mouseY", "i32")
s.getf("lmi", "player", "lastMouseInterface", "bool"); s.getf("cx", "player", "chest", "i32")
proj_reg(s, 0); regfield(s, "ppos", "position", "vec2"); proj_reg(s, 0); regfield(s, "act", "active", "bool"); proj_reg(s, 0); regfield(s, "own", "owner", "i32")
s.gets("myp", "Terraria.Main", "myPlayer", "i32")
s.callm2("blk", "static", "get_BlockInteractionWithProjectiles", [], ret="i32", static_type="Terraria.Player") if False else None
s.gets("blk", "Terraria.Player", "BlockInteractionWithProjectiles", "i32")
f.run(); print({k: v for k, v in f.res if k.startswith(("g.", "mx", "my", "lmi", "cx", "ppos", "act", "own", "myp", "blk"))})
