"""Scan every item type (SetDefaults through SETINV) for shoot in {525, 734, 960}; record use fields."""
import json
from uilib import *
N = 6195
s = CStream(); setup_native(s, [], stand=2055, floor=296)
for i in range(1, N):
    s.setinv(10, i, 1); item_field(s, "inventory", 10, "shoot", "s%d" % i)
res, _ = run_named("scan_shoot", s); r = dict(res)
hits = [i for i in range(1, N) if r["s%d" % i]["ret"] in ("525", "734", "960")]
s = CStream(); setup_native(s, [], stand=2055, floor=296)
F = ("shoot", "shootSpeed", "buffType", "buffTime", "useStyle", "useTime", "useAnimation", "UseSound", "autoReuse", "noMelee", "consumable", "maxStack", "type")
for i in hits:
    s.setinv(10, i, 1)
    for f in F: item_field(s, "inventory", 10, f, "%d.%s" % (i, f))
    player_reg(s); regf(s, "inventory"); regidx(s, 10); s.callm2("%d.name" % i, "reg", "get_Name", [], ret="str")
res, _ = run_named("scan_shoot2", s); r = dict(res)
out = {i: {f: r["%d.%s" % (i, f)]["ret"] for f in F} for i in hits}
json.dump(out, open("work/bank_projectile_items.json", "w"), indent=1); print(json.dumps(out, indent=0))
