#!/usr/bin/env python3
"""Wall hammering with the Wooden Hammer (item 2746: hammer 35 -> 52 damage per hit), vanilla 1.4.5.8 native
Player.Update frames (ItemCheck_UseMiningTools -> ActuallyUseMiningTool -> TryFindingWallToHammer -> TryHittingWall ->
CanPlayerSmashWall -> PickWall -> HitTile -> KillWall -> KillWall_DropItems -> SquareWallFrame). Same fixture and frame
order as wall_place.py; per frame additionally HitTile slots (0-5, 494-500) + order[0..5] and world items 0-3 with
position / velocity bits.
usage: wall_hammer.py [scenario ...] -> work/hammer_<scenario>.json"""
import sys, json, shutil
import wall_place as wp
from wall_place import *
from voidlib import WF

def hextra(s, p):
    wextra(s, p)
    s.defsnap([("witem", n, k) for n, k in WF])
    for i in range(4): s.snapi(p + "w%d" % i, i)
    for k in SLOTS:
        for f in HT:
            player_reg(s); regf(s, "hitTile"); regf(s, "data"); regidx(s, k); regf(s, f)
            s.callm2(p + "ht%d.%s" % (k, f), "reg", "ToString", [], ret="str")
    for k in range(6):
        player_reg(s); regf(s, "hitTile"); regf(s, "order"); regidx(s, k); s.callm2(p + "ord%d" % k, "reg", "ToString", [], ret="str")

HAM = [(0, 2746, 1)]
HIT = lambda target, n=40: ph("hammer", n, {"MouseLeft"}, target)
SEL = [ph("select", 1, {"Hotbar1"}), ph("idle", 3)]
WOODRECT = rect(2058, 290, 2062, 294, WOOD)
SCN = {
    "house_wall_middle": (HAM, WOODRECT, [], SEL + [HIT((2060, 292), 40)]),
    "natural_interior": (HAM, rect(2056, 288, 2062, 294, DIRTW), [], SEL + [HIT((2060, 291), 40)]),
    "natural_edge": (HAM, rect(2058, 290, 2062, 294, DIRTW), [], SEL + [HIT((2058, 292), 40)]),
    "natural_redirect_even": (HAM, rect(2058, 290, 2062, 294, DIRTW), [], SEL + [HIT((2059, 292), 40)]),
    "natural_redirect_odd": (HAM, rect(2058, 290, 2062, 294, DIRTW), [], SEL + [HIT((2061, 292), 40)]),
    "alternate_cells": (HAM, WOODRECT, [], SEL + [ph("hammer", 12, {"MouseLeft"}, (2059, 291)), ph("hammer", 12, {"MouseLeft"}, (2061, 293)),
                                                  ph("hammer", 12, {"MouseLeft"}, (2059, 291)), ph("hammer", 12, {"MouseLeft"}, (2061, 293)), ph("idle", 70)]),
    "behind_block": (HAM, WOODRECT, [(2060, 292, 0)], SEL + [HIT((2060, 292), 40)]),
    "junction_stone": (HAM, rect(2058, 291, 2059, 295, STONEW) + rect(2060, 291, 2061, 295, WOOD), [], SEL + [HIT((2060, 293), 30)]),
    "out_of_range": (HAM, rect(2063, 289, 2065, 295, WOOD), [], SEL + [HIT((2064, 289), 30)]),
    "dungeon_wall": (HAM, rect(2058, 290, 2062, 294, 7), [], SEL + [HIT((2058, 292), 40)]),
}


def scenario(name, inv, walls, tiles, phases):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), WW); os.chmod(WW, 0o644)
    f = Session(inv, 2057, 296, BOXW, "hammer_" + name, chests=True, pre=wall_fixture(walls, tiles), world=WW)
    f.s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    for _ in range(10): f.tick("settle", extra=hextra)
    for label, n, keys, mouse, ui in phases:
        for _ in range(n): f.tick(label, keys, mouse, inventory_ui=ui, extra=hextra)
    box0, ticks = f.run(); r = dict(f.res)
    rngs = collect_rng(f.res)
    out = dict(scenario=name, source="vanilla 1.4.5.8 TerrariaServer.exe, native Player.Update", doc=__doc__, box=list(BOXW),
               world_seed=r["seed"]["ret"], players_stream_state_start=rngs[0], inventory_setup=inv, ticks=[])
    def cells(raw):
        return [[x, y, c["type"] if c["active"] else -1, c["wall"], c["wallFrameX"], c["wallFrameY"], c["wallFrameNumber"], c["frameX"], c["frameY"],
                 int(c["half"]), c["slope"], int(c["inActive"])] for (x, y), c in sorted(cells2(raw, *BOXW).items())]
    for i, (t, st) in enumerate(zip(ticks, rngs[1:])):
        ex = t["extra"]
        out["ticks"].append(dict(t=i + 1, phase=t["phase"], keys=t["keys"], mouse_tile=t["mouse_tile"], selected=t["selectedItem"],
                                 pos_bits=t["player"]["position_bits"], itemAnimation=t["player"]["itemAnimation"], itemTime=ex["itemTime"],
                                 inventory=[list(x[:3]) for x in t["inv"]], mouse=list(t["mouse"]),
                                 items=[(d["slot"], d["type"], d["stack"]) for d in t["items_after_players"]],
                                 world_item_slots={str(k): {kk.replace("witem.", ""): v for kk, v in ex["w%d" % k].items()} for k in range(4)},
                                 hits=[dict(slot=k, **{f_: int(ex["ht%d.%s" % (k, f_)]["ret"]) for f_ in HT}) for k in SLOTS],
                                 hit_order=[int(ex["ord%d" % k]["ret"]) for k in range(6)],
                                 rng_draws=t["rng_draws_players_stage"], rng_after=st, cells=cells(ex["box"])))
    json.dump(out, open("work/hammer_%s.json" % name, "w"))
    return out


if __name__ == "__main__":
    want = sys.argv[1:]
    for n, (inv, walls, tiles, phases) in SCN.items():
        if want and n not in want: continue
        o = scenario(n, inv, walls, tiles, phases)
        print("==", n)
        prev = None
        for t in o["ticks"]:
            walls_ = {(c[0], c[1]): (c[2], c[3]) for c in t["cells"] if c[3] or c[2] >= 0}
            hits = [(h["X"], h["Y"], h["damage"], h["type"]) for h in t["hits"] if h["type"]]
            key = (tuple(sorted(walls_.items())), tuple(hits), tuple(map(tuple, t["items"])))
            if prev is not None and key != prev:
                pw = dict(prev[0]); ch = {k: [pw.get(k), v] for k, v in walls_.items() if pw.get(k) != v}
                ch.update({k: [pw[k], None] for k in pw if k not in walls_})
                print("  t%-3d %-7s mouse=%s anim=%d time=%d draws=%d hits=%s items=%s %s" % (t["t"], t["phase"], t["mouse_tile"], t["itemAnimation"], t["itemTime"], t["rng_draws"], hits, t["items"], ch))
            prev = key
