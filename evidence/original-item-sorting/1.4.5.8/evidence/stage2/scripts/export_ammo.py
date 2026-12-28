#!/usr/bin/env python3
"""Per-type Item.CanFillEmptyAmmoSlot() / Item.FitsAmmoSlot() / Item.ammo on default instances, plus the slots
ItemSorting.SortInventory() leaves to Sort's ignore list (distinct non-coin, non-ammo items in all 59 slots,
locked/coin-gun checks off).  -> ../data/ammo_tables.json"""
from sortlib import *
s = base()
for t in range(6196):
    def item():
        sf2reg(s, "Terraria.ID.ContentSamples", "ItemsByType"); s.callm2("_", "reg", "get_Item", [("i32", t)], ret="reg")
    item(); s.callm2("cf.%d" % t, "reg", "CanFillEmptyAmmoSlot", [], ret="bool")
    item(); s.callm2("fa.%d" % t, "reg", "FitsAmmoSlot", [], ret="bool")
# ignore-list probe: 59 distinct tile items (no ammo, no coins), reverse-name order so Sort must move them
PROBE = [2, 3, 9, 30, 133, 172, 593, 664, 61, 836, 1124, 2119, 1125, 129, 131, 145, 176, 170, 169, 116, 409, 4, 6, 10, 7, 1,
         3507, 3509, 3506, 28, 110, 188, 189, 8, 965, 205, 206, 207, 1991, 2338, 2339, 2337, 4131, 5325, 282, 166, 31, 168,
         51, 41, 47, 1, 2673, 2002, 19, 20, 21, 22, 703]
for k, t in enumerate(PROBE): s.setinv(k, t, 1 + k)
s.dumpinv("ig.before")
s.callm2("sortinv", "static", "SortInventory", [], static_type="Terraria.UI.ItemSorting")
s.dumpinv("ig.after")
res, log = run("export_ammo", s)
out = {"canFillEmptyAmmoSlot": [], "fitsAmmoSlot": []}
for tag, v in res:
    if tag.startswith("cf."): out["canFillEmptyAmmoSlot"].append(int(v["ret"]))
    elif tag.startswith("fa."): out["fitsAmmoSlot"].append(int(v["ret"]))
    elif tag.startswith("ig."): out[tag] = v
json.dump(out, open(os.path.join(HERE, "..", "data", "ammo_tables.json"), "w"))
b, a = out["ig.before"], out["ig.after"]
print(len(b), "slots; unchanged:", [k for k in range(len(b)) if b[k] == a[k]])
