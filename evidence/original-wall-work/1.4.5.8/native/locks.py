#!/usr/bin/env python3
"""Locked chests, native desktop right-click (Player.Update -> LookForTileInteractions -> TileInteractionsUse ->
Chest.Unlock / OpenChest) on fresh copies of the vanilla-generated seed42 world. Each scenario = one process:
settle 10 frames, hover the chest's top-left cell 1 frame, right-click 1 frame, 5 idle frames, right-click again,
5 idle frames (no crafting-UI emulation needed: no recipe hover). Key placement and gates are test fixtures
(inventory via SETINV / Main.mouseItem, bank4 via API, NPC.downedPlantBoss).  -> work/lock_<scenario>.json, work/locks_summary.json"""
import sys
from banklib import *
STANDS = json.load(open(os.path.join(HERE, "work", "stands.json")))
K_GOLD, K_SHADOW, K_DESERT = 327, 329, 4714
K_BIOME = {23: 1533, 24: 1534, 25: 1535, 26: 1536, 27: 1537}

def watch_for(cx, cy, slots):
    def w(s, p):
        for f, k in (("chest", "i32"), ("chestX", "i32"), ("chestY", "i32")): s.getf(p + f, "player", f, k)
        s.dump2(p + "cells", cx, cy, cx + 1, cy + 1)
        for sl in slots:
            if sl[0] == "inv": item_field(s, "inventory", sl[1], "stack", p + "inv%d" % sl[1]); item_field(s, "inventory", sl[1], "type", p + "invt%d" % sl[1])
            else: item_field(s, "bank4", sl[1], "stack", p + "b4_%d" % sl[1])
        s.mouseitem(p + "mouse")
    return w

SC = {}
def sc(name, chest, inv, slots, plant=False, bank4=(), mouse=None, inv_open=False, doc="", build=None):
    SC[name] = dict(chest=chest, inv=inv, slots=slots, plant=plant, bank4=bank4, mouse=mouse, inv_open=inv_open, doc=doc, build=build)

sc("gold_hotbar", 13, [(2, K_GOLD, 1)], [("inv", 2)], doc="Golden Key in hotbar slot 2")
sc("gold_stack3_main", 13, [(20, K_GOLD, 3)], [("inv", 20)], doc="3 Golden Keys in main slot 20")
sc("gold_order_all", 13, [(5, K_GOLD, 1), (20, K_GOLD, 1), (52, K_GOLD, 1), (56, K_GOLD, 1)], [("inv", 5), ("inv", 20), ("inv", 52), ("inv", 56), ("b4", 0)],
   bank4=[(0, K_GOLD, 1)], doc="keys in hotbar 5, main 20, coin row 52, ammo row 56, and void vault slot 0 with an open Void Bag (inv 3)")
sc("gold_order_coin_ammo", 13, [(52, K_GOLD, 1), (56, K_GOLD, 1)], [("inv", 52), ("inv", 56)], doc="keys only in coin row 52 and ammo row 56")
sc("gold_ammo_only", 13, [(56, K_GOLD, 1)], [("inv", 56)], doc="key only in ammo slot 56")
sc("gold_voidbag", 13, [], [("b4", 3)], bank4=[(3, K_GOLD, 1)], doc="key only in the void vault (slot 3), open Void Bag 4131 in inv 3")
sc("gold_voidbag_closed", 13, [], [("b4", 3)], bank4=[(3, K_GOLD, 1)], doc="key only in the void vault, but the bag is the closed Void Bag 5325")
sc("gold_cursor", 13, [], [("inv", 58)], mouse=(K_GOLD, 1), inv_open=True, doc="inventory open, Golden Key on the cursor (Main.mouseItem / inventory[58])")
sc("gold_no_key", 13, [], [], doc="no key")
sc("shadow", 62, [(20, K_SHADOW, 1)], [("inv", 20)], doc="Shadow Key in main slot 20 (underworld shadow chest)")
sc("shadow_with_gold_key", 62, [(5, K_GOLD, 1)], [("inv", 5)], doc="only a Golden Key: wrong key for a shadow chest")
sc("biome_frozen_no_plantera", 8, [(20, K_BIOME[27], 1)], [("inv", 20)], doc="Frozen Key, NPC.downedPlantBoss false")
sc("biome_frozen_plantera", 8, [(20, K_BIOME[27], 1)], [("inv", 20)], plant=True, doc="Frozen Key, downedPlantBoss true (fixture)")
sc("biome_frozen_wrong_key", 8, [(20, K_BIOME[23], 1)], [("inv", 20)], plant=True, doc="Jungle Key on the Frozen chest, downedPlantBoss true")
sc("biome_jungle_plantera", 5, [(20, K_BIOME[23], 1)], [("inv", 20)], plant=True, doc="Jungle Key on the Jungle chest, downedPlantBoss true")
sc("biome_corruption_plantera", 6, [(20, K_BIOME[24], 1)], [("inv", 20)], plant=True, doc="Corruption Key on the Corruption chest")
sc("biome_hallowed_plantera", 7, [(20, K_BIOME[26], 1)], [("inv", 20)], plant=True, doc="Hallowed Key on the Hallowed chest")
sc("desert467_no_plantera", 9, [(20, K_DESERT, 1)], [("inv", 20)], doc="tile 467 style 13 (locked desert chest), Desert Key, no Plantera")
sc("desert467_plantera", 9, [(20, K_DESERT, 1)], [("inv", 20)], plant=True, doc="tile 467 style 13, Desert Key, downedPlantBoss true")

BUILT = dict(chest=[2060, 294], stand=dict(x=2055, floor=296))   # constructed chests: spawn meadow, grass floor y 296
sc("crimson_built_no_plantera", 174, [(20, K_BIOME[25], 1)], [("inv", 20)], build=25,
   doc="constructed: WorldGen.PlaceTile(2060,295,21,style 25) = locked Crimson chest (index 174); Crimson Key; no Plantera")
sc("crimson_built_plantera", 174, [(20, K_BIOME[25], 1)], [("inv", 20)], build=25, plant=True,
   doc="constructed locked Crimson chest; Crimson Key; downedPlantBoss true")
sc("style36_built_gold_key", 174, [(20, K_GOLD, 1)], [("inv", 20)], build=36,
   doc="constructed: tile 21 style 36 (frameX 1296, a locked style that takes the Golden Key); no Plantera needed")

def run(name, spec, world=None, post=None):
    c = BUILT if spec["build"] is not None else STANDS[str(spec["chest"])]; cx, cy = c["chest"]; st = c["stand"]
    inv = list(spec["inv"])
    if spec["bank4"] or name == "gold_voidbag_closed": inv.append((3, 5325 if name == "gold_voidbag_closed" else 4131, 1))
    def pre(s):
        if spec["plant"]: sets(s, "Terraria.NPC", "downedPlantBoss", "bool", True)
        if spec["build"] is not None:     # vanilla WorldGen.PlaceTile(x, bottom row, 21, mute, forced, plr, style) -> PlaceChest
            place_tile(s, 2060, 295, 21, "build", style=spec["build"])
        for sl, t, n in spec["bank4"]: put(s, "bank4", sl, t, n)
        if post: post(s)
    f = Session(inv, st["x"], st["floor"], (cx - 1, cy - 1, cx + 2, cy + 2), "lock_" + name, chests=True, pre=pre, world=world)
    w = watch_for(cx, cy, spec["slots"])
    for _ in range(10): f.tick("settle", extra=w)
    ui = False
    if spec["inv_open"]:
        f.tick("open_inventory", {"Inventory"}, inventory_ui=False, extra=w); f.s.setmouse(*spec["mouse"]); ui = True
        f.tick("cursor_key", (), (cx, cy), inventory_ui=False, extra=w)
    f.tick("hover", (), (cx, cy), inventory_ui=False, extra=w)
    f.tick("rclick1", {"MouseRight"}, (cx, cy), inventory_ui=False, extra=w)
    return f, (cx, cy), w, ui

def finish(f, name, spec, cxy, w, ui):
    cx, cy = cxy
    for _ in range(5): f.tick("idle1", (), (cx, cy), inventory_ui=False, extra=w)
    f.tick("rclick2", {"MouseRight"}, (cx, cy), inventory_ui=False, extra=w)
    for _ in range(5): f.tick("idle2", (), (cx, cy), inventory_ui=False, extra=w)
    box0, ticks = f.run()
    rows = []
    for tt in ticks:
        ex = tt.pop("extra")
        cells = cells2(ex["cells"], cx, cy, cx + 1, cy + 1)
        tt["_lock"] = dict(chest=ex["chest"], chestX=ex["chestX"], chestY=ex["chestY"], mouse=list(ex["mouse"]),
                           cells={"%d,%d" % k: "%d@%d,%d" % (v["type"], v["frameX"], v["frameY"]) for k, v in sorted(cells.items())},
                           keys={k: int(v["ret"]) for k, v in ex.items() if k.startswith(("inv", "b4_")) and isinstance(v, dict)})
    out = export(f.name, spec["doc"], (cx - 1, cy - 1, cx + 2, cy + 2), box0, ticks, "work/lock_%s.json" % name)
    for t, tt in zip(out["ticks"], ticks): t["lock"] = tt["_lock"]
    # UI emulation check (draw-side crafting/stack lines only while the inventory is open)
    json.dump(out, open("work/lock_%s.json" % name, "w"))
    ev, prev = [], None
    for t in out["ticks"]:
        k = json.dumps([t["lock"]["chest"], t["lock"]["cells"], t["lock"]["keys"], t["lock"]["mouse"], t["playerInventory"]])
        if k != prev: ev.append(dict(t=t["t"], phase=t["phase"], playerInventory=t["playerInventory"], **t["lock"]))
        prev = k
    return dict(doc=spec["doc"], chest_index=spec["chest"], chest_xy=[cx, cy], stand=(BUILT if spec["build"] is not None else STANDS[str(spec["chest"])])["stand"], downedPlantBoss=spec["plant"], events=ev)

if __name__ == "__main__":
    SUM = {}
    for name, spec in SC.items():
        if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
        f, cxy, w, ui = run(name, spec); SUM[name] = finish(f, name, spec, cxy, w, ui)
        print("==", name, "|", spec["doc"])
        for e in SUM[name]["events"]: print("   t%-3d %-12s chest=%d inv_open=%s cells=%s keys=%s mouse=%s" % (e["t"], e["phase"], e["chest"], e["playerInventory"], list(e["cells"].values()), e["keys"], e["mouse"]))
    old = json.load(open("work/locks_summary.json")) if os.path.exists("work/locks_summary.json") and len(sys.argv) > 1 else {}
    old.update(SUM); json.dump(old, open("work/locks_summary.json", "w"), indent=1)
