#!/usr/bin/env python3
"""Platform frames straight from vanilla 1.4.5.8 WorldGen.TileFrame (TileFrameImportant, Sets.Platforms branch).

Private copy work/pf_world.wld of seed42_small.wld; local player 1 at x 2057 / floor 296 (only so the host runs as in
the hammer captures). The area x 2050-2065 / y 284-296 is cleared to air, then for every configuration:

* groups "flat", "s1", "s2" (exhaustive): the 3 x 3 around the centre (2058, 290) is written with op 2 (type / active /
  halfBrick / slope / frameX 1998 / frameY = style * 18) in a fixed order, then WorldGen.TileFrame(2058, 290, false,
  false) frames the centre only and the centre cell is read back. Varied cells per group:
    flat : centre flat or half (P0 / Ph) x left x right (11 states) x up-left x up-right (7 states)
    s1   : right (11) x down-right (7) x left (11) x up-left (7) x above (air / raw chest 21)
    s2   : left (11) x down-left (7) x right (11) x up-right (7) x above (air / raw chest 21)
  L/R states: air, platform 19 flat / slope 1 / slope 2 / half, platform 427 flat, stone 1, dirt 0, dirt half, cobweb 51,
  amethyst 63 (Main.tileStone).
  Diagonal states: air, platform 19 flat / slope 1 / slope 2 / half, platform 427 slope 1 / slope 2.
* group "square" (random, seeded): a 5 x 5 around the centre with random air / platforms 19 / 427 (slope 0-2 or half,
  style 0-35) / stone / dirt (any shape) / cobweb, raw chests only in the top row, an echo coating (Tile.invisibleBlock)
  on ~15 % of the active cells; every platform starts at frameX 1998; then WorldGen.SquareTileFrame(2058, 290, true)
  and the whole 5 x 5 is read back (cells outside the 3 x 3 must keep 1998).
usage: plat_grid.py [group ...] -> work/pf_<group>.json"""
import sys, json, shutil, random, itertools
from wall_place import *

FW = os.path.join(HERE, "work", "pf_world.wld")
CX, CY = 2058, 290
AIR = (-1, 0, 0)
P0, P1, P2, PH = (19, 0, 0), (19, 0, 1), (19, 0, 2), (19, 1, 0)
LR = [AIR, P0, P1, P2, PH, (427, 0, 0), (1, 0, 0), (0, 0, 0), (0, 1, 0), (51, 0, 0), (63, 0, 0)]
DIAG = [AIR, P0, P1, P2, PH, (427, 0, 1), (427, 0, 2)]
ABOVE = [AIR, (21, 0, 0)]
# 3 x 3 offsets in a fixed write order; cell = (type, half, slope) [+ style, invisible]
OFF3 = [(dx, dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)]


def configs(group):
    out = []
    if group == "flat":
        for c, l, r, ul, ur in itertools.product([P0, PH], LR, LR, DIAG, DIAG):
            out.append({(0, 0): c, (-1, 0): l, (1, 0): r, (-1, -1): ul, (1, -1): ur})
    elif group == "s1":
        for r, dr, l, ul, ab in itertools.product(LR, DIAG, LR, DIAG, ABOVE):
            out.append({(0, 0): P1, (1, 0): r, (1, 1): dr, (-1, 0): l, (-1, -1): ul, (0, -1): ab})
    elif group == "s2":
        for l, dl, r, ur, ab in itertools.product(LR, DIAG, LR, DIAG, ABOVE):
            out.append({(0, 0): P2, (-1, 0): l, (-1, 1): dl, (1, 0): r, (1, -1): ur, (0, -1): ab})
    return out


def write_cell(s, x, y, c, style=0, invisible=None):
    t, half, slope = c[:3]
    if t < 0: s.tile(dict(x=x, y=y, type=0, active=False))
    else: s.tile(dict(x=x, y=y, type=t, halfBrick=bool(half), slope=slope, frameX=1998 if t in (19, 427) else 0, frameY=style * 18 if t in (19, 427) else 0))
    if invisible is not None:
        sf2reg(s, "Terraria.Main", "tile"); s.callm2("_t", "reg", "Get", [("i32", x), ("i32", y)], ret="reg")
        s.callm2("_i", "reg", "invisibleBlock", [("bool", invisible)])


def session(name):
    shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), FW); os.chmod(FW, 0o644)
    s = CStream(); setup_native(s, [], 2057, 296, FW)
    for x in range(2050, 2066):
        for y in range(284, 297): s.tile(dict(x=x, y=y, type=0, active=False))
    s.callm2("show", "static", "ShouldShowInvisibleBlocksAndWalls", [], ret="bool", static_type="Terraria.Main")
    return s


def run_exhaustive(group, chunk=4900):
    cfgs = configs(group); rows = []
    for k in range(0, len(cfgs), chunk):
        part = cfgs[k:k + chunk]
        s = session("pf_%s_%d" % (group, k // chunk))
        for i, cfg in enumerate(part):
            for (dx, dy) in OFF3: write_cell(s, CX + dx, CY + dy, cfg.get((dx, dy), AIR))
            s.callm2("_tf", "static", "TileFrame", [("i32", CX), ("i32", CY), ("bool", False), ("bool", False)], static_type="Terraria.WorldGen")
            s.dump2("c%d" % i, CX, CY, CX, CY)
        res, _ = run_named("pf_%s_%d" % (group, k // chunk), s); r = dict(res)
        assert r["show"]["ret"] is False
        for i, cfg in enumerate(part):
            c = cells2(r["c%d" % i], CX, CY, CX, CY)[(CX, CY)]
            rows.append(dict(cells=[[dx, dy] + list(cfg.get((dx, dy), AIR)) + [0, 0] for (dx, dy) in OFF3],
                             frameX=c["frameX"], frameY=c["frameY"], type=c["type"], active=c["active"], half=int(c["half"]), slope=c["slope"]))
    return rows


def rnd_cell(rng, top):
    u = rng.random()
    if u < 0.35: return AIR, 0
    if u < 0.75: return ((rng.choice([19, 19, 19, 427]), *rng.choice([(0, 0), (0, 1), (0, 2), (1, 0)])), rng.randrange(36))
    if u < 0.9: return ((rng.choice([1, 0]), *rng.choice([(0, 0), (1, 0), (0, 1), (0, 2), (0, 3), (0, 4)])), 0)
    if top and u < 0.95: return ((21, 0, 0), 0)
    return ((51, 0, 0), 0)


def run_square(n=3000, chunk=600, seed=1458):
    rng = random.Random(seed); rows = []
    off5 = [(dx, dy) for dx in range(-2, 3) for dy in range(-2, 3)]
    for k in range(0, n, chunk):
        s = session("pf_square_%d" % (k // chunk)); cfgs = []
        for i in range(min(chunk, n - k)):
            cfg = {}
            for (dx, dy) in off5:
                c, style = rnd_cell(rng, dy == -2)
                inv = c[0] >= 0 and c[0] != 21 and rng.random() < 0.15
                cfg[(dx, dy)] = (c, style, inv)
            cfgs.append(cfg)
            for (dx, dy) in off5:
                c, style, inv = cfg[(dx, dy)]; write_cell(s, CX + dx, CY + dy, c, style, inv)
            s.callm2("_sq", "static", "SquareTileFrame", [("i32", CX), ("i32", CY), ("bool", True)], static_type="Terraria.WorldGen")
            s.dump2("q%d" % i, CX - 2, CY - 2, CX + 2, CY + 2)
        res, _ = run_named("pf_square_%d" % (k // chunk), s); r = dict(res)
        for i, cfg in enumerate(cfgs):
            got = cells2(r["q%d" % i], CX - 2, CY - 2, CX + 2, CY + 2)
            rows.append(dict(cells=[[dx, dy] + list(cfg[(dx, dy)][0]) + [cfg[(dx, dy)][1], int(cfg[(dx, dy)][2])] for (dx, dy) in off5],
                             after=[[dx, dy, (got[(CX + dx, CY + dy)]["type"] if got[(CX + dx, CY + dy)]["active"] else -1),
                                     int(got[(CX + dx, CY + dy)]["half"]), got[(CX + dx, CY + dy)]["slope"],
                                     got[(CX + dx, CY + dy)]["frameX"], got[(CX + dx, CY + dy)]["frameY"]] for (dx, dy) in off5]))
    return rows


if __name__ == "__main__":
    want = sys.argv[1:] or ["flat", "s1", "s2", "square"]
    for g in want:
        rows = run_square() if g == "square" else run_exhaustive(g)
        json.dump(dict(group=g, source="vanilla 1.4.5.8 TerrariaServer.exe, WorldGen.TileFrame / SquareTileFrame", doc=__doc__,
                       centre=[CX, CY], rows=rows), open("work/pf_%s.json" % g, "w"))
        fx = {}
        for row in rows:
            for v in ([row["frameX"]] if "frameX" in row else [a[5] for a in row["after"] if a[2] in (19, 427)]): fx[v] = fx.get(v, 0) + 1
        print(g, len(rows), "configs; frameX histogram", dict(sorted(fx.items())))
