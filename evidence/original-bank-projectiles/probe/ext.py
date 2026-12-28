#!/usr/bin/env python3
"""Batch 3 - Deposit All / Quick Stack / Loot All edge cases, vanilla 1.4.5.8, world chest = dresser 21 opened by a
native right-click (dungeon room). Full 58-slot inventory, 40-slot chest and (when used) bank4 before/after.
Fixtures (slot, type, stack, prefix, favorited). Buttons: 0 LootAll, 1 DepositAll, 2 QuickStack.  -> work/ext_<scenario>.json"""
import sys
from uilib import *
C, S, G, P = 71, 72, 73, 74
ARROW, MUSKET, GEL, T, W, DIRT, SWORD = 40, 97, 23, 8, 9, 2, 3507
FULL_CHEST = [(k, DIRT, 9999) for k in range(39)] + [(39, W, 9990)]
FULL_INV_VOID = [(k, DIRT, 9999) for k in range(50) if k != 3] + [(3, 4131, 1)]
SC = {
 "deposit_coins_promotion": (1, [(50, C, 60), (51, S, 99), (15, C, 30), (20, W, 5)], [(0, C, 50), (3, S, 1)], None,
    "DepositAll with copper 60 (coin slot 50), silver 99 (coin slot 51), copper 30 (main 15); chest copper 50, silver 1"),
 "quickstack_coins_ammo": (2, [(54, ARROW, 30), (55, MUSKET, 20), (12, ARROW, 10), (50, C, 99), (16, GEL, 4)], [(0, ARROW, 5), (1, C, 1), (2, GEL, 2)], None,
    "QuickStack: arrows in ammo slot 54 and main 12, musket balls ammo 55, copper coins in coin slot 50, gel main 16; chest arrows/copper/gel"),
 "deposit_ammo_slots": (1, [(54, ARROW, 30), (55, MUSKET, 20), (12, ARROW, 10)], [], None, "DepositAll with ammo-slot items and main-slot arrows"),
 "loot_all_coin_promotion": (0, [(50, C, 70), (52, S, 99)], [(0, C, 50), (1, S, 2), (2, G, 1)], None,
    "LootAll: inventory copper 70 (slot 50) and silver 99 (slot 52); chest copper 50, silver 2, gold 1"),
 "deposit_full_chest_remainder": (1, [(20, W, 30), (21, T, 5)], FULL_CHEST, None,
    "chest 39 x dirt 9999 + wood 9990 in slot 39; DepositAll wood 30, torch 5"),
 "quickstack_full_chest_remainder": (2, [(20, W, 30), (21, T, 5)], FULL_CHEST, None, "same chest; QuickStack"),
 "loot_all_voidbag_full_inventory": (0, FULL_INV_VOID, [(0, W, 10), (1, ARROW, 20), (2, GEL, 5), (3, T, 3), (4, DIRT, 7)], [(0, T, 2)],
    "main slots full (dirt 9999, Void Bag 4131 in slot 3), ammo slots empty; bank4 holds torch 2; LootAll"),
 "loot_all_voidbag_closed_full_inventory": (0, [(k, DIRT, 9999) for k in range(50) if k != 3] + [(3, 5325, 1)], [(0, W, 10), (1, ARROW, 20), (3, T, 3)], [(0, T, 2)],
    "same with the closed Void Bag 5325"),
 "quickstack_prefix_slots": (2, [(20, SWORD, 1), (21, SWORD, 1, 1), (22, SWORD, 1, 2), (23, SWORD, 1, 1, True)], [(0, SWORD, 1), (5, SWORD, 1, 1)], None,
    "Copper Shortswords prefix 0/1/2 + favorited prefix 1 in main 20-23; chest swords prefix 0 (slot 0) and prefix 1 (slot 5); QuickStack"),
 "deposit_prefix_slots": (1, [(20, SWORD, 1), (21, SWORD, 1, 1), (22, SWORD, 1, 2), (23, SWORD, 1, 1, True)], [(0, SWORD, 1), (5, SWORD, 1, 1)], None, "same; DepositAll"),
 "loot_all_prefix_slots": (0, [(20, SWORD, 1), (22, SWORD, 1, 1, True)], [(0, SWORD, 1), (1, SWORD, 1, 1), (2, SWORD, 1, 2)], None,
    "inventory sword prefix 0 (20) and favorited prefix 1 (22); chest swords prefix 0/1/2; LootAll"),
}
OUT = {}
for name, (bid, inv, cont, b4, doc) in SC.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    extra = (lambda s, b4=b4: [set_cont(s, "bank4", *a) for a in b4]) if b4 else None
    def after(s, b4=b4):
        if b4: dump_store(s, "b4", "bank4", 40)
        s.callm2("vv", "player", "get_IsVoidVaultEnabled", [], ret="bool")
    r = run_button(open_dresser21, "ext_" + name, inv, cont, bid, doc, extra_pre=extra, after=after)
    res = r.pop("res"); rr = dict(res)
    r["IsVoidVaultEnabled"] = rr["vv"]["ret"]
    if b4: r["bank4_after"] = compact(parse_store(res, "b4", "bank4", 40)); r["bank4_before"] = [list(a) + [0, 0][:5 - len(a)] for a in b4]
    OUT[name] = r; json.dump(r, open("work/ext_%s.json" % name, "w"), indent=1)
    short = lambda L: [x for x in L if not (x[1] == DIRT and x[2] == 9999)]
    print("==", name, "| vv", r["IsVoidVaultEnabled"])
    print("   inv ", short(r["inventory_before"]), "->", short(r["inventory_after"]))
    print("   cont", short(r["container_before"]), "->", short(r["container_after"]), "mouse", r["mouse_after"])
    if b4: print("   bank4", r["bank4_before"], "->", r["bank4_after"])
old = json.load(open("work/ext_summary.json")) if os.path.exists("work/ext_summary.json") and len(sys.argv) > 1 else {}
old.update(OUT); json.dump(old, open("work/ext_summary.json", "w"), indent=1)
