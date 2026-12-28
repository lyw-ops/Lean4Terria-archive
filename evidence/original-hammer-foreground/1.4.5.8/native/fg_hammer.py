#!/usr/bin/env python3
"""Foreground hammering with the Wooden Hammer (item 2746: hammer 35, useTime 23, useAnimation 33), vanilla 1.4.5.8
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
Fixture: private copy work/fg_world.wld of seed42_small.wld; local player 1 standing at x 2057 on floor 296. Before the
first frame x 2050-2065 / y 285-295 is cleared to air without walls, rows 296-297 are dirt, then the scenario's walls
(op 63) and tiles (op 2, with halfBrick / slope) are written, optional objects are placed with WorldGen.PlaceObject,
Framing.Initialize runs, Main.rand is seeded with 7 and every box cell gets Framing.WallFrame(x, y, true) and
WorldGen.TileFrame(x, y, true, true) so the starting frames are vanilla frames.
Mouse: a tile (x, y) means pixel (x*16+8, y*16+8); (x, y, ox, oy) means pixel (x*16+ox, y*16+oy) (screenPosition 0).
Per frame: the box (tile type / active / halfBrick / slope / frameX / frameY / frameNumber / wall / wall frames), the
player's itemAnimation / itemTime / toolTime / poundRelease / releaseUseItem / controlUseItem / gfxOffY / position /
velocity, HitTile slots 0-7 and 493-500 (X, Y, damage, type, timeToLive), order[0-7] and order[493-500],
bufferLocation, world items 0-3 and the UpdatePlayers stream state.
usage: fg_hammer.py [scenario ...] -> work/fg_<scenario>.json"""
import sys, json, shutil
import flowlib
from wall_place import *
from voidlib import WF
from dungeon import place_object

FW = os.path.join(HERE, "work", "fg_world.wld")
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
            x, y, typ = t[:3]; half = len(t) > 3 and t[3]; slope = t[4] if len(t) > 4 else 0
            s.tile(dict(x=x, y=y, type=typ, halfBrick=bool(half), slope=slope))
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
SCN = {
    # block shape cycle on the floor (dir = 1, no side neighbours: 1 then 2)
    "dirt_cycle_tap": (HAM, [], [(2060, 295, DIRT)], [], AIM(T) + TAPS(T, 8)),
    # right neighbour solid, left open -> slopes 2 then 1
    "stone_right_neighbor": (HAM, [], [(2060, 295, STONE), (2061, 295, STONE)], [], AIM(T) + TAPS(T, 7)),
    # both neighbours solid -> default 1 then 2
    "stone_both_neighbors": (HAM, [], [(2059, 295, STONE), (2060, 295, STONE), (2061, 295, STONE)], [], AIM(T) + TAPS(T, 7)),
    # solid above, open below -> bottom slopes first (dir = -1)
    "ceiling_dir": (HAM, [], [(2061, 290, STONE), (2061, 291, STONE)], [], AIM((2061, 291)) + TAPS((2061, 291), 7)),
    # presets: slope 4 and half brick on the same row
    "preset_shapes": (HAM, [], [(2060, 295, STONE, 0, 4), (2062, 295, DIRT, 1, 0)], [],
                      AIM(T) + TAPS(T, 2) + TAPS((2062, 295), 2)),
    # wood platform alone: 0 -> 1 -> 2 -> half -> flat
    "platform_cycle": (HAM, [], [(2060, 293, PLAT)], [], AIM((2060, 293)) + TAPS((2060, 293), 6)),
    # platform stair (platform up-right) -> 2 then 1
    "platform_stair": (HAM, [], [(2060, 294, PLAT), (2061, 293, PLAT)], [], AIM((2060, 294)) + TAPS((2060, 294), 5) + TAPS((2061, 293), 2)),
    # hold: first frame pounds, later swings hit the wall behind
    "hold_with_wall": (HAM, WOODWALLS, [(2060, 294, DIRT)], [], AIM((2060, 294)) + HOLD((2060, 294), 80) + [ph("release", 10, (), (2060, 294))]),
    # taps over a wall: only the tile shape changes
    "tap_with_wall": (HAM, WOODWALLS, [(2060, 294, DIRT)], [], AIM((2060, 294)) + TAPS((2060, 294), 4)),
    # taps faster than the swing (press 1, release 11)
    "fast_taps": (HAM, [], [(2060, 295, DIRT)], [], AIM(T) + TAPS(T, 6, gap=11)),
    # two-frame presses and an animation-length hold, then release
    "press_lengths": (HAM, [], [(2060, 295, DIRT)], [], AIM(T) + TAPS(T, 2, gap=40, press=2) + TAPS(T, 1, gap=30, press=33)),
    # aim from out of range (poundRelease never set) then hold on a tile with a wall behind
    "first_press_unarmed": (HAM, WOODWALLS, [(2060, 294, DIRT)], [], [ph("select", 1, {"Hotbar1"}, (2070, 280)), ph("aim", 3, (), (2070, 280))]
                            + HOLD((2060, 294), 40) + [ph("release", 6, (), (2060, 294))] + TAPS((2060, 294), 1)),
    # mouse pixel inside the target cell does not matter
    "mouse_halves": (HAM, [], [(2059, 295, DIRT), (2060, 295, DIRT)], [], AIM(T) + TAPS((2060, 295, 0, 0), 1) + TAPS((2060, 295, 15, 15), 1)
                     + TAPS((2060, 295, 1, 8), 1) + TAPS((2060, 295, 15, 1), 1) + TAPS((2060, 295, 8, 15), 1) + TAPS((2060, 295, 0, 15), 1)),
    # air target inside a natural dirt wall block next to a block: mouse quadrant picks the wall cell
    "redirect_beside_block": (HAM, rect(2058, 290, 2062, 294, DIRTW), [(2058, 291, DIRT)], [],
                              AIM((2059, 292, 12, 12)) + HOLD((2059, 292, 12, 12), 30) + [ph("release", 4, (), (2059, 292, 3, 3))] + HOLD((2059, 292, 3, 3), 30)),
    # player crowding: both floor cells under the player to half, then cycle one back to full
    "crowd_push": (HAM, [], [], [], AIM((2057, 296)) + TAPS((2057, 296), 1) + TAPS((2058, 296), 1) + TAPS((2057, 296), 5) + TAPS((2058, 296), 5)),
    # a half platform inside the player's box goes back to flat: PoundTile pushes the player up
    "crowd_platform": (HAM, [], [(2058, 295, PLAT, 1, 0), (2061, 295, PLAT, 1, 0)], [], AIM((2058, 295)) + TAPS((2058, 295), 3) + TAPS((2061, 295), 1)),
    # standing on two top slopes, cycle one back to full: SlopeTile(0) push
    "crowd_slope": (HAM, [], [(2057, 296, DIRT, 0, 1), (2058, 296, DIRT, 0, 1)], [], AIM((2058, 296)) + TAPS((2058, 296), 5) + TAPS((2057, 296), 5)),
    # a bottom slope cutting into the player's head goes back to full: SlopeTile(0) pushes the player above it
    "crowd_ceiling_slope": (HAM, [], [(2058, 293, DIRT, 0, 4)], [], AIM((2058, 293)) + TAPS((2058, 293), 2)),
    # shapes refused: floor under a chest (ForbidsSloping above), spikes (CanPoundTile false); control cell
    "unsupported": (HAM, [], [(2063, 295, SPIKE)], [(2060, 295, CHEST)], AIM((2060, 296)) + TAPS((2060, 296), 2) + TAPS((2063, 295), 2) + TAPS((2062, 296), 2)),
    # out of range, then in range
    "out_of_range": (HAM, [], [(2064, 295, DIRT), (2062, 295, DIRT)], [], AIM((2064, 295)) + TAPS((2064, 295), 2) + TAPS((2062, 295), 2)),
}


def scenario(name, inv, walls, tiles, objects, phases):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), FW); os.chmod(FW, 0o644)
    f = Session(inv, 2057, 296, BOXW, "fg_" + name, chests=True, pre=fg_fixture(walls, tiles, objects), world=FW)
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
    json.dump(out, open("work/fg_%s.json" % name, "w"))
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
