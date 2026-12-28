"""LegacySoundStyle (SoundId, _style, Variations) of the item UseSounds and of the SoundID fields the bank projectiles play."""
from projlib import *
s = CStream(); setup_native(s, [(0, 4131, 1), (1, 5325, 1), (2, 3213, 1), (3, 5098, 1)], 2055, 296)
for k in range(4):
    for f in ("SoundId", "_style", "Variations"):
        sf2reg(s, "Terraria.Main", "player"); regidx(s, 1); regf(s, "inventory"); regidx(s, k); regf(s, "UseSound"); regfield(s, "i%d.%s" % (k, f), f, "i32")
for name in ("Item130", "Item59", "Item1", "ChesterOpen", "ChesterClose"):
    sf2reg(s, "Terraria.ID.SoundID", name); s.callm2(name + ".type", "reg", "ToString", [], ret="str")
    for f in ("SoundId", "_style", "Variations"):
        sf2reg(s, "Terraria.ID.SoundID", name); regfield(s, "%s.%s" % (name, f), f, "i32")
res, _ = run_named("probe_sounds", s)
for t, v in res:
    if "." in t: print(t, v.get("ret") if isinstance(v, dict) else v)
