#!/usr/bin/env python3
"""Re-capture of the 7 archived removal traces (../../native-removal.py, identical inputs and frame order) with the extra
fields the Lean replay needs: world items 0-3 (position / velocity Float32 bits), the player's HitTile slots 0-3 and the
full UpdatePlayers UnifiedRandom state after every frame (the state before frame t is the state after frame t-1; the
stream is created by Main.SwapRandom as new UnifiedRandom(ActiveWorldFileData.Seed)).
usage: capture.py [scenario ...]   -> work/cap_<scenario>.json, work/capture_summary.json"""
import sys, json
from banklib import *
from voidlib import WF
BANKOF = {87: "bank", 346: "bank2", 3813: "bank3", 4076: "bank4"}
SCN = {"safe_corner_top_right": (346, (2061, 294)), "forge_corner_bottom_left": (3813, (2059, 295)),
       "vault_corner_top_right": (4076, (2061, 293)), "piggy_right_cell": (87, (2061, 294)),
       "piggy_support_bench": (87, (2060, 295)), "safe_support_floor": (346, (2060, 296)), "vault_support_floor": (4076, (2060, 296))}
BOX = (2056, 289, 2064, 297)
HT = ("X", "Y", "damage", "type", "timeToLive")
# HitTile.data slots recorded per frame: new entries are written at bufferLocation (500, then 499, ...) and the
# first ones fill slot 0 up; work/probe_hitslots.json shows data[500] holding a second cell. order[0..5] is recorded too.
SLOTS = list(range(0, 6)) + list(range(494, 501))


def extra(bank):
    def w(s, p):
        item_field(s, bank, 0, "stack", p + "bank0"); s.getf(p + "chest", "player", "chest", "i32")
        s.defsnap([("witem", n, k) for n, k in WF])
        for i in range(4): s.snapi(p + "w%d" % i, i)
        for k in SLOTS:
            for f in HT:
                player_reg(s); regf(s, "hitTile"); regf(s, "data"); regidx(s, k); regf(s, f)
                s.callm2(p + "ht%d.%s" % (k, f), "reg", "ToString", [], ret="str")
        for k in range(6):
            player_reg(s); regf(s, "hitTile"); regf(s, "order"); regidx(s, k); s.callm2(p + "ord%d" % k, "reg", "ToString", [], ret="str")
    return w


def run(name, item, target):
    bank = BANKOF[item]
    inv = [(0, item, 1), (2, 3509, 1)] + ([(1, 36, 1)] if item == 87 else [])
    f = Session(inv, 2057, 296, BOX, "cap_" + name, chests=True, pre=lambda s: put(s, bank, 0, 9, 7))
    f.s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    w = extra(bank)
    for _ in range(10): f.tick("settle", extra=w)
    if item == 87:
        f.tick("select_bench", {"Hotbar2"}, extra=w)
        for _ in range(3): f.tick("idle", extra=w)
        for _ in range(12): f.tick("place_bench", {"MouseLeft"}, (2060, 295), extra=w)
        f.tick("select_piggy", {"Hotbar1"}, extra=w)
        for _ in range(3): f.tick("idle", extra=w)
    for _ in range(15): f.tick("place", {"MouseLeft"}, (2060, 294 if item == 87 else 295), extra=w)
    f.tick("select_pickaxe", {"Hotbar3"}, extra=w)
    for _ in range(3): f.tick("idle", extra=w)
    for _ in range(150): f.tick("pick", {"MouseLeft"}, target, extra=w)
    for _ in range(60): f.tick("collect", (), target, extra=w)
    box0, ticks = f.run()
    rngs = collect_rng(f.res)
    seed = dict(f.res)["seed"]["ret"]
    for tt, st in zip(ticks, rngs[1:]):
        ex = tt.pop("extra"); tt["_x"] = ex; tt["_rng"] = st
    out = export(f.name, __doc__, BOX, box0, ticks, "work/cap_%s.json" % name)
    out["world_seed"] = seed
    out["players_stream_state_start"] = rngs[0]
    for t, tt in zip(out["ticks"], ticks):
        ex = tt["_x"]
        t["bank_slot0_wood"] = int(ex["bank0"]["ret"])
        t["world_item_slots"] = {str(i): {k.replace("witem.", ""): v for k, v in ex["w%d" % i].items()} for i in range(4)}
        t["hit_tile"] = [dict(slot=k, **{f_: int(ex["ht%d.%s" % (k, f_)]["ret"]) for f_ in HT}) for k in SLOTS]
        t["hit_order"] = [int(ex["ord%d" % k]["ret"]) for k in range(6)]
        t["players_stream_state_after"] = tt["_rng"]
    json.dump(out, open("work/cap_%s.json" % name, "w"))
    return out


if __name__ == "__main__":
    want = sys.argv[1:]
    summ = {}
    for n, (it, tg) in SCN.items():
        if want and n not in want: continue
        o = run(n, it, tg)
        summ[n] = dict(world_seed=o["world_seed"], ticks=len(o["ticks"]))
        print(n, "ok", len(o["ticks"]))
    json.dump(summ, open("work/capture_summary.json", "w"), indent=1)
