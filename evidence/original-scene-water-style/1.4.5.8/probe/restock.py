#!/usr/bin/env python3
"""Batch 1 - ChestUI.Restock (button ID 3) on vanilla 1.4.5.8. Container opened by a native right-click, then one button
click frame (uilib.press_button). Fixtures: (slot, type, stack, prefix, favorited). Item facts used (work/item_props.json):
in 1.4.5.8 Item.ResetStats sets maxStack = CommonMaxStack 9999 for most items, so tools and weapons stack too;
coins 71-73 maxStack 100.  -> work/restock_<scenario>.json, work/restock_summary.json"""
import sys
from uilib import *
T, ARROW, MUSKET, GEL, SWORD, CPICK, BUCKET, COPPER, SILVER = 8, 40, 97, 23, 3507, 3509, 205, 71, 72
SC = {
 "order_partial_then_empty_ammo": (open_dresser21,
    [(2, T, 10), (30, T, 5), (12, ARROW, 9999)],
    [(0, T, 30), (1, ARROW, 100), (2, MUSKET, 50), (3, T, 9990)],
    "partial torch slots 2 and 30, full arrows in 12; chest: torch 30, arrows 100, musket balls 50 (type not in inventory), torch 9990"),
 "ammo_partial_order": (open_dresser21,
    [(55, ARROW, 10), (56, ARROW, 20)], [(0, ARROW, 100)], "two partial arrow stacks in ammo slots 55/56; chest arrows 100"),
 "nonammo_no_empty_slot_fill": (open_dresser21,
    [(5, T, 9999)], [(0, T, 50)], "inventory torches only as a full stack; chest torch 50 (non-ammo never goes to an empty slot)"),
 "favorites_only_need_one": (open_dresser21,
    [(20, SWORD, 1, 0, True), (21, GEL, 3, 0, True), (22, CPICK, 1), (23, BUCKET, 1, 0, True)],
    [(0, SWORD, 2), (1, GEL, 10), (2, CPICK, 1), (3, BUCKET, 4)],
    "favorited shortsword (OnlyNeedOneInInventory) / favorited gel (consumable) / unfavorited copper pickaxe / favorited empty bucket"),
 "container_prefix": (open_dresser21,
    [(20, SWORD, 1)], [(0, SWORD, 1, 1), (1, SWORD, 1)], "inventory sword prefix 0; chest: sword with prefix 1 (skipped), sword prefix 0"),
 "coins_skipped": (open_dresser21,
    [(10, COPPER, 20), (51, SILVER, 5)], [(0, COPPER, 50), (1, SILVER, 10)], "copper coins in main slot 10, silver in coin slot 51"),
 "inventory_full": (open_dresser21,
    [(k, 2, 9999) for k in range(50)] + [(54, ARROW, 9999), (55, MUSKET, 9999), (56, GEL, 9999), (57, 41, 9999)],
    [(0, ARROW, 100)], "every main and ammo slot full; chest arrows 100 -> nothing moves"),
 "void_vault_favorites": (open_void_vault,
    [(20, T, 1), (21, GEL, 1)], [(0, T, 20, 0, True), (1, GEL, 5)],
    "Void Vault opened natively; bank4: favorited torch x20, gel x5; inventory partial torch and gel"),
}
OUT = {}
for name, (op, inv, cont, doc) in SC.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    r = run_button(op, "restock_" + name, inv, cont, 3, doc); r.pop("res")
    OUT[name] = r; json.dump(r, open("work/restock_%s.json" % name, "w"), indent=1)
    print("==", name, "chest", r["player_chest"], "inv_open", r["inventory_open"])
    if name != "inventory_full":
        print("   inv  ", r["inventory_before"], "->", r["inventory_after"])
    print("   cont ", r["container_before"], "->", r["container_after"])
old = json.load(open("work/restock_summary.json")) if os.path.exists("work/restock_summary.json") and len(sys.argv) > 1 else {}
old.update(OUT); json.dump(old, open("work/restock_summary.json", "w"), indent=1)
