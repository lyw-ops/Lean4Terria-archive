#!/usr/bin/env python3
"""LiquidRenderer caches, vanilla 1.4.5.8 (private Mono host, independent HOME probe/home, read-only seed42 copy).
A scene clears a box (SETTILE air: wall 0, liquid 0), writes tiles from a character grid (stone, half brick, slopes),
background walls (SETWALL) and liquids (SETLIQUID), creates LiquidRenderer.Instance (op 85), calls
LiquidRenderer.PrepareDraw(new Rectangle(box)) (op 86) and reads every field of _cache (expanded box: x-2, y-2, w+4, h+4,
column-major, element 0 unused), _drawCache and _drawCacheForShimmer (box, column-major) through ARRIDX + REGFIELD.
The clock scenario calls LiquidRenderer.Update(new GameTime(0, elapsed)) (op 87) with a wind value per frame.
usage: capture_render.py [scene ...] -> ../traces/<scene>.json"""
import sys, os, json, struct
from projlib import *
TR = os.path.join(HERE, "..", "traces"); os.makedirs(TR, exist_ok=True)
LRT = "Terraria.GameContent.Liquid.LiquidRenderer"
LC = [("LiquidLevel", "f32"), ("VisibleLiquidLevel", "f32"), ("Opacity", "f32"), ("IsSolid", "bool"), ("IsHalfBrick", "bool"),
      ("HasLiquid", "bool"), ("HasVisibleLiquid", "bool"), ("HasWall", "bool"), ("HasLeftEdge", "bool"), ("HasRightEdge", "bool"),
      ("HasTopEdge", "bool"), ("HasBottomEdge", "bool"), ("LeftWall", "f32"), ("RightWall", "f32"), ("TopWall", "f32"),
      ("BottomWall", "f32"), ("VisibleLeftWall", "f32"), ("VisibleRightWall", "f32"), ("VisibleTopWall", "f32"),
      ("VisibleBottomWall", "f32"), ("Type", "u8"), ("VisibleType", "u8"), ("FrameOffset.X", "i32"), ("FrameOffset.Y", "i32")]
LDC = [("IsVisible", "bool"), ("Opacity", "f32"), ("Type", "u8"), ("IsSurfaceLiquid", "bool"), ("HasWall", "bool"),
       ("SourceRectangle.X", "i32"), ("SourceRectangle.Y", "i32"), ("SourceRectangle.Width", "i32"), ("SourceRectangle.Height", "i32"),
       ("LiquidOffset.X", "f32"), ("LiquidOffset.Y", "f32")]
SLDC = [("X", "i32"), ("Y", "i32")] + LDC
def bits(x): return "%08x" % struct.unpack("<I", struct.pack("<f", x))[0]
def arridx(s, i): s.b += bytes([88]) + struct.pack("<i", i)
def lr_reg(s): sf2reg(s, LRT, "Instance")
def read_elem(s, tag, arr, i, fields):
    for name, kind in fields:
        lr_reg(s); regf(s, arr); arridx(s, i)
        parts = name.split(".")
        for p in parts[:-1]: regf(s, p)
        regfield(s, "%s.%d.%s" % (tag, i, name), parts[-1], kind)

# grid legend: tiles
TILE = {".": None, "#": dict(type=1), "h": dict(type=1, halfBrick=True), "1": dict(type=1, slope=1), "2": dict(type=1, slope=2),
        "3": dict(type=1, slope=3), "4": dict(type=1, slope=4), "p": dict(type=19, frameX=0, frameY=0)}
def build(s, x0, y0, rows, liq=None, walls=None):
    """rows: tile chars; liq: same-shaped rows of liquid chars (see LIQ), walls: rows with 'w' for wall 1"""
    tiles, liquids, wl = [], [], []
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            x, y = x0 + i, y0 + j
            t = TILE[ch]
            d = dict(x=x, y=y, type=0, active=False) if t is None else dict(x=x, y=y, frameX=t.get("frameX", 0), frameY=t.get("frameY", 0), **{k: v for k, v in t.items() if k not in ("frameX", "frameY")})
            tiles.append(d); s.tile(d)
    if walls:
        for j, row in enumerate(walls):
            for i, ch in enumerate(row):
                if ch == "w": s.b += bytes([63]) + struct.pack("<iiH", x0 + i, y0 + j, 1); wl.append((x0 + i, y0 + j, 1))
    if liq:
        for j, row in enumerate(liq):
            for i, ch in enumerate(row):
                if ch in LIQ:
                    a, k = LIQ[ch]; x, y = x0 + i, y0 + j
                    s.b += bytes([84]) + struct.pack("<iiBB", x, y, a, k); liquids.append((x, y, a, k))
    return tiles, liquids, wl
# liquid legend: amount, kind (0 water, 1 lava, 2 honey, 3 shimmer)
LIQ = {"W": (255, 0), "x": (200, 0), "w": (128, 0), "v": (60, 0), "t": (10, 0), "u": (240, 0),
       "L": (255, 1), "l": (128, 1), "H": (255, 2), "n": (100, 2), "S": (255, 3), "s": (60, 3)}

def run_scene(name, x0, y0, rows, liq, walls=None, doc="", second=None):
    w, h = len(rows[0]), len(rows)
    s = CStream(); setup_native(s, [], 2040, 296)
    tiles, liquids, wl = build(s, x0, y0, rows, liq, walls)
    s.b += bytes([85])                                            # LRNEW
    s.b += bytes([86]) + struct.pack("<iiii", x0, y0, w, h)        # PrepareDraw(box)
    if second:                                                     # change liquids, then PrepareDraw again on the reused caches
        for x, y, a, k in second: s.b += bytes([84]) + struct.pack("<iiBB", x, y, a, k)
        s.b += bytes([86]) + struct.pack("<iiii", x0, y0, w, h)
    W, H = w + 4, h + 4
    for i in range(1, W * H + 1): read_elem(s, "c", "_cache", i, LC)
    for i in range(w * h): read_elem(s, "d", "_drawCache", i, LDC)
    for i in range(w * h + 1): read_elem(s, "s", "_drawCacheForShimmer", i, SLDC)
    res, _ = run_named("lr_" + name, s); r = dict(res)
    def grab(tag, i, fields):
        o = {n: r["%s.%d.%s" % (tag, i, n)] for n, _ in fields}
        for n, k in fields:
            if k == "f32": o[n + "_bits"] = bits(o[n])
        return o
    cache = [grab("c", i, LC) for i in range(1, W * H + 1)]
    draw = [grab("d", i, LDC) for i in range(w * h)]
    shimmer = [grab("s", i, SLDC) for i in range(w * h + 1)]
    out = dict(format="lean4terria-liquid-render-trace-v1", scene=name, doc=doc, box=[x0, y0, w, h], rows=rows, liq=liq, walls=walls,
               tiles=tiles, liquids=liquids, wallWrites=wl, second=second or [], cache=cache, drawCache=draw, shimmerCache=shimmer,
               layout="cache[k] is element k+1 = expanded column (k // (h+4)), row (k % (h+4)); drawCache[k] = box column k // h, row k % h")
    json.dump(out, open(os.path.join(TR, name + ".json"), "w"))
    vis = [(k // h, k % h, d["Type"], d["SourceRectangle.X"], d["SourceRectangle.Y"], d["SourceRectangle.Width"], d["SourceRectangle.Height"]) for k, d in enumerate(draw) if d["IsVisible"]]
    print("==", name, "visible", len(vis), "shimmer", sum(1 for d in shimmer if d["IsVisible"]))
    return out

def run_clock(name, winds, doc=""):
    s = CStream(); setup_native(s, [], 2040, 296); s.b += bytes([85])
    sets(s, "Terraria.FocusHelper", "IsSelectedApplication", "bool", True)   # focused window: FocusHelper.PauseLiquidRenderer is false
    for k, wind in enumerate(winds):
        s.b += bytes([87]) + struct.pack("<fi", wind, 166667)
        for f, kind in (("_frameState", "f32"), ("_waterfallFrameState", "f32"), ("_animationFrame", "i32"), ("_waterfallAnimationFrame", "i32")):
            lr_reg(s); regfield(s, "k%d.%s" % (k, f), f, kind)
    lr_reg(s)
    for i in range(4): lr_reg(s); regfarr(s, "wl%d" % i, "WATERFALL_LENGTH", i, "i32"); lr_reg(s); regfarr(s, "op%d" % i, "DEFAULT_OPACITY", i, "f32")
    for i in range(5): lr_reg(s); regfarr(s, "wm%d" % i, "WAVE_MASK_STRENGTH", i, "u8"); lr_reg(s); regfarr(s, "vm%d" % i, "VISCOSITY_MASK", i, "u8")
    res, _ = run_named("lr_" + name, s); r = dict(res)
    frames = []
    for k, wind in enumerate(winds):
        d = {f: r["k%d.%s" % (k, f)] for f in ("_frameState", "_waterfallFrameState", "_animationFrame", "_waterfallAnimationFrame")}
        d.update(wind=wind, wind_bits=bits(wind), frameState_bits=bits(d["_frameState"]), waterfallFrameState_bits=bits(d["_waterfallFrameState"]))
        frames.append(d)
    consts = dict(WATERFALL_LENGTH=[r["wl%d" % i] for i in range(4)], DEFAULT_OPACITY=[r["op%d" % i] for i in range(4)],
                  DEFAULT_OPACITY_bits=[bits(r["op%d" % i]) for i in range(4)], WAVE_MASK_STRENGTH=[r["wm%d" % i] for i in range(5)],
                  VISCOSITY_MASK=[r["vm%d" % i] for i in range(5)])
    out = dict(format="lean4terria-liquid-clock-trace-v1", scene=name, doc=doc, elapsedTicks=166667, frames=frames, constants=consts)
    json.dump(out, open(os.path.join(TR, name + ".json"), "w")); print("==", name, consts, frames[:3])
    return out

# --- scenes -------------------------------------------------------------------------------------------------------
POOL = ["..........................",
        "..........................",
        "..........................",
        "..#.......................",
        "..#.....................#.",
        "..#.....................#.",
        "..#.......#.............#.",
        "..#.......#.............#.",
        "..#.......#.............#.",
        "..#########.............#.",
        "........................#.",
        "........................#.",
        "........................#.",
        "..##########.############.",
        ".........................."]
POOL_L = ["..........................",
          "..........................",
          "..........................",
          "..........................",
          ".........................",
          "...xwvt........t..........",
          "...WWWWWWW....vwwxuuW.....",
          "...WWWWWWW....WWWWWWWWWWW.",
          "...WWWWWWW....WWWWWWWWWWW.",
          "...........W..WWWWWWWWWWW.",
          "..........................",
          "..............WWWWWWWWWW..",
          "..........vvvvWWWWWWWWWW..",
          "..........................",
          ".........................."]
POOL_WALLS = ["..........................",
              "..........................",
              "..........................",
              "..........................",
              "..........................",
              "..........................",
              "..............wwwwww......",
              "..............wwwwww......",
              "..............wwwwww......",
              "..............wwwwww......",
              "..........................",
              "..........................",
              "..........................",
              "..........................",
              ".........................."]
HALF = ["......................",
        "......................",
        "..#..................#",
        "..#..h...1..2..3..4..#",
        "..#..................#",
        "..#.h.h..12..h.##....#",
        "..#hh..hh....h..h..p.#",
        "..####################",
        "......................"]
HALF_L = ["......................",
          "......................",
          "......................",
          "...WWWWWWWWWWWWWWWWWW.",
          "...WWWWWWWWWWWWWWWWWW.",
          "...WWWWWWWWWWWWWWWWWW.",
          "...WWWWWWWWWWWWWWWWWW.",
          "......................",
          "......................"]
HALF_LOW = ["......................",
            "......................",
            "......................",
            "......................",
            "......................",
            "...vvvvvvvvvvvvvvvvvv.",
            "...wwwwwwwwwwwwwwwwww.",
            "......................",
            "......................"]
FALL = ["....................",
        "....................",
        ".#######............",
        ".#.....#............",
        ".#.....#............",
        ".#.....#.....#......",
        ".#.....#.....#......",
        ".#####.##....#......",
        "......#.....#.......",
        "...................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "....................",
        "...........#####....",
        "...................."]
FALL_L = ["....................",
          "....................",
          "....................",
          "..xxxxx.............",
          "..WWWWW.....W.......",
          "..WWWWW.....W.......",
          "..WWWWW.............",
          "......W.............",
          "....................",
          "....................",
          "....................",
          "....................",
          "....................",
          "....................",
          "....................",
          "....................",
          "....................",
          "...................."]
def retype(rows, ch):
    m = {"W": ch[0], "x": ch[1], "w": ch[1], "v": ch[1], "t": ch[1], "u": ch[0]}
    return ["".join(m.get(c, c) for c in r) for r in rows]
SCENES = {
 "w_pool_surface": dict(x0=2040, y0=284, rows=POOL, liq=POOL_L, walls=POOL_WALLS, doc="basins at the surface band (y > worldSurface - 40): full, partial top levels 200/128/60/10, floating thin cells, a one-cell spill, wall-backed part"),
 "w_pool_sky": dict(x0=2040, y0=240, rows=POOL, liq=POOL_L, walls=POOL_WALLS, doc="the same scene above the surface band (IsSurfaceLiquid false)"),
 "w_half_slope": dict(x0=2042, y0=244, rows=HALF, liq=HALF_L, doc="half bricks, slopes 1-4, a platform and solid blocks submerged in a full pool"),
 "w_half_slope_low": dict(x0=2042, y0=244, rows=HALF, liq=HALF_LOW, doc="the same shapes at the water line (levels 60 and 128 at the bottom rows)"),
 "w_fall": dict(x0=2040, y0=240, rows=FALL, liq=FALL_L, doc="a reservoir leaking through a gap into open air, and a free column: waterfall extension and opacity"),
 "w_two_frames": dict(x0=2040, y0=240, rows=POOL, liq=POOL_L, walls=POOL_WALLS,
    second=[(x, y, 0, 0) for x in range(2054, 2060) for y in range(245, 254)] + [(2043, 241, 255, 0), (2043, 242, 255, 0), (2060, 248, 90, 1)],
    doc="w_pool_sky prepared twice on the same renderer: between the calls part of the right basin is drained, a column is added above the left basin and one cell turns to lava; checks the reuse of stale cache fields"),
 "l_pool_sky": dict(x0=2040, y0=240, rows=POOL, liq=retype(POOL_L, "Ll"), walls=POOL_WALLS, doc="lava version of w_pool_sky"),
 "h_pool_sky": dict(x0=2040, y0=240, rows=POOL, liq=retype(POOL_L, "Hn"), walls=POOL_WALLS, doc="honey version of w_pool_sky"),
 "s_pool_sky": dict(x0=2040, y0=240, rows=POOL, liq=retype(POOL_L, "Ss"), walls=POOL_WALLS, doc="shimmer version of w_pool_sky (moved to _drawCacheForShimmer)"),
 "l_fall": dict(x0=2040, y0=240, rows=FALL, liq=retype(FALL_L, "Ll"), doc="lava waterfall (WATERFALL_LENGTH[1])"),
 "h_fall": dict(x0=2040, y0=240, rows=FALL, liq=retype(FALL_L, "Hn"), doc="honey waterfall"),
}
if __name__ == "__main__":
    want = sys.argv[1:]
    for name, sc in SCENES.items():
        if want and name not in want: continue
        run_scene(name, sc["x0"], sc["y0"], sc["rows"], sc["liq"], sc.get("walls"), sc["doc"], sc.get("second"))
    if not want or "clock" in want:
        winds = [0.0] * 40 + [0.3] * 60 + [-0.5] * 60 + [0.05] * 40 + [-0.01] * 30
        run_clock("clock", winds, doc="LiquidRenderer.Update with 1/60 s steps (166667 ticks) and Main.windSpeedCurrent 0, 0.3, -0.5, 0.05, -0.01")
