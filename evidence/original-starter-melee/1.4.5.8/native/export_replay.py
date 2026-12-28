#!/usr/bin/env python3
"""Random-stream positions for the Lean replay: for every trace (work/melee_*.json, work/npc_*.json) and tick, the number
of draws each stream (UpdatePlayers 'P', UpdateProjectiles 'J') had made since new UnifiedRandom(worldSeed) when the
stage started, and how many the stage made.  The start states are checked against seed(worldSeed).
usage: export_replay.py -> work/replay_index.json"""
import json, glob, os
from rng_analyze import seed_state
from placelib import draws_between

out = {}
for p in sorted(glob.glob("work/melee_*.json")) + sorted(glob.glob("work/npc_*.json")):
    o = json.load(open(p)); name = os.path.basename(p)[:-5]
    s0 = seed_state(o["world_seed"]); rows = []; start = {}
    for k, st in (("P", "UpdatePlayers"), ("J", "UpdateProjectiles")):
        n, inext = draws_between(0, s0, o["rng_start"][st]); assert n is not None, (name, k)
        start[k] = [n, o["rng_start"][st], inext]
    for t in o["ticks"]:
        row = {}
        for k in "PJ":
            pos, prev, inext = start[k]
            d = t[k]["rng_draws"]; nd, inext2 = draws_between(inext, prev, t["rng_after"][k]); assert nd == d, (name, t["t"], k)
            row[k] = [pos, d]; start[k] = [pos + d, t["rng_after"][k], inext2]
        rows.append(row)
    out[name] = rows
json.dump(out, open("work/replay_index.json", "w"))
print(len(out), "traces indexed")
