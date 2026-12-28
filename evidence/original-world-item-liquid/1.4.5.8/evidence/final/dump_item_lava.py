#!/usr/bin/env python3
"""Vanilla 1.4.5.8 item table for liquid behaviour: rare, width, height, ItemID.Sets.IsLavaImmuneRegardlessOfRarity,
ItemNoGravity, for every item type 1..Count-1 (SetDefaults through Player.inventory[10]).  -> ../traces/item_lava_table.json"""
import sys, json
from projlib import *
from banklib import player_reg
def run_range(lo, hi):
    s = CStream(); setup_native(s, [], stand=2055, floor=296)
    for i in range(lo, hi):
        s.setinv(10, i, 1)
        for f in ("rare", "width", "height", "type"):
            player_reg(s); regf(s, "inventory"); regidx(s, 10); regfield(s, "%d.%s" % (i, f), f, "i32")
    res, _ = run_named("item_lava_%d" % lo, s); return dict(res)
s = CStream(); setup_native(s, [], stand=2055, floor=296); sf2reg(s, "Terraria.ID.ItemID", "Count"); s.callm2("count", "reg", "ToString", [], ret="str")
res, _ = run_named("item_count", s); COUNT = int(dict(res)["count"]["ret"]); print("ItemID.Count", COUNT)
s = CStream(); setup_native(s, [], stand=2055, floor=296)
for st in ("IsLavaImmuneRegardlessOfRarity", "ItemNoGravity"): s.dump_arr(st, "Terraria.ID.ItemID+Sets", st, "bool")
res, _ = run_named("item_sets", s); SETS = {k: set(x for x in v if not isinstance(x, tuple)) for k, v in dict(res).items() if k in ("IsLavaImmuneRegardlessOfRarity", "ItemNoGravity")}
print({k: sorted(v)[:40] for k, v in SETS.items()})
out = {}
for lo in range(1, COUNT, 800):
    r = run_range(lo, min(COUNT, lo + 800))
    for i in range(lo, min(COUNT, lo + 800)):
        out[i] = dict(type=r["%d.type" % i], rare=r["%d.rare" % i], width=r["%d.width" % i], height=r["%d.height" % i],
                      lavaImmuneSet=i in SETS["IsLavaImmuneRegardlessOfRarity"], noGravity=i in SETS["ItemNoGravity"])
    print("done", lo)
json.dump(dict(count=COUNT, items=out), open("../traces/item_lava_table.json", "w"))
burn = [i for i, v in out.items() if v["rare"] in (0, -1) and not v["lavaImmuneSet"]]
print("burnable", len(burn), "immune-set", sum(1 for v in out.values() if v["lavaImmuneSet"]), "noGravity", sum(1 for v in out.values() if v["noGravity"]))
