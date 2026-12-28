#!/usr/bin/env python3
"""work/chest_<scenario>.json -> ../fixture/<scenario>.json for ../lean/ChestReplay.lean.
Starts at the first frame after the 10 settle frames. Per frame: held key, mouse tile, selected item and the stack in that
inventory slot before the frame, the box after the frame, FindChest at both spots, FindEmptyChest, player.chest, spawns
(slot, item, position / velocity bits), HitTile slots + order, the UpdatePlayers sample count and the samples before.
The runtime chest table before the first frame is rebuilt from what the capture knows: slots 0..173 hold the seed42
records (only their existence matters here; they get placeholder coordinates), and slot 174 holds the chest the fixture
created with WorldGen.PlaceTile, if any, with its contents."""
import json, glob, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rng_analyze import seed_state
CELL = re.compile(r"^(\d+)@(-?\d+),(-?\d+)(?:/s(\d+))?$")
def cell(s):
    if s == ".": return None
    t, fx, fy, sl = CELL.match(s).groups(); return [int(t), int(fx), int(fy), int(sl or 0)]
CONTENTS = {"nonempty_chest_pick": [[0, 9, 3]], "locked_gold_nonempty_pick": [[0, 9, 3]], "nonempty_chest_pick_dirt_below": [[0, 9, 3]]}
RAW = {"empty_chest_pick", "nonempty_chest_pick", "locked_gold_empty_pick", "locked_gold_nonempty_pick", "empty_chest_pick_dirt_below",
       "nonempty_chest_pick_dirt_below", "open_then_mine"}
os.makedirs("../fixture", exist_ok=True)
CONTENTS.update({"dresser_nonempty_pick": [[0, 9, 3]]})
RAW |= {"dresser_nonempty_pick", "dresser_pick_dirt_below", "chest467_locked_desert"}
for p in sorted(glob.glob("work/chest_*.json")) + sorted(glob.glob("work/chest2_*.json")):
    base = os.path.basename(p)
    name = base[6:-5] if base.startswith("chest_") else base[7:-5]
    if name in ("summary", "item_tables", "world", "save_reopen", "save_reopen_reload"): continue
    c = json.load(open(p))
    if "ticks" not in c or "hit_order" not in c["ticks"][0]: continue
    assert c["players_stream_state_start"] == seed_state(c["world_seed"]), name
    x0, y0, x1, y1 = c["box"]
    box = {(x, y): None for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    for k, v in c["box_before"].items():
        x, y = map(int, k.split(",")); box[(x, y)] = cell(v)
    start = 10
    drawn = 0; prev_slots = set(); prev_inv = None
    for t in c["ticks"][:start]:
        for k, (a, b) in t["tiles_changed"].items():
            x, y = map(int, k.split(",")); box[(x, y)] = cell(b)
        drawn += t["rng_draws_players_stage"]; prev_slots = {s for s, _, _ in t["world_items"]}; prev_inv = t["inventory"]
    init = [[x, y] + v for (x, y), v in sorted(box.items()) if v]
    # top-left of the fixture's PlaceTile container: frameX at a style boundary, frameY 0
    raw_at = None
    if name in RAW:
        for (x, y), v in sorted(box.items()):
            if v and v[0] in (21, 467, 88) and v[2] == 0 and v[1] % (54 if v[0] == 88 else 36) == 0:
                raw_at = [x, y]; break
    t0 = c["ticks"][start - 1]
    frames = []; cur = dict(box)
    for t in c["ticks"][start:]:
        for k, (a, b) in t["tiles_changed"].items():
            x, y = map(int, k.split(",")); cur[(x, y)] = cell(b)
        sel = t["selectedItem"]; inv_before = {e[0]: e for e in prev_inv}
        held_item = inv_before.get(sel, [sel, 0, 0])
        spawns = []
        for s, typ, st in t["world_items_after_players"]:
            if s in prev_slots: continue
            w = t["world_item_slots"][str(s)]
            spawns.append(dict(slot=s, type=typ, pos=[int(b, 16) for b in w["position_bits"]], vel=[int(b, 16) for b in w["velocity_bits"]]))
        frames.append(dict(t=t["t"], phase=t["phase"], held="MouseLeft" in t["keys"], target=t["mouse_tile"], pos=[int(b, 16) for b in t["pos_bits"]],
                           selected=sel, item=held_item[1], stack=held_item[2], draws=t["rng_draws_players_stage"], drawn_before=drawn,
                           slots_before=sorted(prev_slots), spawns=spawns, hits=t["hit_tile"], hit_order=t["hit_order"],
                           chest_A=t["chest_at_A"], chest_B=t["chest_at_B"], first_free=t["first_free_chest"], player_chest=t["player_chest"],
                           box_after=[[x, y] + v for (x, y), v in sorted(cur.items()) if v]))
        drawn += t["rng_draws_players_stage"]; prev_slots = {s for s, _, _ in t["world_items"]}; prev_inv = t["inventory"]
    out = dict(scenario=name, source="vanilla 1.4.5.8 capture native/work/chest_%s.json" % name, world_seed=c["world_seed"],
               width=4200, height=1200, box=c["box"], records_before=174, raw_chest=name in RAW, raw_at=raw_at, raw_contents=CONTENTS.get(name, []),
               player_chest_before=t0["player_chest"], support_variant=c.get("support_variant"), init=init, frames=frames)
    json.dump(out, open("../fixture/%s.json" % name, "w"))
    print(name, "frames", len(frames))
