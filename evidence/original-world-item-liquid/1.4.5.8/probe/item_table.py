#!/usr/bin/env python3
"""Vanilla item properties that Restock depends on, read from the running game (SetDefaults via SETINV).
usage: item_table.py id [id ...]  -> work/item_table.json"""
import sys
from banklib import *
IDS = [int(a) for a in sys.argv[1:]]
s = CStream(); setup_native(s, [], stand=2055, floor=296)
for i in IDS:
    s.setinv(10, i, 1)
    for f in ("maxStack", "ammo", "notAmmo", "bait", "consumable", "useStyle"): item_field(s, "inventory", 10, f, "%d.%s" % (i, f))
    for m in ("OnlyNeedOneInInventory", "FitsAmmoSlot"):
        player_reg(s); regf(s, "inventory"); regidx(s, 10); s.callm2("%d.%s" % (i, m), "reg", m, [], ret="bool")
res, _ = run_named("item_table", s); r = dict(res)
B = lambda v: v == "True"
out = {i: dict(maxStack=int(r["%d.maxStack" % i]["ret"]), ammo=int(r["%d.ammo" % i]["ret"]), notAmmo=B(r["%d.notAmmo" % i]["ret"]),
               bait=int(r["%d.bait" % i]["ret"]), consumable=B(r["%d.consumable" % i]["ret"]), useStyle=int(r["%d.useStyle" % i]["ret"]),
               onlyNeedOne=r["%d.OnlyNeedOneInInventory" % i]["ret"], fitsAmmoSlot=r["%d.FitsAmmoSlot" % i]["ret"]) for i in IDS}
json.dump(out, open("work/item_table.json", "w"), indent=1); print(json.dumps(out))
