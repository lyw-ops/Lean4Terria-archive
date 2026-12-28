#!/usr/bin/env python3
"""Direct calls on the seed42 copy with Main.rand = new UnifiedRandom(1) before each call: how many samples each
vanilla step of a pickaxe hit on personal-storage furniture draws (screenPosition (0,0), dedServ host: no sounds).
Objects are written as raw tiles with the frames native placement produced (work/cap_*.json box after placement).
-> work/probe_rng.json"""
import json
from banklib import *
from rng_analyze import seed_state
from placelib import draws_between
SAFE = [(2060, 294, 0, 0), (2060, 295, 0, 18), (2061, 294, 18, 0), (2061, 295, 18, 18)]
def put_obj(s, typ, cells):
    for x, y, fx, fy in cells: s.tile(dict(x=x, y=y, type=typ, frameX=fx, frameY=fy))
CALLS = []
def step(s, tag, fn):
    s.seed(1); fn(s); s.rng_state("%s.rng" % tag); s.items(tag + ".items"); CALLS.append(tag)
s = PStream() if False else None
from craftlib import CStream
s = CStream(); setup_native(s, [(2, 3509, 1)], 2057, 296, WORLD); s.clear_items()
s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
put_obj(s, 97, SAFE)
kt = lambda x, y, fail: (lambda s: s.callm2("_kt", "static", "KillTile", [("i32", x), ("i32", y), ("bool", fail), ("bool", False), ("bool", False)], static_type="Terraria.WorldGen"))
step(s, "safe_fail_TR", kt(2061, 294, True))
step(s, "safe_fail_BL", kt(2060, 295, True))
step(s, "dust_safe", lambda s: s.callm2("_d", "static", "KillTile_MakeTileDust", [("i32", 2061), ("i32", 294), ("tile", (2061, 294))], ret="i32", static_type="Terraria.WorldGen"))
step(s, "dustamount_fail", lambda s: s.callm2("dam_f", "static", "KillTile_GetTileDustAmount", [("bool", True), ("tile", (2061, 294))], ret="i32", static_type="Terraria.WorldGen"))
step(s, "dustamount_kill", lambda s: s.callm2("dam_k", "static", "KillTile_GetTileDustAmount", [("bool", False), ("tile", (2061, 294))], ret="i32", static_type="Terraria.WorldGen"))
step(s, "square_frame_safe", lambda s: s.callm2("_sq", "static", "SquareTileFrame", [("i32", 2061), ("i32", 294), ("bool", True)], static_type="Terraria.WorldGen"))
step(s, "safe_kill_TR", kt(2061, 294, False))
s.dump2("after_kill", 2058, 292, 2063, 297)
r, _ = run_named("probe_rng", s); r_ = r; r = dict(r)
out = {}
for tag in CALLS:
    st = [r["%s.rng.seed%d" % (tag, k)] for k in range(56)]
    n, _ = draws_between(0, seed_state(1), st)
    out[tag] = dict(draws=n, items=r[tag + ".items"])
out["dust_amount"] = dict(fail=r["dam_f"]["ret"], kill=r["dam_k"]["ret"])
json.dump(out, open("work/probe_rng.json", "w"), indent=1); print(json.dumps(out, indent=1))
