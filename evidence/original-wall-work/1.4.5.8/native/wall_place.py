#!/usr/bin/env python3
"""Wall placement with Wood Wall (item 93 -> wall 4), vanilla 1.4.5.8 native Player.Update frames
(ItemCheck -> PlaceThing -> PlaceThing_Walls -> [TryReplacingWalls] -> WorldGen.PlaceWall -> SquareWallFrame ->
Framing.WallFrame; PlaceThing_Walls_FillEmptySpace). Private world copy work/wall_world.wld (copy of seed42_small.wld);
player at x 2057 / floor 296. Before the first frame the spot x 2050-2065 / y 285-295 is cleared to air with no walls,
rows 296-297 are dirt blocks, then the scenario's walls are written (op 63) and every cell of the box is wall-framed
with Framing.WallFrame(x, y, resetFrame: true) from a seeded Main.rand (UnifiedRandom(7)), so the starting frames are
vanilla frames. Framing.Initialize is run first (the dedicated server does not).
Per frame extra: the box with wall type / wallFrameX / wallFrameY / wallFrameNumber / tile type, the inventory, the
mouse item, itemAnimation / itemTime, the UpdatePlayers stream state.
usage: wall_place.py [scenario ...] -> work/place_<scenario>.json"""
import sys, json, shutil
from capture import *
WW = os.path.join(HERE, "work", "wall_world.wld")
BOXW = (2050, 285, 2065, 297)
WOOD, DIRTW, STONEW = 4, 2, 1


def wall_fixture(walls, tiles=()):
    def pre(s):
        for x in range(2050, 2066):
            for y in range(285, 296): s.tile(dict(x=x, y=y, type=0, active=False))
            s.tile(dict(x=x, y=296, type=0)); s.tile(dict(x=x, y=297, type=0))
        for (x, y, t) in tiles: s.tile(dict(x=x, y=y, type=t))
        for x in range(2049, 2067):
            for y in range(284, 299): s.setwall(x, y, 0)
        for (x, y, w) in walls: s.setwall(x, y, w)
        s.callstatic("Terraria.Framing", "Initialize")
        s.seed(7)
        for x in range(BOXW[0], BOXW[2] + 1):
            for y in range(BOXW[1], BOXW[3] + 1):
                s.callm2("_wf", "static", "WallFrame", [("i32", x), ("i32", y), ("bool", True)], static_type="Terraria.Framing")
    return pre


def wextra(s, p):
    s.dump2(p + "box", *BOXW)
    s.getf(p + "itemTime", "player", "itemTime", "i32")


def rect(x0, y0, x1, y1, w, hole=()):
    return [(x, y, w) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1) if (x, y) not in hole]


def ph(label, n, keys=(), mouse=None, ui=False): return (label, n, set(keys), mouse, ui)
HOLD = lambda target, n=20: ph("place", n, {"MouseLeft"}, target)
SEL = [ph("select", 1, {"Hotbar1"}), ph("idle", 3)]
SCN = {
    "air_no_support": ([(0, 93, 50)], [], SEL + [HOLD((2061, 290))]),
    "beside_block": ([(0, 93, 50)], [], SEL + [HOLD((2060, 295))]),
    "row_hold": ([(0, 93, 50)], [], SEL + [ph("place", 4, {"MouseLeft"}, (2054 + k, 295)) for k in range(9)] +
                 [ph("place", 4, {"MouseLeft"}, (2062, 294 - k)) for k in range(4)]),
    "dirt_hole_and_replace": ([(0, 93, 50)], rect(2058, 290, 2062, 294, DIRTW, hole={(2060, 292)}),
                              SEL + [HOLD((2061, 290), 12), HOLD((2060, 292), 12), HOLD((2061, 292), 12), HOLD((2058, 290), 12)]),
    "junction_stone": ([(0, 93, 50)], rect(2058, 291, 2059, 295, STONEW), SEL + [HOLD((2060, 293), 10), HOLD((2061, 293), 10), HOLD((2060, 292), 10)]),
    "behind_block": ([(0, 93, 50)], [], SEL + [HOLD((2060, 296), 12)]),
    "out_of_range": ([(0, 93, 50)], rect(2063, 290, 2065, 295, WOOD), SEL + [HOLD((2064, 289), 12)]),
    "fill_empty_space": ([(0, 93, 50)], [(2060, 291, WOOD), (2059, 292, WOOD), (2061, 292, WOOD), (2059, 293, WOOD)],
                         SEL + [HOLD((2060, 293), 12)]),
    "fill_last_item": ([(0, 93, 1)], [(2060, 291, WOOD), (2059, 292, WOOD), (2061, 292, WOOD), (2059, 293, WOOD)],
                       SEL + [HOLD((2060, 293), 12)]),
    "same_wall_noop": ([(0, 93, 50)], rect(2059, 293, 2061, 295, WOOD), SEL + [HOLD((2060, 294), 12)]),
}
# cursor: the wall stack on Main.mouseItem with the inventory open (Session.mouse_item); slot 0 empty
CURSOR = ("cursor_place", [], [], [ph("open", 1, {"Inventory"}), ph("idle", 4, (), None, True), ph("place", 16, {"MouseLeft"}, (2060, 295), True)])


def scenario(name, inv, walls, phases, mouse_item=None):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), WW); os.chmod(WW, 0o644)
    f = Session(inv, 2057, 296, BOXW, "place_" + name, chests=True, pre=wall_fixture(walls), world=WW, mouse_item=mouse_item)
    f.s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    for _ in range(10): f.tick("settle", extra=wextra)
    for label, n, keys, mouse, ui in phases:
        for _ in range(n): f.tick(label, keys, mouse, inventory_ui=ui, extra=wextra)
    box0, ticks = f.run(); r = dict(f.res)
    rngs = collect_rng(f.res)
    out = dict(scenario=name, source="vanilla 1.4.5.8 TerrariaServer.exe, native Player.Update", doc=__doc__, box=list(BOXW),
               world_seed=r["seed"]["ret"], players_stream_state_start=rngs[0], inventory_setup=inv, mouse_setup=mouse_item, ticks=[])
    def cells(raw):
        return [[x, y, c["type"] if c["active"] else -1, c["wall"], c["wallFrameX"], c["wallFrameY"], c["wallFrameNumber"], c["frameX"], c["frameY"],
                 int(c["half"]), c["slope"], int(c["inActive"])] for (x, y), c in sorted(cells2(raw, *BOXW).items())]
    for i, (t, st) in enumerate(zip(ticks, rngs[1:])):
        ex = t["extra"]
        out["ticks"].append(dict(t=i + 1, phase=t["phase"], keys=t["keys"], mouse_tile=t["mouse_tile"], selected=t["selectedItem"],
                                 pos_bits=t["player"]["position_bits"], itemAnimation=t["player"]["itemAnimation"], itemTime=ex["itemTime"],
                                 inventory=[list(x[:3]) for x in t["inv"]], mouse=list(t["mouse"]), mouse_after_draw=list(t["mouse_after_draw"]),
                                 playerInventory=t["player"]["Main.playerInventory"], items=[(d["slot"], d["type"], d["stack"]) for d in t["items_after_players"]],
                                 rng_draws=t["rng_draws_players_stage"], rng_after=st, cells=cells(ex["box"])))
    json.dump(out, open("work/place_%s.json" % name, "w"))
    return out


def summary(o):
    prev = None; ev = []
    for t in o["ticks"]:
        walls = {(c[0], c[1]): (c[3], c[4], c[5], c[6]) for c in t["cells"] if c[3]}
        key = (tuple(sorted(walls.items())), tuple(map(tuple, t["inventory"])), tuple(t["mouse"]))
        if key != prev:
            pw = {} if prev is None else dict(prev[0])
            ch = {k: [pw.get(k), v] for k, v in walls.items() if pw.get(k) != v}
            ch.update({k: [pw[k], None] for k in pw if k not in walls})
            ev.append((t["t"], t["phase"], t["mouse_tile"], t["itemAnimation"], t["itemTime"], t["rng_draws"], t["inventory"][:1], t["mouse"], ch if prev else "start %d walls" % len(walls)))
        prev = key
    return ev


if __name__ == "__main__":
    want = sys.argv[1:]
    todo = dict(SCN); todo[CURSOR[0]] = (CURSOR[1], CURSOR[2], CURSOR[3])
    for n, (inv, walls, phases) in todo.items():
        if want and n not in want: continue
        o = scenario(n, inv, walls, phases, mouse_item=(93, 50) if n == "cursor_place" else None)
        print("==", n)
        for e in summary(o): print("  t%-3d %-7s mouse=%s anim=%d time=%d draws=%d inv=%s cursor=%s %s" % e)
