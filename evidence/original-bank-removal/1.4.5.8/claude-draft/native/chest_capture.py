#!/usr/bin/env python3
"""World chests (tile 21): pickaxe and support behaviour, and the Main.chest index a placed chest gets.
Vanilla 1.4.5.8 native Player.Update frames on a private world copy work/chest_world.wld (copy of seed42_small.wld),
player at x 2057 / floor 296; the spot x 2051-2064 / y 289-295 is cleared to air and row 296 set to dirt first.
Chests created by native placement (item 48 Chest, PlaceThing) or by WorldGen.PlaceTile(x, y, 21, mute, forced, -1, style)
(-> PlaceChest -> Chest.CreateChest); contents put through vanilla netDefaults.
Per frame extra: Chest.FindChest at both spots, Chest.FindEmptyChest(1, 1, 21, 0, 1, 0) (first free Main.chest index),
HitTile entries, world items with position / velocity bits.
usage: chest_capture.py [scenario ...]  -> work/chest_<scenario>.json, work/chest_summary.json"""
import sys, json, shutil
from capture import *
CW = os.path.join(HERE, "work", "chest_world.wld")
A, B = (2060, 295), (2053, 295)           # mouse cells (bottom-left of the 2x2 chest)
CBOX = (2050, 289, 2065, 297)


def clear_spot(s):
    for x in range(2051, 2065):
        for y in range(289, 296): s.tile(dict(x=x, y=y, type=0, active=False))
        s.tile(dict(x=x, y=296, type=0)); s.tile(dict(x=x, y=297, type=0))


def cextra(s, p):
    s.callm2(p + "fa", "static", "FindChest", [("i32", A[0]), ("i32", A[1] - 1)], ret="i32", static_type="Terraria.Chest")
    s.callm2(p + "fb", "static", "FindChest", [("i32", B[0]), ("i32", B[1] - 1)], ret="i32", static_type="Terraria.Chest")
    s.callm2(p + "free", "static", "FindEmptyChest", [("i32", 1), ("i32", 1), ("i32", 21), ("i32", 0), ("i32", 1), ("i32", 0)], ret="i32", static_type="Terraria.Chest")
    s.defsnap([("witem", n, k) for n, k in WF])
    for i in range(3): s.snapi(p + "w%d" % i, i)
    for k in SLOTS:
        for f in HT:
            player_reg(s); regf(s, "hitTile"); regf(s, "data"); regidx(s, k); regf(s, f)
            s.callm2(p + "ht%d.%s" % (k, f), "reg", "ToString", [], ret="str")
    for k in range(4):
        player_reg(s); regf(s, "hitTile"); regf(s, "order"); regidx(s, k); s.callm2(p + "ord%d" % k, "reg", "ToString", [], ret="str")


def place_raw(style, contents=()):
    """WorldGen.PlaceTile at A with the given chest style; contents go to the chest PlaceTile creates (index read back)"""
    def f(s):
        place_tile(s, A[0], A[1], 21, "place_raw", style)
        s.callm2("raw_index", "static", "FindChest", [("i32", A[0]), ("i32", A[1] - 1)], ret="i32", static_type="Terraria.Chest")
        for slot, typ, n in contents: put(s, EXPECT_INDEX, slot, typ, n)
    return f
EXPECT_INDEX = None


def scenario(name, inv, pre, phases):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), CW); os.chmod(CW, 0o644)
    def pre2(s):
        clear_spot(s)
        if pre: pre(s)
    f = Session(inv, 2057, 296, CBOX, "chest_" + name, chests=True, pre=pre2, world=CW)
    for _ in range(10): f.tick("settle", extra=cextra)
    for label, n, keys, mouse in phases:
        for _ in range(n): f.tick(label, keys, mouse, extra=cextra)
    box0, ticks = f.run(); r = dict(f.res)
    out = export(f.name, __doc__, CBOX, box0, [dict(t, extra={}) for t in ticks], "work/chest_%s.json" % name)
    for t, tt in zip(out["ticks"], ticks):
        ex = tt["extra"]
        t["chest_at_A"] = ex["fa"]["ret"]; t["chest_at_B"] = ex["fb"]["ret"]; t["first_free_chest"] = ex["free"]["ret"]
        t["world_item_slots"] = {str(i): {k.replace("witem.", ""): v for k, v in ex["w%d" % i].items()} for i in range(3)}
        t["hit_tile"] = [dict(slot=k, **{f_: int(ex["ht%d.%s" % (k, f_)]["ret"]) for f_ in HT}) for k in SLOTS]
        t["hit_order"] = [int(ex["ord%d" % k]["ret"]) for k in range(4)]
    out["raw_index"] = r.get("raw_index", {}).get("ret") if "raw_index" in r else None
    json.dump(out, open("work/chest_%s.json" % name, "w"))
    ev, prev = [], None
    for t in out["ticks"]:
        hits = [(h["X"], h["Y"], h["damage"]) for h in t["hit_tile"] if h["type"]]
        key = (t["chest_at_A"], t["chest_at_B"], t["first_free_chest"], tuple(map(tuple, t["world_items_after_players"])), tuple(hits),
               tuple(sorted(t["tiles_changed"])))
        if key != prev:
            ev.append(dict(t=t["t"], phase=t["phase"], chest_A=t["chest_at_A"], chest_B=t["chest_at_B"], first_free=t["first_free_chest"],
                           items=t["world_items_after_players"], hits=hits, draws=t["rng_draws_players_stage"],
                           changed={k: v for k, v in t["tiles_changed"].items()}, inventory=[x[:3] for x in t["inventory"]]))
        prev = key
    return dict(raw_index=out["raw_index"], events=ev)


PICK = lambda target, n=60: ("pick", n, {"MouseLeft"}, target)
SCN = {
    # native placement: two chests, mine the first (empty), place again -> which index?
    "place_two_mine_first_place_again": ([(0, 48, 3), (2, 3509, 1)], None, [
        ("select_chest", 1, {"Hotbar1"}, A), ("idle", 3, (), A), ("place_A", 12, {"MouseLeft"}, A), ("idle", 3, (), B),
        ("place_B", 12, {"MouseLeft"}, B), ("select_pick", 1, {"Hotbar3"}, A), ("idle", 3, (), (2061, 294)),
        PICK((2061, 294), 50), ("collect", 30, (), (2061, 294)), ("select_chest", 1, {"Hotbar1"}, A), ("idle", 3, (), A),
        ("place_A_again", 12, {"MouseLeft"}, A), ("idle", 5, (), A)]),
    "empty_chest_pick": ([(2, 3509, 1)], place_raw(0), [("select_pick", 1, {"Hotbar3"}, A), ("idle", 3, (), A), PICK((2060, 294)), ("collect", 30, (), A)]),
    "nonempty_chest_pick": ([(2, 3509, 1)], place_raw(0, [(0, 9, 3)]), [("select_pick", 1, {"Hotbar3"}, A), ("idle", 3, (), A), PICK((2060, 294))]),
    "locked_gold_empty_pick": ([(2, 3509, 1)], place_raw(2), [("select_pick", 1, {"Hotbar3"}, A), ("idle", 3, (), A), PICK((2060, 294)), ("collect", 30, (), A)]),
    "locked_gold_nonempty_pick": ([(2, 3509, 1)], place_raw(2, [(0, 9, 3)]), [("select_pick", 1, {"Hotbar3"}, A), ("idle", 3, (), A), PICK((2060, 294))]),
    "empty_chest_pick_dirt_below": ([(2, 3509, 1)], place_raw(0), [("select_pick", 1, {"Hotbar3"}, A), ("idle", 3, (), A), PICK((2060, 296))]),
    "nonempty_chest_pick_dirt_below": ([(2, 3509, 1)], place_raw(0, [(0, 9, 3)]), [("select_pick", 1, {"Hotbar3"}, A), ("idle", 3, (), A), PICK((2061, 296))]),
}


def probe_index():
    """the index WorldGen.PlaceTile's chest gets on this world copy (needed to put the contents)"""
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), CW); os.chmod(CW, 0o644)
    s = CStream(); setup_native(s, [], 2057, 296, CW); clear_spot(s)
    s.callm2("free", "static", "FindEmptyChest", [("i32", 1), ("i32", 1), ("i32", 21), ("i32", 0), ("i32", 1), ("i32", 0)], ret="i32", static_type="Terraria.Chest")
    res, _ = run_named("chest_probe_index", s)
    return dict(res)["free"]["ret"]


if __name__ == "__main__":
    EXPECT_INDEX = probe_index(); print("first free Main.chest index on the copy:", EXPECT_INDEX)
    want = sys.argv[1:]; summ = dict(first_free_index_before=EXPECT_INDEX)
    for n, (inv, pre, ph) in SCN.items():
        if want and n not in want: continue
        summ[n] = scenario(n, inv, pre, ph)
        print("==", n, "raw index", summ[n]["raw_index"])
        for e in summ[n]["events"]:
            if e["phase"] != "settle" or e["t"] <= 1:
                print("  t%-3d %-16s A=%-4s B=%-4s free=%-4s items=%s hits=%s draws=%d changed=%s" % (e["t"], e["phase"], e["chest_A"], e["chest_B"], e["first_free"], e["items"], e["hits"], e["draws"], list(e["changed"].items())[:4]))
    json.dump(summ, open("work/chest_summary.json", "w"), indent=1)
