#!/usr/bin/env python3
"""Consumption order across every crafting source, native Player.Update + crafting UI (as craft/flowlib.Session).
Dungeon room of the seed42 copy, player at x 3213 / floor 604, CraftFromNearbyChests on. Test fixtures (vanilla API
item writes unless noted), all Wood (9):
  inventory  slot 20 (main) 2 FAVORITED, slot 51 (coin row) 1, slot 56 (ammo row) 1; Void Bag 4131 in slot 3
  bank4 (void bag) slot 5: 1          player.bank (piggy) slot 0: 1, piggy bank tile at (3223,603) (raw tile write)
  dresser 21 slot 4: 2 FAVORITED - opened natively by right-clicking (3218,602)
  chest 8 (3203,602) slot 10: 3 - unlocked by fixture (NPC.downedPlantBoss = true; Chest.Unlock)
  dresser 24 (3198,635) slot 0: 1 (other room, behind solid blocks)
  chest 6 (3225,592) slot 10: 5 - stays locked
Then: craft Work Bench (10) in the UI; close the inventory (bench back to the backpack, dresser closes); right-click
the dresser again; craft Wood Platform (1) twice; a third platform is no longer listed (only locked chest 6 has wood).
-> work/consume_order.json"""
import json, sys
from dungeon import *
BOX = (3196, 598, 3228, 606)
WATCH = [("inv20", "inv", 20), ("inv51", "inv", 51), ("inv56", "inv", 56), ("bank4_5", "bank4", 5), ("bank_0", "bank", 0),
         ("d21_4", 21, 4), ("c8_10", 8, 10), ("d24_0", 24, 0), ("c6_10", 6, 10)]
def watch(s, p):
    for tag, holder, slot in WATCH:
        if holder == "inv": player_reg(s); regf(s, "inventory"); regidx(s, slot)
        elif isinstance(holder, str): player_reg(s); regf(s, holder); regf(s, "item"); regidx(s, slot)
        else: chest_item_reg(s, holder, slot)
        regf(s, "stack"); s.callm2(p + tag, "reg", "ToString", [], ret="str")
    s.getf(p + "chest", "player", "chest", "i32")
    recipe_chests(s, p + "rc", collect=False)

def fixtures(s):
    s.setinv(20, 9, 2); s.setinv(51, 9, 1); s.setinv(56, 9, 1); s.setinv(3, 4131, 1)
    player_reg(s); regf(s, "inventory"); regidx(s, 20); regsetf(s, "favorited", "bool", True)
    put(s, "bank4", 5, 9, 1); put(s, "bank", 0, 9, 1); raw_piggy(s, 3223, 603)
    put(s, 21, 4, 9, 2, fav=True)
    sets(s, "Terraria.NPC", "downedPlantBoss", "bool", True); unlock(s, 8, "unlock8"); put(s, 8, 10, 9, 3)
    put(s, 24, 0, 9, 1); put(s, 6, 10, 9, 5)

PLAN = [("settle", 10), ("open_dresser", 1), ("opened", 4), ("craft", 1014), ("close", 0), ("open_dresser", 1), ("opened", 4),
        ("craft", 299), ("craft", 299), ("craft", 299), ("close", 0)]
def build(index_of):
    f = Session([], box=BOX, name="consume_order", chests=True, pre=fixtures, **STAND)
    n = 0; clicks = []
    for step, arg in PLAN:
        if step == "settle":
            for _ in range(arg): f.tick("settle", extra=watch)
        elif step == "open_dresser":
            f.tick("hover_dresser", (), (3218, 602), extra=watch)
            f.tick("right_click_dresser", {"MouseRight"}, (3218, 602), extra=watch)
        elif step == "opened":
            for _ in range(arg): f.tick("chest_open", (), (3218, 602), inventory_ui=True, extra=watch)
        elif step == "craft":
            k = len(clicks); idx = index_of.get(k, 0); clicks.append((arg, idx, len(f.plan) + 2))
            if idx is None:                                   # recipe not in the list on the previous pass: nothing to click
                for _ in range(10): f.tick("not_listed_%d" % arg, (), inventory_ui=True, extra=watch)
                continue
            for _ in range(2): f.tick("hover_%d" % arg, (), craft_hover=idx, inventory_ui=True, extra=watch)
            f.tick("focus_or_craft_%d" % arg, {"MouseLeft"}, craft_hover=idx, inventory_ui=True, extra=watch)
            for _ in range(3): f.tick("release", (), craft_hover=idx, inventory_ui=True, extra=watch)
            f.tick("click_%d" % arg, {"MouseLeft"}, craft_hover=idx, inventory_ui=True, extra=watch)
            for _ in range(3): f.tick("release", (), craft_hover=idx, inventory_ui=True, extra=watch)
        elif step == "close":
            f.tick("close_inventory", {"Inventory"}, extra=watch)
            for _ in range(6): f.tick("closed", extra=watch)
    return f, clicks

def tt_chest(k): return ticks[k - 1].get("extra", {}).get("chest")
index_of = {}
for it in range(5):
    f, clicks = build(index_of); box0, ticks = f.run()
    new = {}
    for k, (rid, idx, t) in enumerate(clicks):
        avail = ticks[t - 1]["availableRecipe"]          # list drawn on the frame before the first click
        new[k] = avail.index(rid) if rid in avail else None
    print("pass", it, "indices", new)
    if new == index_of: break
    index_of = new
out = export(f.name, __doc__, BOX, box0, ticks, "work/consume_order.json")
bad = [t["t"] for t, pl in zip(out["ticks"], f.plan) if pl["inventory_ui"] and not t["playerInventory"]]
if bad:
    for t in out["ticks"][22:40]: print(t["t"], t["phase"], t["keys"], t["playerInventory"], t["mouseItem"], tt_chest(t["t"]))
    raise SystemExit(("crafting UI emulated while the inventory is closed", bad))
for t, tt in zip(out["ticks"], ticks):
    ex = tt.get("extra", {}); t["sources"] = {tag: int(ex[tag]["ret"]) for tag, _, _ in WATCH}; t["player_chest"] = ex["chest"]
    t["recipe_chests"] = [c["index"] for c in ex["rc"]]
out["clicks"] = [dict(recipe=r, list_index=i, first_click_tick=t) for r, i, t in clicks]
out["fixtures"] = fixtures.__doc__ or __doc__
json.dump(out, open("work/consume_order.json", "w"))
prev = None
for t in out["ticks"]:
    key = (json.dumps(t["sources"]), t["player_chest"], json.dumps(t["mouseItem_after_draw"]))
    if key != prev: print("t%-3d %-20s chest=%d rc=%s mouse=%s %s" % (t["t"], t["phase"], t["player_chest"], t["recipe_chests"], t["mouseItem_after_draw"], t["sources"]))
    prev = key
print("avail at first click:", [out["ticks"][c["first_click_tick"] - 2]["availableRecipe"] for c in out["clicks"]])
