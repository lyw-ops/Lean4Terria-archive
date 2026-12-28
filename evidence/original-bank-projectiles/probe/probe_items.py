import sys
from banklib import *
IDS = [8, 9, 23, 28, 40, 97, 205, 206, 530, 849, 965, 2, 3507, 71, 72, 2338, 2339, 2337, 4131, 5325, 1, 282, 166, 31, 3509, 168, 74, 51, 41, 47, 1991, 2673, 2002]
s = CStream(); setup_native(s, [], stand=2055, floor=296)
for i in IDS:
    s.setinv(10, i, 1)
    for f in ("maxStack", "consumable", "useStyle", "ammo", "notAmmo"): item_field(s, "inventory", 10, f, "%d.%s" % (i, f))
    player_reg(s); regf(s, "inventory"); regidx(s, 10); s.callm2("%d.one" % i, "reg", "OnlyNeedOneInInventory", [], ret="bool")
    player_reg(s); regf(s, "inventory"); regidx(s, 10); s.callm2("%d.name" % i, "reg", "get_Name", [], ret="str")
res, _ = run_named("probe_items", s); r = dict(res)
out = {i: dict(name=r["%d.name" % i]["ret"], **{f: r["%d.%s" % (i, f)]["ret"] for f in ("maxStack", "consumable", "useStyle", "ammo", "notAmmo")}, onlyNeedOne=r["%d.one" % i]["ret"]) for i in IDS}
json.dump(out, open("work/item_props.json", "w"), indent=1)
for i, v in out.items(): print(i, v)
