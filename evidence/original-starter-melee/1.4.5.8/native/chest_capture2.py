#!/usr/bin/env python3
"""Round 2 (vanilla 1.4.5.8, same frame order and extras as chest_capture.py): Dresser (88) and Chests-2 (467)
placement and pickaxe, a locked Desert chest (467 style 13), and a save / reopen with prefixed items.
  dresser_place_mine        item 334 placed at mouse (2060,295) (bottom-middle), then mined from its top-left cell
  dresser_nonempty_pick     WorldGen.PlaceTile(2060, 295, 88) + Wood x3 inside, mined -> refused
  dresser_pick_dirt_below   empty dresser from PlaceTile, the dirt under its middle column mined -> refused
  chest467_place_mine       item 3884 (467 style 0) placed at A, mined from its top-right cell
  chest467_locked_desert    WorldGen.PlaceTile(2060, 295, 467, style 13) (locked Desert chest), empty, mined
  save_reopen               two chests placed (A then B -> 174, 175), Copper Shortsword Prefix(1) / Copper Axe Prefix(38) /
                            Wood x5 put into B, chest A mined (slot 174 freed), WorldFile.SaveWorld; a fresh process
                            loads the saved world and reads Main.chest 170-176 (x, y, items with prefix)
usage: chest_capture2.py [scenario ...] -> work/chest2_<scenario>.json, work/chest2_save_reopen_reload.json"""
import sys, json, shutil
import chest_capture as cc
from chest_capture import *
W2 = os.path.join(HERE, "work", "chest_world_saved.wld")


def place_raw_tile(typ, style, contents=()):
    def f(s):
        place_tile(s, A[0], A[1], typ, "place_raw", style)
        s.callm2("raw_index", "static", "FindChest", [("i32", A[0] - (1 if typ == 88 else 0)), ("i32", A[1] - 1)], ret="i32", static_type="Terraria.Chest")
        for slot, t, n in contents: put(s, cc.EXPECT[0], slot, t, n)
    return f


def prefixed_into(idx, slot, typ, prefix, tag):
    def f(s):
        put(s, idx, slot, typ, 1)
        chest_item_reg(s, idx, slot); s.callm2(tag, "reg", "Prefix", [("i32", prefix)], ret="bool")
    return f


SEL_PICK = [ph("select_pick", 1, {"Hotbar3"}), ph("idle", 3)]
SCN2 = {
    "dresser_place_mine": ([(0, 334, 1), (2, 3509, 1)], None, [ph("select", 1, {"Hotbar1"}), ph("idle", 3), ph("place_A", 12, {"MouseLeft"}),
        ph("select_pick", 1, {"Hotbar3"}), ph("idle", 3, (), (2059, 294)), PICK((2059, 294), 50), ph("collect", 30, (), (2059, 294))]),
    "dresser_nonempty_pick": ([(2, 3509, 1)], place_raw_tile(88, 0, [(0, 9, 3)]), SEL_PICK + [PICK((2059, 294), 50)]),
    "dresser_pick_dirt_below": ([(2, 3509, 1)], place_raw_tile(88, 0), SEL_PICK + [PICK((2060, 296), 50)]),
    "chest467_place_mine": ([(0, 3884, 1), (2, 3509, 1)], None, [ph("select", 1, {"Hotbar1"}), ph("idle", 3), ph("place_A", 12, {"MouseLeft"}),
        ph("select_pick", 1, {"Hotbar3"}), ph("idle", 3, (), (2061, 294)), PICK((2061, 294), 50), ph("collect", 30, (), (2061, 294))]),
    "chest467_locked_desert": ([(2, 3509, 1)], place_raw_tile(467, 13), SEL_PICK + [PICK((2060, 294), 50), ph("collect", 30)]),
}


def run_save_reopen():
    name = "save_reopen"
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), CW); os.chmod(CW, 0o644)
    for ext in (".bak", ".bak2"):
        if os.path.exists(CW + ext): os.remove(CW + ext)
    def pre2(s): clear_spot(s)
    f = Session([(0, 48, 2), (2, 3509, 1)], 2057, 296, CBOX, "chest2_" + name, chests=True, pre=pre2, world=CW)
    f.s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    for _ in range(10): f.tick("settle", extra=cextra)
    for label, n, keys, mouse, ui in [ph("select", 1, {"Hotbar1"}), ph("idle", 3), ph("place_A", 12, {"MouseLeft"}), ph("idle", 3, (), B),
                                      ph("place_B", 12, {"MouseLeft"}, B), ph("idle", 2, (), B)]:
        for _ in range(n): f.tick(label, keys, mouse, inventory_ui=ui, extra=cextra)
    # fixture contents for chest B (slot 175)
    prefixed_into(175, 0, 3507, 1, "pfx_sword")(f.s); prefixed_into(175, 1, 3506, 38, "pfx_axe")(f.s); put(f.s, 175, 2, 9, 5)
    chest_dump(f.s, "memB", 175, range(4))
    for label, n, keys, mouse, ui in [ph("select_pick", 1, {"Hotbar3"}), ph("idle", 3, (), (2061, 294)), PICK((2061, 294), 50), ph("collect", 30, (), (2061, 294))]:
        for _ in range(n): f.tick(label, keys, mouse, inventory_ui=ui, extra=cextra)
    save_world(f.s)
    box0, ticks = f.run(); r = dict(f.res)
    out = export(f.name, cc.__doc__, CBOX, box0, [dict(t, extra={}) for t in ticks], "work/chest2_%s.json" % name)
    for t, tt in zip(out["ticks"], ticks):
        ex = tt["extra"]; t["chest_at_A"] = ex["fa"]["ret"]; t["chest_at_B"] = ex["fb"]["ret"]; t["first_free_chest"] = ex["free"]["ret"]
    out["prefix_calls"] = {k: r[k]["ret"] for k in ("pfx_sword", "pfx_axe")}
    out["chest_B_in_memory"] = parse_chest(f.res, "memB")
    json.dump(out, open("work/chest2_%s.json" % name, "w"))
    shutil.copyfile(CW, W2)
    # fresh process: load the saved world
    s = CStream(); host_base(s, W2)
    s.gets("wfail", "Terraria.WorldGen", "loadFailed", "bool")
    s.callm2("fa", "static", "FindChest", [("i32", A[0]), ("i32", A[1] - 1)], ret="i32", static_type="Terraria.Chest")
    s.callm2("fb", "static", "FindChest", [("i32", B[0]), ("i32", B[1] - 1)], ret="i32", static_type="Terraria.Chest")
    s.callm2("free", "static", "FindEmptyChest", [("i32", 1), ("i32", 1), ("i32", 21), ("i32", 0), ("i32", 1), ("i32", 0)], ret="i32", static_type="Terraria.Chest")
    res, _ = run_named("chest2_reload", s); rr = dict(res)
    fb = rr["fb"]["ret"]
    rel = dict(loadFailed=rr["wfail"], chest_at_A=rr["fa"]["ret"], chest_at_B=fb, first_free=rr["free"]["ret"])
    s = CStream(); host_base(s, W2); chest_dump(s, "reB", fb, range(4))
    res, _ = run_named("chest2_reload_dump", s)
    rel["chest_B_reloaded"] = parse_chest(res, "reB")
    json.dump(dict(saved_world=os.path.basename(W2), before_save=dict(chest_at_A=out["ticks"][-1]["chest_at_A"], chest_at_B=out["ticks"][-1]["chest_at_B"],
                   first_free=out["ticks"][-1]["first_free_chest"], chest_B=out["chest_B_in_memory"], prefix_calls=out["prefix_calls"]), reloaded=rel),
              open("work/chest2_save_reopen_reload.json", "w"), indent=1)
    print("== save_reopen  before save:", out["ticks"][-1]["chest_at_A"], out["ticks"][-1]["chest_at_B"], out["ticks"][-1]["first_free_chest"], out["chest_B_in_memory"]["items"], out["prefix_calls"])
    print("   reloaded:", rel)


if __name__ == "__main__":
    cc.EXPECT[0] = probe_index()
    want = sys.argv[1:]
    for n, (inv, pre, phs) in SCN2.items():
        if want and n not in want: continue
        res = scenario(n, inv, pre, phs)
        os.replace("work/chest_%s.json" % n, "work/chest2_%s.json" % n)
        print("==", n)
        for e in res["events"]:
            if e["phase"] != "settle" or e["t"] <= 1:
                print("  t%-3d %-12s A=%-4s free=%-4s items=%s hits=%s draws=%d changed=%s" % (e["t"], e["phase"], e["chest_A"], e["first_free"], e["items"], e["hits"], e["draws"], list(e["changed"].items())[:4]))
    if not want or "save_reopen" in want: run_save_reopen()
