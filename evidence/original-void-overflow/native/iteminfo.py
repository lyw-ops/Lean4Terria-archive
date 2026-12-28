#!/usr/bin/env python3
"""Vanilla item attributes for the types used by the void-overflow cases (Item.SetDefaults in inventory slot 0 of a
fresh player, read back by reflection) -> work/item_info.json"""
import json
from voidlib import *
TYPES = [2, 23, 9, 3507, 4131, 5325, 71, 72, 73, 74, 40, 97, 2450, 3822, 205, 58, 184, 4076, 3506, 3509]
FIELDS = ["maxStack", "useStyle", "ammo", "notAmmo", "questItem", "uniqueStack", "consumable", "createTile", "width", "height"]
s = new_session()
for t in TYPES:
    s.setinv(0, t, 1)
    for f in FIELDS: item_field(s, "inventory", 0, f, "%d.%s" % (t, f))
    for m in ("OnlyNeedOneInInventory", "CanFillEmptyAmmoSlot", "FitsAmmoSlot", "get_IsACoin"):
        player_reg(s); regf(s, "inventory"); regidx(s, 0); s.callm2("%d.%s" % (t, m), "reg", m, [], ret="bool")
    s.callm2("%d.name" % t, "static", "GetItemNameValue", [("i32", t)], ret="str", static_type="Terraria.Lang")
r, _ = run_session("iteminfo", s)
out = {}
for t in TYPES:
    d = {f: r["%d.%s" % (t, f)]["ret"] for f in FIELDS}
    d = {k: (v == "True") if v in ("True", "False") else int(v) for k, v in d.items()}
    for m in ("OnlyNeedOneInInventory", "CanFillEmptyAmmoSlot", "FitsAmmoSlot", "get_IsACoin"): d[m.replace("get_", "")] = r["%d.%s" % (t, m)]["ret"]
    d["name"] = r["%d.name" % t]["ret"]; out[t] = d
    print(t, d)
json.dump(out, open("work/item_info.json", "w"), indent=1)
