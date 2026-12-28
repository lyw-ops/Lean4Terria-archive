#!/usr/bin/env python3
"""Batch 2a - ItemSorting.SortChest (chest button ID 4) and ItemSorting.SortInventory() (the inventory Sort button),
vanilla 1.4.5.8. Containers opened by native right-click; one button click frame. Sorting layer of every item type
used is read back with ItemSorting.GetSortingLayer / GetSortingLayerIndex.  -> work/sort_<scenario>.json, work/sort_summary.json"""
import sys
from uilib import *
MIX = [(0, 2, 30), (1, 3507, 1, 1), (3, 40, 50), (4, 8, 10), (6, 28, 3), (7, 2, 50), (9, 3509, 1), (10, 71, 40),
       (12, 3507, 1), (13, 965, 20), (15, 9, 7), (17, 23, 4), (18, 3506, 1, 38), (20, 72, 3), (22, 8, 5, 0, True), (25, 1, 1), (26, 3507, 1, 0, True)]
TYPES = sorted({a[1] for a in MIX} | {205, 4131, 97})
def layers(s):
    for t in TYPES:
        s.callm2("L%d" % t, "static", "GetSortingLayer", [("i32", t)], ret="str", static_type="Terraria.UI.ItemSorting")
        s.callm2("LI%d" % t, "static", "GetSortingLayerIndex", [("i32", t)], ret="i32", static_type="Terraria.UI.ItemSorting")
    s.callm2("LC", "static", "get_LayerCount", [], ret="i32", static_type="Terraria.UI.ItemSorting")

SC = {"chest_mixed": (open_dresser21, [], MIX, 4, "dresser 21: 17 entries in shuffled slots incl. two favorited, two partial dirt stacks, coins, prefixed weapons"),
      "void_vault_mixed": (open_void_vault, [], MIX, 4, "same entries in the Void Vault (bank4, chest -5)")}
OUT = {}
for name, (op, inv, cont, bid, doc) in SC.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    r = run_button(op, "sort_" + name, inv, cont, bid, doc, after=layers if name == "chest_mixed" else None)
    res = r.pop("res"); rr = dict(res)
    if name == "chest_mixed":
        OUT["layers"] = {t: dict(layer=rr["L%d" % t]["ret"], index=rr["LI%d" % t]["ret"]) for t in TYPES}; OUT["layer_count"] = rr["LC"]["ret"]
    OUT[name] = r; json.dump(r, open("work/sort_%s.json" % name, "w"), indent=1)
    print("==", name, "chest", r["player_chest"]); print("   before", r["container_before"]); print("   after ", r["container_after"])
# inventory sort button (Main.DrawInventory -> ItemSorting.SortInventory()), inventory open, no container
def inv_sort():
    INV = [(0, 3509, 1), (2, 2, 10), (5, 8, 3, 0, True), (11, 2, 40), (14, 40, 30), (16, 3507, 1), (19, 9, 5), (21, 8, 9), (24, 28, 2, 0, True),
           (30, 23, 6), (33, 3506, 1), (45, 71, 50), (49, 2, 9990), (50, 72, 2), (52, 71, 70), (55, 40, 5), (57, 97, 9)]
    def pre(s):
        for a in INV: set_inv(s, *a)
    f = Session([], box=(2050, 290, 2060, 296), name="sort_inventory", chests=True, pre=pre, stand=2055, floor=296)
    for _ in range(10): f.tick("settle")
    f.tick("open_inventory", {"Inventory"})
    for _ in range(3): f.tick("open")
    s = f.s; dump_store(s, "inv0", "inventory", 58)
    s.setf("Main", "mouseLeft", "bool", True); s.setf("Main", "mouseLeftRelease", "bool", True); s.setf("player", "mouseInterface", "bool", True)
    s.callm2("sortinv", "static", "SortInventory", [], static_type="Terraria.UI.ItemSorting")
    dump_store(s, "inv1", "inventory", 58)
    f.run()
    return dict(doc="inventory Sort button: ItemSorting.SortInventory() (SortCoins, SortAmmo, then Sort with 19 ignored slots)",
                inventory_before=compact(parse_store(f.res, "inv0", "inventory", 58)), inventory_after=compact(parse_store(f.res, "inv1", "inventory", 58)))
if len(sys.argv) == 1 or "inventory" in sys.argv:
    OUT["inventory"] = inv_sort(); json.dump(OUT["inventory"], open("work/sort_inventory.json", "w"), indent=1)
    print("== inventory"); print("   before", OUT["inventory"]["inventory_before"]); print("   after ", OUT["inventory"]["inventory_after"])
json.dump(OUT, open("work/sort_summary.json", "w"), indent=1)
if "layers" in OUT: print({t: (v["index"], v["layer"]) for t, v in OUT["layers"].items()}, OUT["layer_count"])
