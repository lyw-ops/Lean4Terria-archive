#!/usr/bin/env python3
"""[Copied from .lake/original-hammer-foreground/1.4.5.8/native/fg_hammer.py; scenarios replaced by platform rows,
tiles take an optional 6th element: style (frameY = style * 18); output work/hammer/pf_<scenario>.json.]
Foreground hammering with the Wooden Hammer (item 2746: hammer 35, useTime 23, useAnimation 33), vanilla 1.4.5.8
native Player.Update frames:
  ItemCheck -> ItemCheck_OwnerOnlyCode -> ItemCheck_UseMiningTools
    [poundRelease := false when the swing is live (toolTime 0, itemAnimation > 0, use held) and the target is air or
     not IsAHammerTarget]
    -> ItemCheck_UseMiningTools_ActuallyUseMiningTool (HitTile.HitObject(x, y, 1))
       -> ItemCheck_UseMiningTools_TryPoundingTile (poundRelease gate, IsTilePoundable, ApplyItemTime,
          HitTile.AddDamage(100), ClearMiningCacheAt, platform / block shape cycle: WorldGen.PoundTile / SlopeTile
          -> CanPoundTile -> KillTile(fail, effectOnly) -> SquareTileFrame -> player push)
    [releaseUseItem -> poundRelease := true]
    -> TryFindingWallToHammer -> TryHittingWall (skips when the target tile is active and poundRelease) -> PickWall.
Fixture: private copy work/pfh_world.wld of seed42_small.wld; local player 1 standing at x 2057 on floor 296. Before the
first frame x 2050-2065 / y 285-295 is cleared to air without walls, rows 296-297 are dirt, then the scenario's walls
(op 63) and tiles (op 2, with halfBrick / slope) are written, optional objects are placed with WorldGen.PlaceObject,
Framing.Initialize runs, Main.rand is seeded with 7 and every box cell gets Framing.WallFrame(x, y, true) and
WorldGen.TileFrame(x, y, true, true) so the starting frames are vanilla frames.
Mouse: a tile (x, y) means pixel (x*16+8, y*16+8); (x, y, ox, oy) means pixel (x*16+ox, y*16+oy) (screenPosition 0).
Per frame: the box (tile type / active / halfBrick / slope / frameX / frameY / frameNumber / wall / wall frames), the
player's itemAnimation / itemTime / toolTime / poundRelease / releaseUseItem / controlUseItem / gfxOffY / position /
velocity, HitTile slots 0-7 and 493-500 (X, Y, damage, type, timeToLive), order[0-7] and order[493-500],
bufferLocation, world items 0-3 and the UpdatePlayers stream state.
usage: pf_hammer.py [scenario ...] -> work/hammer/pf_<scenario>.json"""
import sys, json, shutil
import flowlib
from wall_place import *
from voidlib import WF
from dungeon import place_object

FW = os.path.join(HERE, "work", "pfh_world.wld")
DIRT, STONE, PLAT, SPIKE, CHEST = 0, 1, 19, 48, 21


def ntick_px(s, pressed, mouse_tile=None, inventory_open=None):
    s.swap("UpdatePlayers")
    s.keys(pressed)
    s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
    if mouse_tile:
        ox, oy = (mouse_tile[2], mouse_tile[3]) if len(mouse_tile) == 4 else (8, 8)
        s.setf("Main", "mouseX", "i32", mouse_tile[0] * 16 + ox); s.setf("Main", "mouseY", "i32", mouse_tile[1] * 16 + oy)
    s.calli("Update", WHO)
flowlib.ntick = ntick_px


def fg_fixture(walls, tiles=(), objects=()):
    def pre(s):
        for x in range(2050, 2066):
            for y in range(285, 296): s.tile(dict(x=x, y=y, type=0, active=False))
            s.tile(dict(x=x, y=296, type=0)); s.tile(dict(x=x, y=297, type=0))
        for t in tiles:
            x, y, typ = t[:3]; half = len(t) > 3 and t[3]; slope = t[4] if len(t) > 4 else 0; style = t[5] if len(t) > 5 else 0
            s.tile(dict(x=x, y=y, type=typ, halfBrick=bool(half), slope=slope, frameY=style * 18))
        for x in range(2049, 2067):
            for y in range(284, 299): s.setwall(x, y, 0)
        for (x, y, w) in walls: s.setwall(x, y, w)
        for (x, y, typ) in objects: place_object(s, x, y, typ, tag="obj")
        s.callstatic("Terraria.Framing", "Initialize")
        s.seed(7)
        for x in range(BOXW[0], BOXW[2] + 1):
            for y in range(BOXW[1], BOXW[3] + 1):
                s.callm2("_wf", "static", "WallFrame", [("i32", x), ("i32", y), ("bool", True)], static_type="Terraria.Framing")
        for x in range(BOXW[0], BOXW[2] + 1):
            for y in range(BOXW[1], BOXW[3] + 1):
                s.callm2("_tf", "static", "TileFrame", [("i32", x), ("i32", y), ("bool", True), ("bool", True)], static_type="Terraria.WorldGen")
    return pre


HT = ("X", "Y", "damage", "type", "timeToLive")
HSLOTS = list(range(0, 8)) + list(range(493, 501))
PFIELDS = [("itemTime", "i32"), ("toolTime", "i32"), ("poundRelease", "bool"), ("releaseUseItem", "bool"), ("gfxOffY", "f32")]


def fextra(s, p):
    s.dump2(p + "box", *BOXW)
    for n, k in PFIELDS: s.getf(p + n, "player", n, k)
    s.defsnap([("witem", n, k) for n, k in WF])
    for i in range(4): s.snapi(p + "w%d" % i, i)
    for k in HSLOTS:
        for f in HT:
            player_reg(s); regf(s, "hitTile"); regf(s, "data"); regidx(s, k); regf(s, f)
            s.callm2(p + "ht%d.%s" % (k, f), "reg", "ToString", [], ret="str")
        player_reg(s); regf(s, "hitTile"); regf(s, "order"); regidx(s, k); s.callm2(p + "ord%d" % k, "reg", "ToString", [], ret="str")
    player_reg(s); regf(s, "hitTile"); regf(s, "bufferLocation"); s.callm2(p + "buf", "reg", "ToString", [], ret="str")


HAM = [(0, 2746, 1)]
def HOLD(t, n): return [ph("hold", n, {"MouseLeft"}, t)]
def TAPS(t, n, gap=34, press=1):
    out = []
    for _ in range(n): out += [ph("press", press, {"MouseLeft"}, t), ph("release", gap, (), t)]
    return out
def AIM(t, n=3): return [ph("select", 1, {"Hotbar1"}, t), ph("aim", n, (), t)]

T = (2060, 295)
WOODWALLS = rect(2058, 292, 2062, 296, WOOD)
ROW = [(2059, 294), (2060, 294), (2061, 294), (2058, 293), (2062, 293), (2058, 295), (2062, 295)]
def row(styles): return [(x, y, PLAT, 0, 0, styles[i % len(styles)]) for i, (x, y) in enumerate(ROW)]
C, L, R = (2060, 294), (2059, 294), (2061, 294)
SCN = {
    # a row of three with four diagonal platforms: the centre through its cycle, then the left and the right cell
    "row_diagonals": (HAM, [], row([0]), [], AIM(C) + TAPS(C, 5) + TAPS(L, 4) + TAPS(R, 4)),
    # the same with mixed styles (frameY rows 0, 5, 12, 31) and a stone block right of the row
    "row_styles": (HAM, [], row([0, 5, 12, 31]) + [(2063, 294, STONE)], [], AIM(R) + TAPS(R, 4) + TAPS(C, 3) + TAPS(L, 2)),
}


def scenario(name, inv, walls, tiles, objects, phases):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), FW); os.chmod(FW, 0o644)
    f = Session(inv, 2057, 296, BOXW, "pfh_" + name, chests=True, pre=fg_fixture(walls, tiles, objects), world=FW)
    f.s.callm2("seed", "sfield", "get_Seed", [], ret="i32", static_type="Terraria.Main", static_field="ActiveWorldFileData")
    for _ in range(10): f.tick("settle", extra=fextra)
    for label, n, keys, mouse, ui in phases:
        for _ in range(n): f.tick(label, keys, mouse, inventory_ui=ui, extra=fextra)
    box0, ticks = f.run(); r = dict(f.res)
    rngs = collect_rng(f.res)
    out = dict(scenario=name, source="vanilla 1.4.5.8 TerrariaServer.exe, native Player.Update", doc=__doc__, box=list(BOXW),
               world_seed=r["seed"]["ret"], players_stream_state_start=rngs[0], inventory_setup=inv,
               fixture=dict(walls=walls, tiles=tiles, objects=objects), box_start=cells(box0), ticks=[])
    for i, (t, st) in enumerate(zip(ticks, rngs[1:])):
        ex = t["extra"]; p = t["player"]
        out["ticks"].append(dict(t=i + 1, phase=t["phase"], keys=t["keys"], mouse_tile=t["mouse_tile"], selected=t["selectedItem"],
                                 pos=p["position"], pos_bits=p["position_bits"], vel_bits=p["velocity_bits"],
                                 itemAnimation=p["itemAnimation"], controlUseItem=p["controlUseItem"],
                                 tileTarget=[p["tileTargetX"], p["tileTargetY"]],
                                 **{n: ex[n] for n, _ in PFIELDS},
                                 inventory=[list(x[:3]) for x in t["inv"]],
                                 items=[(d["slot"], d["type"], d["stack"]) for d in t["items_after_players"]],
                                 world_item_slots={str(k): {kk.replace("witem.", ""): v for kk, v in ex["w%d" % k].items()} for k in range(4)},
                                 hits=[dict(slot=k, **{f_: int(ex["ht%d.%s" % (k, f_)]["ret"]) for f_ in HT}) for k in HSLOTS],
                                 order={str(k): int(ex["ord%d" % k]["ret"]) for k in HSLOTS}, bufferLocation=int(ex["buf"]["ret"]),
                                 rng_draws=t["rng_draws_players_stage"], rng_after=st, cells=cells(ex["box"])))
    os.makedirs("work/hammer", exist_ok=True); json.dump(out, open("work/hammer/pf_%s.json" % name, "w"))
    return out


def cells(raw):
    # x, y, type (-1 inactive), half, slope, frameX, frameY, frameNumber, wall, wallFrameX, wallFrameY, wallFrameNumber, inActive
    return [[x, y, c["type"] if c["active"] else -1, int(c["half"]), c["slope"], c["frameX"], c["frameY"], c["frameNumber"],
             c["wall"], c["wallFrameX"], c["wallFrameY"], c["wallFrameNumber"], int(c["inActive"])]
            for (x, y), c in sorted((raw if isinstance(raw, dict) else cells2(raw, *BOXW)).items())]


def summary(o):
    prev = {(c[0], c[1]): c for c in o["box_start"]}
    lines = []
    for t in o["ticks"]:
        cur = {(c[0], c[1]): c for c in t["cells"]}
        ch = ["(%d,%d) %s->%s" % (k[0], k[1], fmt(prev[k]), fmt(v)) for k, v in cur.items() if fmt(prev[k]) != fmt(v)]
        hits = [(h["X"], h["Y"], h["damage"], h["type"]) for h in t["hits"] if h["type"]]
        lines.append("  t%-3d %-8s m=%s anim=%2d it=%2d tt=%2d pr=%d ru=%d draws=%d y=%s hits=%s items=%s %s" % (
            t["t"], t["phase"], t["mouse_tile"], t["itemAnimation"], t["itemTime"]["ret"] if isinstance(t["itemTime"], dict) else t["itemTime"],
            t["toolTime"], t["poundRelease"], t["releaseUseItem"], t["rng_draws"], t["pos"][1], hits, t["items"], " ".join(ch)))
        prev = cur
    return lines


def fmt(c):
    if c[2] < 0: return ".w%d" % c[8] if c[8] else "."
    sh = "h" if c[3] else ("s%d" % c[4] if c[4] else "")
    return "%d%s@%d,%d#%d%s" % (c[2], sh, c[5], c[6], c[7], "w%d" % c[8] if c[8] else "")


if __name__ == "__main__":
    want = sys.argv[1:]
    for n, (inv, walls, tiles, objects, phases) in SCN.items():
        if want and n not in want: continue
        o = scenario(n, inv, walls, tiles, objects, phases)
        print("==", n, len(o["ticks"]), "frames")
        for l in summary(o): print(l)
