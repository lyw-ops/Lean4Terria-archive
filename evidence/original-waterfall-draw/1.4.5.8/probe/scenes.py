"""Private fixtures for the WaterfallManager captures (all in the empty sky of the seed42 copy, origin (2000, 230)).
Tile chars and liquid chars: see wflib.TILE_WF / LIQ_WF.  Walls: 'w' wall 1, 'i' wall 318, 'j' wall 4."""
import random

X0, Y0 = 2000, 230

def cam(rows, dx=0, dy=0, w=800, h=600):
    W, H = len(rows[0]), len(rows)
    return [float(X0 * 16 + W * 8 - w // 2 + dx), float(Y0 * 16 + H * 8 - h // 2 + dy), w, h]

def scene(rows, liq, doc, **kw):
    assert all(len(r) == len(rows[0]) for r in rows) and len(liq) == len(rows) and all(len(r) == len(rows[0]) for r in liq), doc
    if kw.get("walls"): assert len(kw["walls"]) == len(rows) and all(len(r) == len(rows[0]) for r in kw["walls"])
    d = dict(origin=[X0, Y0], rows=rows, liq=liq, doc=doc, camera=kw.pop("camera", None) or cam(rows))
    d.update(kw)
    return d

def blank(w, h): return ["." * w for _ in range(h)]
def put(grid, x, y, ch):
    row = grid[y]; grid[y] = row[:x] + ch + row[x + 1:]

SCENES = {}

# ---- 1. basic water spill: basin lip, fall, floor run, slope steps, wall bounce (turn counter), second turn ends it --------
R = ["................................",
     ".#..............................",
     ".#..............................",
     ".#..h...........................",
     ".####...........................",
     "................................",
     "................................",
     "................................",
     "................................",
     "................................",
     "................................",
     "................................",
     "...#..........................#.",
     "...######1.........2#####.....#.",
     "..........#########.......#####.",
     "................................"]
L = blank(32, 16); put(L, 2, 3, "W"); put(L, 3, 3, "W")
SCENES["spill_basic"] = scene(R, L, "water spill from a half-brick lip; fall; run; slopes; wall turns")

# ---- 2. liquid kinds: four spill sources (water, lava, honey, shimmer) and stale liquidType (amount 0) -----------------
R = ["....................................",
     ".#.....#.....#.....#.....#..........",
     ".#.h...#.h...#.h...#.h...#.h........",
     ".###...###...###...###...###........",
     "....................................",
     "....................................",
     "....................................",
     "....................................",
     "....................................",
     "....................................",
     "....................................",
     "####################################",
     "...................................."]
L = blank(36, 13)
for k, ch in enumerate("WLHS"): put(L, 2 + 6 * k, 2, ch)
put(L, 26, 2, "W"); put(L, 28, 2, "0")       # water left of the 5th lip, zero-amount lava type on its right
SCENES["kinds"] = scene(R, L, "water / lava / honey / shimmer spills; stale lava type with amount 0 on the open side",
                        liquidAlpha=[1.0] + [0.0] * 14)
SCENES["kinds_two_styles"] = scene(R, L, "same, with two water styles visible (lava/honey/shimmer drawn per style pass)",
                                   liquidAlpha=[0.6, 0.0, 0.4] + [0.0] * 12)

# ---- 3. half-brick source conditions ---------------------------------------------------------------------------------
R = ["..............................................",
     ".#.h...#.h...#.h#..#.h..#.h..#..h#..#.h..#.h1.",
     ".###...###...###...###..###..###.##.###..###..",
     "..............................................",
     "..............................................",
     ".............................................."]
L = ["..............................................",
     "..W.....y.....u.......q.x.....e....u.Wv...W...",
     "..............................................",
     "..............................................",
     "..............................................",
     ".............................................."]
#  lips: (3) water 255 -> source; (9) left 160 -> none; (15) left 161 right solid -> none (no open side);
#  (21) above 16 / left 200: above.liquid >= 16 and not solid -> none; (26) above 15 (via 'e' at x=27? no) ...
L2 = [list(r) for r in L]
L2[0][21] = "q"; L2[0][27] = "e"
L = ["".join(r) for r in L2]
SCENES["lip_rules"] = scene(R, L, "half-brick lip conditions: 160/161 thresholds, above-liquid 16/15, closed sides, slope side")

# ---- 4. clouds: rain (196) at even and odd x, snow (460), 717, liquid cut, solid stop, bottom slope above ------------------
R = [".....................................",
     "..3..................................",
     "..r..r...r..s..z...r..r..s..z...r....",
     ".....................................",
     ".....................................",
     ".....................................",
     ".....................................",
     ".....#.......................#.......",
     ".....................................",
     "...................................#.",
     ".................#####...............",
     ".....................................",
     ".....................................",
     ".....................................",
     "#####################################"]
L = blank(37, 15)
for x in range(18, 23): put(L, x, 9, "v")
put(L, 22, 11, "W"); put(L, 32, 12, "t")
SCENES["clouds"] = scene(R, L, "rain / snow / 717 clouds; even and odd x; solid stop; liquid cut; bottom slope above")
SCENES["clouds_frames"] = scene(R, L, "clouds with non-zero frame counters",
                                frames=dict(rainFrameForeground=6, rainFrameBackground=1, snowFrameForeground=5,
                                            lavaRainFrameForeground=7, lavaRainFrameBackground=0, regularFrame=9, slowFrame=13))
SCENES["clouds_cull"] = scene(R, L, "clouds partly culled: camera shifted so some columns fall outside x +- 20 / above",
                              camera=cam(R, dx=-560, dy=420))

# ---- 5. walls and world surface (GetAlpha 0.6 branch, wall 318 shown / hidden) ----------------------------------------
R = ["..............................",
     ".#......#......#..............",
     ".#.h....#.h....#.h............",
     ".###....###....###............",
     "..............................",
     "..............................",
     "..............................",
     "..............................",
     "..............................",
     "##############################",
     ".............................."]
L = blank(30, 11); put(L, 2, 2, "W"); put(L, 9, 2, "W"); put(L, 16, 2, "W")
Wl = blank(30, 11)
for y in range(2, 9):
    put(Wl, 4, y, "w"); put(Wl, 11, y, "i"); put(Wl, 12, y, "i")
SCENES["walls"] = scene(R, L, "walls behind the flow: wall 1 (0.6 alpha), wall 318 (treated as none), none", walls=Wl)
SCENES["walls_deep"] = scene(R, L, "same below the world surface (worldSurface lowered to 200)", walls=Wl, worldSurface=200.0)

# ---- 6. styles from tiles: rainbow brick (160) and gemspark 262..268; glass (54) BlocksWaterDrawingBehindSelf ------------
R = ["....................................",
     ".#......#......#......#.............",
     ".#.h....#.h....#.h....#.h...........",
     ".###....###....###....###...........",
     "....................................",
     "....m......n.......................",
     "....................................",
     "..................o.................",
     "....................................",
     ".........................k..........",
     "....kkkkkk.qqqq.....................",
     "####################################",
     "...................................."]
R = [r if len(r) == 36 else r + "." for r in R]
L = blank(36, 13); put(L, 2, 2, "W"); put(L, 9, 2, "W"); put(L, 16, 2, "W"); put(L, 23, 2, "W")
SCENES["tile_styles"] = scene(R, L, "rainbow brick -> style 2 (Disco), gemspark -> 15..21, glass under the run")

# ---- 7. cloud 189 next to a path (length reset), platforms, actuated stone, long fall (fade, sparkle RNG) -----------------
R = ["......................",
     ".#....................",
     ".#.h..................",
     ".###..................",
     "....c.................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "...pppp...............",
     "......................",
     "...aaaa...............",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "......................",
     "######################"]
L = blank(22, len(R)); put(L, 2, 2, "W")
SCENES["long_fall"] = scene(R, L, "cloud 189 beside the flow (length = 40*maxTilesX/4200*q); platform, actuated tiles; long fall",
                            quality=1.0)
R2 = [r for r in R]; put(R2, 4, 4, ".")
SCENES["long_fall_noc"] = scene(R2, L, "same without the cloud: 100-step budget, fade in the last 10 steps, k > 50 sparkle checks")
SCENES["long_fall_q"] = scene(R2, L, "gfxQuality 0.4: waterfallDist 55", quality=0.4)

# ---- 8. quality / camera / count gating ------------------------------------------------------------------------------
R = ["." * 40] + [".#.h" * 10] + [".###" * 10] + ["." * 40] * 3 + ["#" * 40]
L = blank(40, 7)
for k in range(10): put(L, 4 * k + 2, 1, "W")
SCENES["quality_cap"] = scene(R, L, "ten lips, maxWaterfallCount 4 at gfxQuality 0.8 -> qualityMax 3", maxWaterfallCount=4, quality=0.8)
SCENES["unforced"] = scene(R, L, "29 unforced calls do nothing, the 30th scans (findWaterfallCount 0 -> 30 -> reset)",
                           unforced=29, forced=False)
SCENES["camera_edge"] = scene(R, L, "camera far left: only lips within the scan rectangle", camera=cam(R, dx=-2400))

# ---- 9. slopes, half bricks and corners on the run ---------------------------------------------------------------------
R = ["........................................",
     ".#......................................",
     ".#.h....................................",
     ".###....................................",
     "........................................",
     "........................................",
     "........#...............................",
     "......2.#...............................",
     "......###....1..........................",
     "..........hh.##..h.h..2.................",
     "...........##..##########.........#.....",
     ".........................1........#.....",
     "..........................####....#.....",
     "...............................#..#.....",
     "...............................####.....",
     "........................................"]
L = blank(40, 16); put(L, 2, 2, "W")
SCENES["slopes"] = scene(R, L, "slopes 1/2 under the run, half bricks on the run, steps, corner pocket")

# ---- 10. random terrains (seeded) ------------------------------------------------------------------------------------
SHAPES = "####hh1234pkmnoqwWHPa"
def rand_scene(seed, w=44, h=34):
    rnd = random.Random(seed)
    R = [["."] * w for _ in range(h)]; L = [["."] * w for _ in range(h)]; Wl = [["."] * w for _ in range(h)]
    for y in range(8, h - 1):
        for x in range(w):
            if rnd.random() < 0.13: R[y][x] = rnd.choice(SHAPES)
    for x in range(w): R[h - 1][x] = "#"
    for k in range(rnd.randint(3, 6)):            # lips
        x, y = rnd.randint(3, w - 4), rnd.randint(1, 6)
        d = rnd.choice((1, -1))
        R[y][x] = "h"; R[y][x - d] = "."; R[y][x - 2 * d] = "#"; R[y + 1][x] = "#"; R[y + 1][x - d] = "#"; R[y + 1][x - 2 * d] = "#"
        L[y][x - d] = rnd.choice("WWWLHSxu"); R[y][x + d] = "."; L[y][x + d] = "."
        if rnd.random() < 0.3: L[y - 1][x] = rnd.choice("teq")
    for k in range(rnd.randint(1, 4)):            # pools / damp cells lower down
        x, y = rnd.randint(1, w - 2), rnd.randint(10, h - 2)
        if R[y][x] in ".pP": L[y][x] = rnd.choice("WwvtLlHnSs")
    for k in range(rnd.randint(0, 3)):            # clouds
        x, y = rnd.randint(1, w - 2), rnd.randint(1, 7)
        if R[y][x] == "." and L[y][x] == ".": R[y][x] = rnd.choice("rszc")
    for k in range(rnd.randint(0, 2)):            # wall patches
        x, y = rnd.randint(0, w - 6), rnd.randint(4, h - 6)
        for i in range(5):
            for j in range(5): Wl[y + j][x + i] = rnd.choice("wwi")
    rows = ["".join(r) for r in R]; liq = ["".join(r) for r in L]; walls = ["".join(r) for r in Wl]
    ws = rnd.choice([None, 240.0])
    kw = dict(walls=walls, lightSeed=seed, frames=dict(regularFrame=rnd.randint(0, 15), slowFrame=rnd.randint(0, 15),
              rainFrameForeground=rnd.randint(0, 7), rainFrameBackground=rnd.randint(0, 7), snowFrameForeground=rnd.randint(0, 7),
              lavaRainFrameForeground=rnd.randint(0, 7), lavaRainFrameBackground=rnd.randint(0, 7)),
              liquidAlpha=rnd.choice([[1.0] + [0.0] * 14, [0.5, 0.0, 0.0, 0.5] + [0.0] * 11, [0.0] * 12 + [0.7, 0.3, 0.0]]),
              quality=rnd.choice([1.0, 1.0, 0.7]))
    if ws: kw["worldSurface"] = ws
    return scene(rows, liq, "random terrain seed %d" % seed, **kw)

for sd in range(1, 13):
    SCENES["rand%02d" % sd] = rand_scene(sd)

# ---- 10b. style changes on vertical / slope steps (prevType draws IL_0ccd, 0eca, 0f55, 103a, 110c) -------------------
def style_scene():
    w, h = 48, 16
    R = [["."] * w for _ in range(h)]; L = [["."] * w for _ in range(h)]
    def lip(x, d):                    # half brick at x spilling towards d (+1 right / -1 left), water on the other side
        R[2][x] = "h"; R[2][x - 2 * d] = "#"; R[1][x - 2 * d] = "#"
        for k in (0, 1, 2): R[3][x - k * d] = "#"
        L[2][x - d] = "W"
    lip(3, 1);  R[5][4] = "A"; R[6][4] = "A"                  # right flow falls through actuated rainbow brick
    lip(12, -1); R[5][11] = "G"                               # left flow falls through actuated gemspark
    lip(18, 1); R[8][19] = "M"; R[9][20] = "G"                # fall onto a rainbow slope 1, slide, fall through gemspark
    lip(30, -1); R[8][29] = "N"; R[9][28] = "E"               # left flow onto a rainbow slope 2
    lip(36, 1); R[8][37] = "N"                                # right flow onto slope 2 (turns left)
    lip(44, -1); R[8][43] = "M"                               # left flow onto slope 1 (turns right)
    for x in range(w): R[h - 1][x] = "#"
    rows = ["".join(r) for r in R]; liq = ["".join(r) for r in L]
    return scene(rows, liq, "style changes while falling and landing on slopes (actuated rainbow / gemspark, rainbow slopes)")
SCENES["style_changes"] = style_scene()

# ---- 11. frame clock ---------------------------------------------------------------------------------------------------
SCENES["clock"] = dict(kind="clock", n=60)
SCENES["clock_mid"] = dict(kind="clock", n=40, frames=dict(wFallFrCounter=1, regularFrame=14, wFallFrCounter2=5, slowFrame=15,
                                                           rainFrameCounter=2, rainFrameForeground=7, rainFrameBackground=0,
                                                           lavaRainFrameCounter=2, lavaRainFrameForeground=7, lavaRainFrameBackground=0,
                                                           snowFrameCounter=3, snowFrameForeground=7))
