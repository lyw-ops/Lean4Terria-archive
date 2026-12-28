#!/usr/bin/env python3
"""Case B: the four personal-storage furniture tiles, native Player.Update input on the seed42 copy (spawn meadow, player
at x 2055 / floor 296, flat grass floor 2036-2067). Per item, one session:
  place  : item in slot 0, hold MouseLeft on (2060,295) 15 frames (PlaceThing) -> placed cells / frames.
           The piggy bank (tile 29) only anchors on a table: a Work Bench (slot 1) is placed at (2060,295) first
           and the piggy bank goes on top at (2060,294); on bare floor it is refused (work/probe_piggy.json).
  open   : hover + right-click the bottom-left cell -> player.chest (-2 piggy, -3 safe, -4 forge, -5 void vault), chestX/Y
  toggle : right-click the same object again (any of its cells) -> closes
  reopen : right-click the TOP-RIGHT cell -> opens again (top-left recomputed from the clicked cell's frame)
  walk   : hold Left until HandleBeingInChestRange closes it
Extra: void_vault_disabled - fixture player.disableVoidBag = 0 before the right-click (vault refuses to open).
-> work/caseB_<item>.json, work/caseB_summary.json"""
import sys
from banklib import *
BOX = (2048, 286, 2068, 297)
ITEMS = {"piggy_bank": 87, "safe": 346, "defenders_forge": 3813, "void_vault": 4076}
PF2 = [("chest", "i32"), ("chestX", "i32"), ("chestY", "i32"), ("disableVoidBag", "i32")]
def watch(s, p):
    for f, k in PF2: s.getf(p + f, "player", f, k)
    s.dump2(p + "obj", 2058, 290, 2064, 296)

def run_item(name, item, disabled=False):
    piggy = item == 87
    f = Session([(0, item, 1)] + ([(1, 36, 1)] if piggy else []), box=BOX, name="caseB_" + name, chests=True, stand=2055, floor=296)
    item_field(f.s, "inventory", 0, "createTile", "createTile"); item_field(f.s, "inventory", 0, "placeStyle", "placeStyle")
    for _ in range(10): f.tick("settle", extra=watch)
    if piggy:
        f.tick("select_bench", {"Hotbar2"}, extra=watch)
        for _ in range(3): f.tick("idle", extra=watch)
        for _ in range(12): f.tick("place_bench", {"MouseLeft"}, (2060, 295), extra=watch)
        f.tick("select_piggy", {"Hotbar1"}, extra=watch)
        for _ in range(3): f.tick("idle", extra=watch)
    for _ in range(15): f.tick("place", {"MouseLeft"}, (2060, 294 if piggy else 295), extra=watch)
    for _ in range(5): f.tick("idle", (), (2060, 295), extra=watch)
    return f

def cells_of(t):
    return {k: v for k, v in t["tiles_changed"].items()}

def scenario(name, item, disabled=False):
    f = run_item(name, item)
    # discover the placed footprint from a dry pass
    f0 = f; box0, ticks = f0.run(); r = dict(f0.res)
    placed = {}
    for tt in ticks:
        for k, c in cells2(tt["extra"]["obj"], 2058, 290, 2064, 296).items():
            if c["active"] and c["type"] == int(r["createTile"]["ret"]): placed[k] = (c["type"], c["frameX"], c["frameY"])
    if not placed: return dict(item=item, placed={}, note="not placed")
    xs = sorted({k[0] for k in placed}); ys = sorted({k[1] for k in placed})
    bl = (xs[0], ys[-1]); tr = (xs[-1], ys[0])
    f = run_item(name, item)
    if disabled: f.s.setf("player", "disableVoidBag", "i32", 0)
    f.tick("hover_bl", (), bl, extra=watch); f.tick("rclick_bl", {"MouseRight"}, bl, extra=watch)
    for _ in range(5): f.tick("open", (), bl, inventory_ui=not disabled, extra=watch)
    if not disabled:
        f.tick("rclick_toggle", {"MouseRight"}, bl, extra=watch)
        for _ in range(5): f.tick("after_toggle", (), tr, extra=watch)
        f.tick("rclick_tr", {"MouseRight"}, tr, extra=watch)
        for _ in range(5): f.tick("reopened", (), tr, inventory_ui=True, extra=watch)
        for _ in range(45): f.tick("walk_left", {"Left"}, tr, inventory_ui=True, extra=watch)
    box0, ticks = f.run(); r = dict(f.res)
    out = []
    for tt in ticks:
        ex = tt.pop("extra"); tt["_c"] = {k: ex[k] for k, _ in PF2}
    o = export(f.name, __doc__, BOX, box0, ticks, "work/caseB_%s.json" % name)
    for t, tt in zip(o["ticks"], ticks): t["chest_state"] = tt["_c"]
    json.dump(o, open("work/caseB_%s.json" % name, "w"))
    ev = []
    prev = None
    for t in o["ticks"]:
        k = (t["chest_state"]["chest"], t["playerInventory"])
        if k != prev: ev.append(dict(t=t["t"], phase=t["phase"], pos_x=t["pos"][0], chest=t["chest_state"], inventory_open=t["playerInventory"]))
        prev = k
    ct = "%d@" % int(r["createTile"]["ret"])
    place_tick = next((t for t in o["ticks"] if any(v[1].startswith(ct) for v in t["tiles_changed"].values())), None)
    return dict(item=item, createTile=int(r["createTile"]["ret"]), placeStyle=int(r["placeStyle"]["ret"]),
                placed={"%d,%d" % k: "%d@%d,%d" % v for k, v in sorted(placed.items())}, bottom_left=bl, top_right=tr,
                place_frame=place_tick["t"] if place_tick else None, inventory_after=o["ticks"][-1]["inventory"], events=ev)

SUM = {}
for n, it in ITEMS.items():
    SUM[n] = scenario(n, it); print(n, json.dumps(SUM[n])[:900])
SUM["void_vault_disableVoidBag_0"] = scenario("void_vault_disabled", 4076, disabled=True); print("disabled", json.dumps(SUM["void_vault_disableVoidBag_0"]["events"]))
json.dump(SUM, open("work/caseB_summary.json", "w"), indent=1)
