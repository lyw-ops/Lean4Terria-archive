#!/usr/bin/env python3
"""work/cap_<scenario>.json -> ../fixture/<scenario>.json for the Lean replay (../lean/Replay.lean).
Per scenario: the box cells at the first pick frame (box_before + every earlier tiles_changed), the stream position
(world seed, samples drawn before that frame), and per pick/collect frame the vanilla result: box cells after the
frame, the UpdatePlayers sample count, world item slots active before the frame, the spawns of the frame
(slot, type, position and velocity bits) and HitTile slot 0."""
import json, glob, os, re
CELL = re.compile(r"^(\d+)@(-?\d+),(-?\d+)(?:/s(\d+))?$")
def cell(s):
    if s == ".": return None
    m = CELL.match(s); t, fx, fy, sl = m.groups()
    return [int(t), int(fx), int(fy), int(sl or 0)]
os.makedirs("../fixture", exist_ok=True)
for p in sorted(glob.glob("work/cap_*.json")) + sorted(glob.glob("work/cap2_*.json")):
    c = json.load(open(p)); base = os.path.basename(p)
    name = base[4:-5] if base.startswith("cap_") else "x_" + base[5:-5]
    x0, y0, x1, y1 = c["box"]
    box = {(x, y): None for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    for k, v in c["box_before"].items():
        x, y = map(int, k.split(",")); box[(x, y)] = cell(v)
    start = next(i for i, t in enumerate(c["ticks"]) if t["phase"] == "pick")
    drawn = 0; prev_slots = set()
    for t in c["ticks"][:start]:
        for k, (a, b) in t["tiles_changed"].items():
            x, y = map(int, k.split(",")); box[(x, y)] = cell(b)
        drawn += t["rng_draws_players_stage"]; prev_slots = {s for s, _, _ in t["world_items"]}
    init = [[x, y] + v for (x, y), v in sorted(box.items()) if v]
    frames = []; cur = dict(box)
    for t in c["ticks"][start:]:
        for k, (a, b) in t["tiles_changed"].items():
            x, y = map(int, k.split(",")); cur[(x, y)] = cell(b)
        after = {s for s, _, _ in t["world_items_after_players"]}
        spawns = []
        for s, typ, st in t["world_items_after_players"]:
            if s in prev_slots: continue
            w = t["world_item_slots"][str(s)]
            spawns.append(dict(slot=s, type=typ, pos=[int(b, 16) for b in w["position_bits"]], vel=[int(b, 16) for b in w["velocity_bits"]]))
        frames.append(dict(t=t["t"], phase=t["phase"], held="MouseLeft" in t["keys"], target=t["mouse_tile"], pos=[int(b, 16) for b in t["pos_bits"]],
                           draws=t["rng_draws_players_stage"], drawn_before=drawn, slots_before=sorted(prev_slots), spawns=spawns,
                           itemAnimation=t["itemAnimation"], itemTime=t["itemTime"], hit=t["hit_tile"][0], hits=t["hit_tile"], hit_order=t["hit_order"],
                           box_after=[[x, y] + v for (x, y), v in sorted(cur.items()) if v]))
        drawn += t["rng_draws_players_stage"]; prev_slots = {s for s, _, _ in t["world_items"]}
    src = ("vanilla 1.4.5.8 capture work/%s (identical to ../../rm_%s.json)" % (base, name)) if base.startswith("cap_") else \
          ("vanilla 1.4.5.8 capture work/%s (capture2.py, objects written as raw tiles)" % base)
    out = dict(scenario=name, source=src,
               world_seed=c["world_seed"], width=4200, height=1200, box=c["box"], start_t=c["ticks"][start]["t"], init=init, frames=frames)
    json.dump(out, open("../fixture/%s.json" % name, "w"))
    print(name, "start t%d" % out["start_t"], "frames", len(frames), "drawn before", frames[0]["drawn_before"])
