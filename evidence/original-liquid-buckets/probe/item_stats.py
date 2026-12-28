"""Use stats of the bucket items and the player's reach, read from the initialized 1.4.5.8 runtime."""
import json, os
from craftlib import *
BUCKETS = [205, 206, 207, 1128, 3031, 3032, 4820, 4872, 5302, 5303, 5304, 5364]
F = [("useTime", "i32"), ("useAnimation", "i32"), ("autoReuse", "bool"), ("useTurn", "bool"), ("tileBoost", "i32"),
     ("maxStack", "i32"), ("useStyle", "i32"), ("holdStyle", "i32"), ("consumable", "bool"), ("createTile", "i32"), ("noUseGraphic", "bool")]
s = CStream(); setup_native(s, [], None, None)
for f in ("tileRangeX", "tileRangeY", "blockRange"):
    s.getf("player." + f, "player", f, "i32")
for t in BUCKETS:
    s.setinv(0, t, 1)
    for f, k in F: s.getf("%d.%s" % (t, f), "item0", f, k)
res, _ = run_named("item_stats", s)
out = {}
for tag, v in res:
    if "." in tag:
        a, b = tag.split(".", 1); out.setdefault(a, {})[b] = v
json.dump(out, open("../out/item_stats.json", "w"), indent=1)
print(out["player"]); [print(t, out[str(t)]) for t in BUCKETS]
