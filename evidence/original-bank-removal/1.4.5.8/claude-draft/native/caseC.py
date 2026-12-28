#!/usr/bin/env python3
"""Case C: world-chest transfers. Dresser 21 (3218,602) in the dungeon room of the seed42 copy is opened by a native
right-click (player x 3213 / floor 604); then ONE vanilla UI entry point is called directly per process:
  quick_stack   ChestUI.QuickStack(false)        deposit_all   ChestUI.DepositAll()        loot_all   ChestUI.LootAll()
  Slot clicks are one UI frame each: Main.mouseLeft/Release (or mouseRight/Release) set, stackSplit 0, cursorOverride -1,
  then vanilla ItemSlot.Handle(inv, context, slot, true) (OverrideHover -> LeftClick -> RightClick -> MouseHover):
  shift_inv     ItemSlot.ShiftForcedOn = true; inventory (Context.InventoryItem = 0) slots 11, 13 (favorited), 12
  shift_chest   ShiftForcedOn; chest.item (Context.ChestItem = 3) slot 0
  click_move    inventory 14 (Torch x20 to the cursor) -> chest 2 (onto favorited Torch x3); inventory 12 (sword prefix 1)
                -> chest 1 (sword prefix 0: swap)
  right_click   right button on chest slot 0 twice
Fixtures (vanilla API): inventory 10 Wood x50 FAVORITED, 11 Wood x30, 12 Copper Shortsword 3507 prefix 1,
  13 Copper Shortsword prefix 0 FAVORITED, 14 Torch 8 x20, 15 Gel 23 x5, 16 Copper Bar 20 x3 (not in the chest);
  dresser 21: 0 Wood x10, 1 Copper Shortsword prefix 0, 2 Torch x3 FAVORITED (chest favorites are not saved).
  -> work/caseC.json"""
import sys
from banklib import *
INV = [(10, 9, 50), (11, 9, 30), (12, 3507, 1), (13, 3507, 1), (14, 8, 20), (15, 23, 5), (16, 20, 3)]

def base(name):
    s = CStream(); setup_native(s, INV, **STAND)
    s.invprefix("p12", 12, 1); s.invprefix("p13", 13, 0)
    for k in (10, 13): player_reg(s); regf(s, "inventory"); regidx(s, k); regsetf(s, "favorited", "bool", True)
    put(s, 21, 0, 9, 10); put(s, 21, 1, 3507, 1); put(s, 21, 2, 8, 3, fav=True)
    for _ in range(10): ntick(s, set(), (3218, 602))
    ntick(s, {"MouseRight"}, (3218, 602))
    for _ in range(3): ntick(s, set(), (3218, 602))
    s.getf("chest_open", "player", "chest", "i32")
    dump_store(s, "before", "inventory", 58); chest_dump(s, "cbefore", 21, range(40)); s.mouseitem("mbefore")
    return s
def chest_items_reg(s): chest_reg(s, 21); regf(s, "item")
def inv_reg(s): player_reg(s); regf(s, "inventory")
def click(s, tag, holder, ctx, slot, right=False):
    """one drawn UI frame over the slot: vanilla ItemSlot.Handle(inv, context, slot, true)
    = OverrideHover (sets Main.cursorOverride, e.g. shift -> transfer) -> LeftClick -> RightClick -> MouseHover"""
    s.setf("Main", "mouseLeft", "bool", not right); s.setf("Main", "mouseLeftRelease", "bool", not right)
    s.setf("Main", "mouseRight", "bool", right); s.setf("Main", "mouseRightRelease", "bool", right)
    s.setf("Main", "stackSplit", "i32", 0); sets(s, "Terraria.Main", "cursorOverride", "i32", -1)
    (chest_items_reg if holder == "chest" else inv_reg)(s)
    s.callm2(tag, "static", "Handle", [("reg", None), ("i32", ctx), ("i32", slot), ("bool", True)], static_type="Terraria.UI.ItemSlot")
    s.gets(tag + ".co", "Terraria.Main", "cursorOverride", "i32")
    s.mouseitem(tag + ".mouse")

def op_quick_stack(s): s.callm2("op", "static", "QuickStack", [("bool", False)], static_type="Terraria.UI.ChestUI")
def op_deposit_all(s): s.callm2("op", "static", "DepositAll", [], static_type="Terraria.UI.ChestUI")
def op_loot_all(s): s.callm2("op", "static", "LootAll", [], static_type="Terraria.UI.ChestUI")
def op_shift_inv(s):
    sets(s, "Terraria.UI.ItemSlot", "ShiftForcedOn", "bool", True)
    for k in (11, 13, 12): click(s, "shift_inv_%d" % k, "inv", 0, k)
def op_shift_chest(s):
    sets(s, "Terraria.UI.ItemSlot", "ShiftForcedOn", "bool", True); click(s, "shift_chest_0", "chest", 3, 0)
def op_click_move(s):
    click(s, "pick_inv14", "inv", 0, 14); click(s, "drop_chest2", "chest", 3, 2)
    click(s, "pick_inv12", "inv", 0, 12); click(s, "swap_chest1", "chest", 3, 1)
def op_right_click(s):
    click(s, "rclick1", "chest", 3, 0, right=True); click(s, "rclick2", "chest", 3, 0, right=True)

OPS = {"quick_stack": op_quick_stack, "deposit_all": op_deposit_all, "loot_all": op_loot_all, "shift_inv": op_shift_inv,
       "shift_chest": op_shift_chest, "click_move": op_click_move, "right_click": op_right_click}
OUT = {}
for name, op in OPS.items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    s = base(name); op(s)
    dump_store(s, "after", "inventory", 58); chest_dump(s, "cafter", 21, range(40)); s.mouseitem("mafter")
    res, _ = run_named("caseC_" + name, s); r = dict(res)
    assert r["chest_open"] == 21, r["chest_open"]
    clicks = {t[:-6]: dict(cursor_item=list(v), cursorOverride=r[t[:-6] + ".co"]) for t, v in res if t.endswith(".mouse")}
    OUT[name] = dict(prefix_set={"12": r["p12"], "13": r["p13"]}, inventory_before=parse_store(res, "before", "inventory", 58),
                     chest_before=parse_chest(res, "cbefore")["items"], mouse_before=list(r["mbefore"]),
                     cursor_after_each_click=clicks, inventory_after=parse_store(res, "after", "inventory", 58),
                     chest_after=parse_chest(res, "cafter")["items"], mouse_after=list(r["mafter"]))
    f = lambda L: [(x["slot"], x["type"], x["stack"], x["prefix"], int(x["favorited"])) for x in L]
    print("==", name, "prefixes ok", r["p12"], r["p13"])
    print("   inv  ", f(OUT[name]["inventory_after"])); print("   chest", f(OUT[name]["chest_after"])); print("   mouse", OUT[name]["mouse_after"], clicks)
json.dump(dict(note=__doc__, contexts=dict(InventoryItem=0, InventoryCoin=1, InventoryAmmo=2, ChestItem=3, BankItem=4, MouseItem=21, VoidItem=32), cases=OUT),
          open("work/caseC.json", "w"), indent=1)
