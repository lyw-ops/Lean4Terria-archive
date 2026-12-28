#!/usr/bin/env python3
"""Direct sweep of Player.HandleBeingInChestRange for the four bank tiles (placed natively first, as in caseB.py) and of
the right-click open reach (one idle + one MouseRight native frame per teleported position, cursor on the object's
bottom-left cell). Player y fixed at floor 296 for x sweeps; x fixed at 32880 for y sweeps.  -> work/bank_sweep.json"""
import json
from banklib import *
SPEC = {"piggy_bank": (87, -2, (2060, 294)), "safe": (346, -3, (2060, 295)), "defenders_forge": (3813, -4, (2059, 295)), "void_vault": (4076, -5, (2059, 295))}
OUT = {}
for name, (item, idx, cell) in SPEC.items():
    s = CStream(); setup_native(s, [(0, item, 1)] + ([(1, 36, 1)] if item == 87 else []), stand=2055, floor=296)
    for _ in range(10): ntick(s, set(), None)
    if item == 87:
        ntick(s, {"Hotbar2"}, None)
        for _ in range(3): ntick(s, set(), None)
        for _ in range(12): ntick(s, {"MouseLeft"}, (2060, 295))
        ntick(s, {"Hotbar1"}, None)
        for _ in range(3): ntick(s, set(), None)
        for _ in range(15): ntick(s, {"MouseLeft"}, (2060, 294))
    else:
        for _ in range(15): ntick(s, {"MouseLeft"}, (2060, 295))
    for _ in range(5): ntick(s, set(), cell)
    ntick(s, {"MouseRight"}, cell); s.getf("cx", "player", "chestX", "i32"); s.getf("cy", "player", "chestY", "i32"); s.getf("c0", "player", "chest", "i32")
    xs = list(range(32700, 33200, 2)); ys = list(range(4560, 4800, 2))
    for axis, vals in (("x", xs), ("y", ys)):
        for v in vals:
            pos = (float(v), 4694.0) if axis == "x" else (32880.0, float(v))
            s.setf("player", "position", "vec2", pos); s.setf("player", "chest", "i32", idx)
            s.b += b""; s.callm2("_h", "player", "HandleBeingInChestRange", []); s.getf("%s%d" % (axis, v), "player", "chest", "i32")
    res, _ = run_named("bank_sweep_" + name, s); r = dict(res)
    kx = [v for v in xs if r["x%d" % v] == idx]; ky = [v for v in ys if r["y%d" % v] == idx]
    OUT[name] = dict(tile_cell_clicked=cell, opened_index=r["c0"], chestX=r["cx"], chestY=r["cy"],
                     kept_open_position_x=[min(kx), max(kx)] if kx else None, kept_open_position_y=[min(ky), max(ky)] if ky else None,
                     contiguous_x=kx == list(range(min(kx), max(kx) + 1, 2)) if kx else None)
    print(name, OUT[name])
json.dump(OUT, open("work/bank_sweep.json", "w"), indent=1)
