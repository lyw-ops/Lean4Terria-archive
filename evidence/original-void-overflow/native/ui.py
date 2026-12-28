#!/usr/bin/env python3
"""Native chest UI traces (Player.Update: LookForTileInteractions -> TileInteractionsUse -> OpenChest; HandleBeingInChestRange)
on the seed42 copy, plus a native open-reach sweep. Scenarios -> work/ui_<name>.json
  walk_away      right-click dresser 21 (3218,602) from x 3213, then hold Left until the dresser closes by itself
  through_wall   fixture: stone column (WorldGen.PlaceTile type 1) at x 3217 rows 599-603 between player and dresser;
                 right-click still opens it (no line-of-sight test)
  locked_gold    player at x 3236 / floor 630 next to gold chest 13 (3242,629, locked): right-click without key ->
                 nothing; Golden Key (327) put in slot 5 -> right-click unlocks; right-click again -> opens
  locked_biome   right-click biome chest 8 (3203,602) with no key -> stays closed
open_sweep (work/ui_open_sweep.json): for each player.position.x (teleport fixture, chest reset to -1, inventory closed)
  one idle frame then one MouseRight frame with the cursor on the left (3218,602) or right (3220,602) top cell."""
import sys, json
from dungeon import *
BOX = (3196, 596, 3246, 632)
WF = [("chest", "i32"), ("chestX", "i32"), ("chestY", "i32"), ("controlUseTile", "bool"), ("releaseUseTile", "bool"), ("tileInteractAttempted", "bool")]
def watch(s, p):
    for f, k in WF: s.getf(p + f, "player", f, k)
def frames(chest_xy):
    def w(s, p):
        watch(s, p); s.dump2(p + "chesttile", chest_xy[0], chest_xy[1], chest_xy[0], chest_xy[1])
    return w

def finish(f, name, doc, xy):
    box0, ticks = f.run()
    for tt in ticks:
        ex = tt.pop("extra"); c = cells2(ex["chesttile"], xy[0], xy[1], xy[0], xy[1])[tuple(xy)]
        tt["_chest"] = {k: ex[k] for k, _ in WF}; tt["_tile"] = "%d@%d,%d" % (c["type"], c["frameX"], c["frameY"])
    out = export(f.name, doc, BOX, box0, ticks, "work/ui_%s.json" % name)
    for t, tt in zip(out["ticks"], ticks): t["chest"] = tt["_chest"]; t["chest_tile"] = tt["_tile"]
    json.dump(out, open("work/ui_%s.json" % name, "w"))
    prev = None
    for t in out["ticks"]:
        k = (t["chest"]["chest"], t["playerInventory"], t["chest_tile"], json.dumps(t["inventory"]))
        if k != prev: print("  t%-3d %-18s pos=%s chest=%d inv_open=%s tile=%s inv=%s" % (t["t"], t["phase"], [round(v, 3) for v in t["pos"]], t["chest"]["chest"], t["playerInventory"], t["chest_tile"], [x[:3] for x in t["inventory"]]))
        prev = k

SC = {}
def sc(fn): SC[fn.__name__] = fn; return fn

@sc
def walk_away():
    xy = (3218, 602); f = Session([], box=BOX, name="ui_walk_away", chests=True, **STAND); w = frames(xy)
    for _ in range(10): f.tick("settle", extra=w)
    f.tick("hover", (), xy, extra=w); f.tick("right_click", {"MouseRight"}, xy, extra=w)
    for _ in range(5): f.tick("open", (), xy, inventory_ui=True, extra=w)
    for _ in range(40): f.tick("walk_left", {"Left"}, xy, inventory_ui=True, extra=w)
    for _ in range(5): f.tick("after", (), xy, inventory_ui=True, extra=w)
    finish(f, "walk_away", SC["walk_away"].__doc__, xy)

@sc
def through_wall():
    xy = (3218, 602)
    def pre(s):
        for y in range(599, 604): place_tile(s, 3217, y, 1, "stone%d" % y)
    f = Session([], box=BOX, name="ui_through_wall", chests=True, pre=pre, **STAND); w = frames(xy)
    for _ in range(10): f.tick("settle", extra=w)
    f.tick("hover", (), xy, extra=w); f.tick("right_click", {"MouseRight"}, xy, extra=w)
    for _ in range(5): f.tick("open", (), xy, inventory_ui=True, extra=w)
    finish(f, "through_wall", SC["through_wall"].__doc__, xy)
    print("  stone column cells after:", {k: v for k, v in json.load(open("work/ui_through_wall.json"))["ticks"][-1]["tiles_changed"].items()} or "(placed before frame 1, see box_before)")

@sc
def locked_gold():
    xy = (3242, 629); f = Session([], box=BOX, name="ui_locked_gold", chests=True, stand=3236, floor=630); w = frames(xy)
    for _ in range(10): f.tick("settle", extra=w)
    f.tick("hover", (), xy, extra=w); f.tick("right_click_no_key", {"MouseRight"}, xy, extra=w)
    for _ in range(5): f.tick("idle", (), xy, extra=w)
    f.s.setinv(5, 327, 1)                                    # fixture: Golden Key into slot 5
    f.tick("got_key", (), xy, extra=w); f.tick("right_click_key", {"MouseRight"}, xy, extra=w)
    for _ in range(5): f.tick("idle", (), xy, extra=w)
    f.tick("right_click_open", {"MouseRight"}, xy, extra=w)
    for _ in range(5): f.tick("open", (), xy, inventory_ui=True, extra=w)
    finish(f, "locked_gold", SC["locked_gold"].__doc__, xy)

@sc
def locked_biome():
    xy = (3203, 602); f = Session([], box=BOX, name="ui_locked_biome", chests=True, **STAND); w = frames(xy)
    for _ in range(10): f.tick("settle", extra=w)
    f.tick("hover", (), xy, extra=w); f.tick("right_click", {"MouseRight"}, xy, extra=w)
    for _ in range(5): f.tick("idle", (), xy, extra=w)
    finish(f, "locked_biome", SC["locked_biome"].__doc__, xy)

@sc
def open_sweep():
    s = CStream(); setup_native(s, [], **STAND)
    for _ in range(5): ntick(s, set(), (3218, 602))
    xs = list(range(51360, 51420, 2)) + list(range(51560, 51640, 2))
    rows = []
    for cell in ((3218, 602), (3220, 602)):
        for x in xs:
            s.setf("player", "chest", "i32", -1); s.setf("Main", "playerInventory", "bool", False)
            s.setf("player", "position", "vec2", (float(x), POS[1])); s.setf("player", "velocity", "vec2", (0.0, 0.0))
            ntick(s, set(), cell); ntick(s, {"MouseRight"}, cell)
            s.getf("o%d_%d" % (cell[0], x), "player", "chest", "i32"); s.getf("p%d_%d" % (cell[0], x), "player", "position", "vec2")
    res, _ = run_named("ui_open_sweep", s); r = dict(res)
    for cell in ((3218, 602), (3220, 602)):
        for x in xs:
            rows.append(dict(cursor=list(cell), set_x=x, position_after=r["p%d_%d" % (cell[0], x)], opened=r["o%d_%d" % (cell[0], x)] == 21))
    json.dump(dict(format="lean4terria-open-sweep-v1", note=SC["open_sweep"].__doc__, samples=rows), open("work/ui_open_sweep.json", "w"), indent=0)
    for cell in ((3218, 602), (3220, 602)):
        seq = [q for q in rows if q["cursor"] == list(cell)]
        print("  cursor", cell, "edges:", [(a["set_x"], a["opened"], b["set_x"], b["opened"]) for a, b in zip(seq, seq[1:]) if a["opened"] != b["opened"]])

for n in (sys.argv[1:] or list(SC)):
    print("==", n); SC[n]()
