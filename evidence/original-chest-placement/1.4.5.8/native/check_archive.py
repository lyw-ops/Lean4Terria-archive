#!/usr/bin/env python3
"""Compare work/cap_<scenario>.json against the archived ../../rm_<scenario>.json, field by field for every frame
-> work/archive_check.txt"""
import json, glob, os
F = ["phase", "keys", "mouse_tile", "selectedItem", "pos_bits", "vel", "tileTarget", "itemAnimation", "itemTime", "inventory",
     "tiles_changed", "world_items_after_players", "world_items", "rng_draws_players_stage", "bank_slot0_wood"]
lines = []
for p in sorted(glob.glob("work/cap_*.json")):
    n = os.path.basename(p)[4:-5]; a = json.load(open("../../rm_%s.json" % n)); c = json.load(open(p))
    bad = [(t["t"], f) for t, u in zip(a["ticks"], c["ticks"]) for f in F if t.get(f) != u.get(f)]
    same = len(a["ticks"]) == len(c["ticks"]) and not bad and a["box_before"] == c["box_before"]
    lines.append("%-26s frames %d/%d  %s%s" % (n, len(c["ticks"]), len(a["ticks"]), "IDENTICAL" if same else "DIFFERENT", "" if same else " " + str(bad[:6])))
open("work/archive_check.txt", "w").write("\n".join(lines) + "\n"); print("\n".join(lines))
