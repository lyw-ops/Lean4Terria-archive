#!/usr/bin/env python3
"""World chests (tile 21) on vanilla 1.4.5.8: placement (item 48 through PlaceThing / TileObject / Chest.AfterPlacement_Hook),
the Main.chest runtime index, Copper Pickaxe hits, removal of empty / locked chests, refusal of non-empty chests,
support protection, and closing an open chest that is destroyed.
Native Player.Update frames on a private copy work/chest_world.wld of source/seed42_small.wld; player at x 2057 / floor 296;
the spot x 2051-2064 / y 289-295 is cleared to air and rows 296-297 set to dirt before the first frame (fixture variants
replace the tile under the chest's left column). Chests not placed by the player come from
WorldGen.PlaceTile(x, y, 21, mute, forced, -1, style) (-> PlaceChest -> Chest.CreateChest); contents through netDefaults.
Per frame extra: Chest.FindChest at both spots, Chest.FindEmptyChest(1, 1, 21, 0, 1, 0) (first free runtime index),
player.chest, the records at the first free index's neighbourhood (slots 0-2 of chests 174/175), HitTile entries + order,
world items with position / velocity bits, and the full UpdatePlayers stream state.
usage: chest_capture.py [scenario ...]  -> work/chest_<scenario>.json, work/chest_summary.json"""
import sys, json, shutil
from capture import *
CW = os.path.join(HERE, "work", "chest_world.wld")
A, B = (2060, 295), (2053, 295)           # mouse cells (bottom-left of the 2x2 chest)
CBOX = (2050, 289, 2065, 297)
WATCH = (174, 175)


def clear_spot(s, support=None):
    for x in range(2051, 2065):
        for y in range(289, 296): s.tile(dict(x=x, y=y, type=0, active=False))
        s.tile(dict(x=x, y=296, type=0)); s.tile(dict(x=x, y=297, type=0))
    if support == "empty": s.tile(dict(x=A[0], y=296, type=0, active=False))
    elif support: s.tile(dict(dict(x=A[0], y=296), **support))


def chest_slot(s, idx, k, f, tag):
    sf2reg(s, "Terraria.Main", "chest"); regidx(s, idx); s.callm2("_n", "reg", "ToString", [], ret="str")   # placeholder keeps plan simple
    chest_item_reg(s, idx, k); regf(s, f); s.callm2(tag, "reg", "ToString", [], ret="str")


def cextra(s, p):
    s.callm2(p + "fa", "static", "FindChest", [("i32", A[0]), ("i32", A[1] - 1)], ret="i32", static_type="Terraria.Chest")
    s.callm2(p + "fb", "static", "FindChest", [("i32", B[0]), ("i32", B[1] - 1)], ret="i32", static_type="Terraria.Chest")
    s.callm2(p + "free", "static", "FindEmptyChest", [("i32", 1), ("i32", 1), ("i32", 21), ("i32", 0), ("i32", 1), ("i32", 0)], ret="i32", static_type="Terraria.Chest")
    s.getf(p + "pchest", "player", "chest", "i32")
    s.defsnap([("witem", n, k) for n, k in WF])
    for i in range(3): s.snapi(p + "w%d" % i, i)
    for k in SLOTS:
        for f in HT:
            player_reg(s); regf(s, "hitTile"); regf(s, "data"); regidx(s, k); regf(s, f)
            s.callm2(p + "ht%d.%s" % (k, f), "reg", "ToString", [], ret="str")
    for k in range(6):
        player_reg(s); regf(s, "hitTile"); regf(s, "order"); regidx(s, k); s.callm2(p + "ord%d" % k, "reg", "ToString", [], ret="str")


def place_raw(style, contents=(), index_holder=None):
    def f(s):
        place_tile(s, A[0], A[1], 21, "place_raw", style)
        for slot, typ, n in contents: put(s, EXPECT[0], slot, typ, n)
    return f
EXPECT = [None]


def scenario(name, inv, pre, phases, support=None):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), CW); os.chmod(CW, 0o644)
    def pre2(s):
        clear_spot(s, support)
        if pre: pre(s)
    f = Session(inv, 2057, 296, CBOX, "chest_" + name, chests=True, pre=pre2, world=CW)
    f.s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    for _ in range(10): f.tick("settle", extra=cextra)
    for label, n, keys, mouse, ui in phases:
        for _ in range(n): f.tick(label, keys, mouse, inventory_ui=ui, extra=cextra)
    box0, ticks = f.run(); r = dict(f.res)
    rngs = collect_rng(f.res)
    for tt, st in zip(ticks, rngs[1:]): tt["_rng"] = st
    out = export(f.name, __doc__, CBOX, box0, [dict(t, extra={}) for t in ticks], "work/chest_%s.json" % name)
    out["world_seed"] = r["seed"]["ret"]; out["players_stream_state_start"] = rngs[0]; out["support_variant"] = support
    for t, tt in zip(out["ticks"], ticks):
        ex = tt["extra"]
        t["chest_at_A"] = ex["fa"]["ret"]; t["chest_at_B"] = ex["fb"]["ret"]; t["first_free_chest"] = ex["free"]["ret"]
        t["player_chest"] = ex["pchest"]
        t["world_item_slots"] = {str(i): {k.replace("witem.", ""): v for k, v in ex["w%d" % i].items()} for i in range(3)}
        t["hit_tile"] = [dict(slot=k, **{f_: int(ex["ht%d.%s" % (k, f_)]["ret"]) for f_ in HT}) for k in SLOTS]
        t["hit_order"] = [int(ex["ord%d" % k]["ret"]) for k in range(6)]
        t["players_stream_state_after"] = tt["_rng"]
    json.dump(out, open("work/chest_%s.json" % name, "w"))
    ev, prev = [], None
    for t in out["ticks"]:
        hits = [(h["X"], h["Y"], h["damage"]) for h in t["hit_tile"] if h["type"]]
        key = (t["chest_at_A"], t["chest_at_B"], t["first_free_chest"], t["player_chest"], tuple(map(tuple, t["world_items_after_players"])),
               tuple(hits), tuple(sorted(t["tiles_changed"])))
        if key != prev:
            ev.append(dict(t=t["t"], phase=t["phase"], chest_A=t["chest_at_A"], chest_B=t["chest_at_B"], first_free=t["first_free_chest"],
                           player_chest=t["player_chest"], items=t["world_items_after_players"], hits=hits, draws=t["rng_draws_players_stage"],
                           changed=t["tiles_changed"], inventory=[x[:3] for x in t["inventory"]]))
        prev = key
    return dict(events=ev)


def ph(label, n, keys=(), mouse=A, ui=False): return (label, n, set(keys), mouse, ui)
PICK = lambda target, n=60: ph("pick", n, {"MouseLeft"}, target)
SEL_PICK = [ph("select_pick", 1, {"Hotbar3"}), ph("idle", 3)]
SCN = {
    "place_two_mine_first_place_again": ([(0, 48, 3), (2, 3509, 1)], None, [
        ph("select_chest", 1, {"Hotbar1"}), ph("idle", 3), ph("place_A", 12, {"MouseLeft"}), ph("idle", 3, (), B),
        ph("place_B", 12, {"MouseLeft"}, B), ph("select_pick", 1, {"Hotbar3"}), ph("idle", 3, (), (2061, 294)),
        PICK((2061, 294), 50), ph("collect", 30, (), (2061, 294)), ph("select_chest", 1, {"Hotbar1"}), ph("idle", 3),
        ph("place_A_again", 12, {"MouseLeft"}), ph("idle", 5)], None),
    "empty_chest_pick": ([(2, 3509, 1)], place_raw(0), SEL_PICK + [PICK((2060, 294)), ph("collect", 30)], None),
    "nonempty_chest_pick": ([(2, 3509, 1)], place_raw(0, [(0, 9, 3)]), SEL_PICK + [PICK((2060, 294))], None),
    "locked_gold_empty_pick": ([(2, 3509, 1)], place_raw(2), SEL_PICK + [PICK((2060, 294)), ph("collect", 30)], None),
    "locked_gold_nonempty_pick": ([(2, 3509, 1)], place_raw(2, [(0, 9, 3)]), SEL_PICK + [PICK((2060, 294))], None),
    "empty_chest_pick_dirt_below": ([(2, 3509, 1)], place_raw(0), SEL_PICK + [PICK((2060, 296))], None),
    "nonempty_chest_pick_dirt_below": ([(2, 3509, 1)], place_raw(0, [(0, 9, 3)]), SEL_PICK + [PICK((2061, 296))], None),
    # open the (empty) chest by right-click, then mine it with the inventory still open: DestroyChest closes player.chest
    "open_then_mine": ([(2, 3509, 1)], place_raw(0), [ph("hover", 1), ph("rclick", 1, {"MouseRight"}), ph("open", 4, (), A, True),
        ph("select_pick", 1, {"Hotbar3"}, A, True), ph("idle", 3, (), (2061, 295), True), ph("pick", 60, {"MouseLeft"}, (2061, 295), True)], None),
}
SUPPORTS = {"dirt": dict(type=0), "empty": "empty", "half": dict(type=0, halfBrick=True), "slope1": dict(type=0, slope=1),
            "slope3": dict(type=0, slope=3), "actuated": dict(type=0, inActive=True), "platform": dict(type=19, frameX=0, frameY=0),
            "workbench": dict(type=18, frameX=0, frameY=0)}
for k, v in SUPPORTS.items():
    SCN["place_on_" + k] = ([(0, 48, 1)], None, [ph("select_chest", 1, {"Hotbar1"}), ph("idle", 3), ph("place_A", 12, {"MouseLeft"}), ph("idle", 3)], v)


def probe_index():
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), CW); os.chmod(CW, 0o644)
    s = CStream(); setup_native(s, [], 2057, 296, CW); clear_spot(s)
    s.callm2("free", "static", "FindEmptyChest", [("i32", 1), ("i32", 1), ("i32", 21), ("i32", 0), ("i32", 1), ("i32", 0)], ret="i32", static_type="Terraria.Chest")
    res, _ = run_named("chest_probe_index", s)
    return dict(res)["free"]["ret"]


if __name__ == "__main__":
    EXPECT[0] = probe_index(); print("first free Main.chest index on the copy:", EXPECT[0])
    want = sys.argv[1:]; summ = dict(first_free_index_before=EXPECT[0])
    for n, (inv, pre, phs, sup) in SCN.items():
        if want and n not in want: continue
        summ[n] = scenario(n, inv, pre, phs, sup)
        print("==", n)
        for e in summ[n]["events"]:
            if e["phase"] != "settle" or e["t"] <= 1:
                print("  t%-3d %-14s A=%-4s B=%-4s free=%-4s open=%-4s items=%s hits=%s draws=%d changed=%s" % (e["t"], e["phase"], e["chest_A"], e["chest_B"], e["first_free"], e["player_chest"], e["items"], e["hits"], e["draws"], list(e["changed"].items())[:3]))
    json.dump(summ, open("work/chest_summary.json", "w"), indent=1)
