from dungeon import *
s = CStream(); setup_native(s, [], **STAND)
F = [("player", "controlUseTile", "bool"), ("player", "releaseUseTile", "bool"), ("player", "tileInteractAttempted", "bool"),
     ("player", "tileInteractionHappened", "bool"), ("player", "chest", "i32"), ("player", "position", "vec2"), ("Main", "playerInventory", "bool")]
seq = [set()] * 5 + [{"MouseRight"}] * 3 + [set()] * 3
for i, k in enumerate(seq):
    ntick(s, k, (3218, 602)); s.defsnap(F); s.snap("t%d" % i)
    s.gets("tx%d" % i, "Terraria.Player", "tileTargetX", "i32"); s.gets("ty%d" % i, "Terraria.Player", "tileTargetY", "i32")
res, _ = run_named("probe_open", s); r = dict(res)
for i in range(len(seq)): print(i, sorted(seq[i]), r["tx%d" % i], r["ty%d" % i], {k.split(".")[-1]: v for k, v in r["t%d" % i].items() if "bits" not in k})
