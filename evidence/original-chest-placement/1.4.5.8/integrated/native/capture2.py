#!/usr/bin/env python3
"""Extra native Player.Update traces (same frame order and fields as capture.py) with objects written as raw tiles
(op 2, native placement frames; the meadow's rubble pile at x 2057-2059 is cleared first) after setup: per-cell hit accumulation when the target alternates between cells of
one object, drops triggered from other cells, and objects standing on a Work Bench that is mined.
Player at x 2057 / floor 296, Copper Pickaxe in slot 2 (Hotbar3), the object's bank slot 0 holds 7 Wood.
usage: capture2.py [scenario ...]  -> work/cap2_<scenario>.json"""
import sys, json
from capture import *

SAFE = lambda x, y: [(x, y, 97, 0, 0), (x, y + 1, 97, 0, 18), (x + 1, y, 97, 18, 0), (x + 1, y + 1, 97, 18, 18)]
BENCH = lambda x, y: [(x, y, 18, 0, 0), (x + 1, y, 18, 18, 0)]
PIGGY = lambda x, y: [(x, y, 29, 0, 0), (x + 1, y, 29, 18, 0)]
VAULT = lambda x, y: [(x + dx, y + dy, 491, 18 * dx, 18 * dy) for dx in range(3) for dy in range(3)]
FORGE = lambda x, y: [(x + dx, y + dy, 463, 18 * dx, 18 * dy) for dx in range(3) for dy in range(4)]
def alternate(cells):
    return lambda k: cells[(k // 15) % len(cells)]
SCN = {
    "safe_alternate_tl_br": (346, SAFE(2060, 294), alternate([(2060, 294), (2061, 295)])),
    "vault_three_cells": (4076, VAULT(2059, 293), alternate([(2059, 293), (2060, 294), (2061, 295)])),
    "forge_top_right": (3813, FORGE(2059, 292), lambda k: (2061, 292)),
    "vault_bottom_middle": (4076, VAULT(2059, 293), lambda k: (2060, 295)),
    "safe_on_bench_pick_bench_left": (346, BENCH(2060, 295) + SAFE(2060, 293), lambda k: (2060, 295)),
    "piggy_on_bench_pick_bench_right": (87, BENCH(2060, 295) + PIGGY(2060, 294), lambda k: (2061, 295)),
    "forge_support_right_column": (3813, FORGE(2059, 292), lambda k: (2061, 296)),
}


def run2(name, item, cells, target):
    bank = BANKOF[item]
    def pre(s):
        put(s, bank, 0, 9, 7)
        # the seed42 meadow has a 3x2 rubble pile (187) at x 2057-2059, y 294-295; clear all of it so that no object
        # overwrites part of it (a broken pile is destroyed by its own check, with extra samples)
        for x in range(2057, 2060):
            for y in (294, 295): s.tile(dict(x=x, y=y, type=0, active=False))
        for x, y, t, fx, fy in cells: s.tile(dict(x=x, y=y, type=t, frameX=fx, frameY=fy))
    f = Session([(2, 3509, 1)], 2057, 296, BOX, "cap2_" + name, chests=True, pre=pre)
    f.s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    w = extra(bank)
    for _ in range(10): f.tick("settle", extra=w)
    f.tick("select_pickaxe", {"Hotbar3"}, extra=w)
    for _ in range(3): f.tick("idle", extra=w)
    for k in range(150): f.tick("pick", {"MouseLeft"}, target(k), extra=w)
    for _ in range(40): f.tick("collect", (), target(149), extra=w)
    box0, ticks = f.run()
    rngs = collect_rng(f.res)
    for tt, st in zip(ticks, rngs[1:]):
        ex = tt.pop("extra"); tt["_x"] = ex; tt["_rng"] = st
    out = export(f.name, __doc__, BOX, box0, ticks, "work/cap2_%s.json" % name)
    out["world_seed"] = dict(f.res)["seed"]["ret"]
    out["players_stream_state_start"] = rngs[0]
    for t, tt in zip(out["ticks"], ticks):
        ex = tt["_x"]
        t["bank_slot0_wood"] = int(ex["bank0"]["ret"])
        t["world_item_slots"] = {str(i): {k.replace("witem.", ""): v for k, v in ex["w%d" % i].items()} for i in range(4)}
        t["hit_tile"] = [dict(slot=k, **{f_: int(ex["ht%d.%s" % (k, f_)]["ret"]) for f_ in HT}) for k in SLOTS]
        t["hit_order"] = [int(ex["ord%d" % k]["ret"]) for k in range(6)]
        t["players_stream_state_after"] = tt["_rng"]
    json.dump(out, open("work/cap2_%s.json" % name, "w"))
    return out


if __name__ == "__main__":
    want = sys.argv[1:]
    for n, (it, cells, tg) in SCN.items():
        if want and n not in want: continue
        o = run2(n, it, cells, tg)
        ev = [(t["t"], t["rng_draws_players_stage"], len(t["tiles_changed"]), t["world_items_after_players"], t["hit_tile"][:2])
              for t in o["ticks"] if t["phase"] == "pick" and t["rng_draws_players_stage"] > 3]
        print(n, "bank0 end", o["ticks"][-1]["bank_slot0_wood"])
        for e in ev: print("   t%-3d draws %d changed %d items %s hits %s" % e)
