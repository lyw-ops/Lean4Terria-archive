#!/usr/bin/env python3
"""Item.SetDefaults fields of the two starter weapons, vanilla 1.4.5.8 (inventory slots 0/1 of the spawned player).
usage: item_stats.py -> work/item_stats.json"""
import json
from meleelib import *
F = ["type", "useStyle", "useAnimation", "useTime", "reuseDelay", "damage", "knockBack", "crit", "shoot", "shootSpeed", "width", "height",
     "scale", "autoReuse", "useTurn", "noMelee", "noUseGraphic", "holdStyle", "channel", "melee", "value", "rare", "UseSound", "useSoundPitch",
     "useAmmo", "mana", "armorPenetration", "stack", "prefix", "shootsEveryUse", "noUseGraphic", "useTurn"]
FLOATS = {"knockBack", "shootSpeed", "scale", "useSoundPitch"}
s = CStream(); setup_native(s, [(0, 3507, 1), (1, 24, 1)], 2057, 296)
for slot in (0, 1):
    for f in F:
        inv_reg(s, slot); regf(s, f)
        if f in FLOATS: regval(s, "%d.%s" % (slot, f), "f32")
        else: regstr(s, "%d.%s" % (slot, f))
res, _ = run_named("item_stats", s)
out = {}
for tag, v in res:
    if "." not in tag or not tag[0].isdigit(): continue
    slot, f = tag.split(".", 1)
    out.setdefault(slot, {})[f] = ({"bits": "0x%08x" % v, "value": f32(v)} if f in FLOATS else v["ret"])
json.dump(out, open("work/item_stats.json", "w"), indent=1)
for k, d in out.items(): print(k, d)
