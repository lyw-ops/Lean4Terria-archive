#!/usr/bin/env python3
"""Line-of-sight differential fixture, vanilla 1.4.5.8 through the private host (op 84 LOS, tools/build_host.py):
  Collision.CanHit(Vector2,...) / CanHit(Point,...) / CanHitLine(Vector2,...), Player.CanHit(Main.npc[0]) and
  Main.projectile[0].CanHitWithMeleeWeapon(Main.npc[0]) (owner = the local player 1).
Private world copy work/los_world.wld (seed42_small.wld, 4200 x 1200).  Each batch: one host run; per layout the
test region is reset to air (no walls), the layout's tiles are written with op 2 (Main.tile[x,y] = new Tile{...}), the
region is dumped back (op 56) and the queries run.  Arena region: x 2030-2084 / y 270-299 (rows 296-297 dirt like
melee_capture.arena); world-edge layouts use x 0-15 / 4184-4200 and y 0-15 / 1150-1199.
The tileSolid / tileSolidTop tables are dumped from the running game (op 51).
usage: los_capture.py [batch ...]   -> ../results/<batch>.json   (batches: hand, random1..randomN, edge)"""
import sys, os, json, shutil, struct, random, math
from meleelib import *

HERE_LOS = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE_LOS, "..", "results"); os.makedirs(OUT, exist_ok=True)
W = os.path.join(HERE_LOS, "work", "los_world.wld")
ARENA = (2030, 270, 2084, 299)
LEFT = (0, 0, 15, 15)
RIGHT = (4184, 0, 4200, 15)
BOTTOM = (2040, 1150, 2060, 1199)
CORNER = (4184, 1150, 4200, 1199)

def f32(x): return struct.unpack("<f", struct.pack("<f", x))[0]
def bits(x): return struct.unpack("<I", struct.pack("<f", x))[0]
def nextup(x):
    b = bits(x)
    return struct.unpack("<f", struct.pack("<I", b + 1 if x >= 0 else b - 1))[0] if x != 0 else struct.unpack("<f", struct.pack("<I", 1))[0]
def boolarr(v):
    n = [e for e in v if isinstance(e, tuple)][0][1]; idx = set(e for e in v if not isinstance(e, tuple))
    return [i in idx for i in range(n)]
def nextdown(x): return -nextup(-x)

class LosBatch:
    def __init__(self, name):
        self.name = name
        shutil.copyfile(os.path.join(HERE, "source", "seed42_small.wld"), W); os.chmod(W, 0o644)
        self.s = s = CStream(); setup_native(s, [], 2057, 296, W)
        s.info()
        s.dump_arr("tileSolid", "Terraria.Main", "tileSolid", "bool")
        s.dump_arr("tileSolidTop", "Terraria.Main", "tileSolidTop", "bool")
        for i in range(200): npc_reg(s, i); regsetf(s, "active", "bool", False)
        self.layouts, self.cases = [], []
        self.cur = None
    def layout(self, label, region, tiles, base_rows=True):
        """region reset to air, rows 296/297 dirt when inside the region (arena), then tiles [(x, y, dict)]"""
        s = self.s; x0, y0, x1, y1 = region
        x1c = min(x1, 4199)
        for x in range(x0, x1c + 1):
            for y in range(y0, y1 + 1):
                if base_rows and y in (296, 297): s.tile(dict(x=x, y=y, type=0))
                else: s.tile(dict(x=x, y=y, type=0, active=False))
        for (x, y, t) in tiles:
            d = dict(x=x, y=y, type=t.get("type", 1), active=t.get("active", True), halfBrick=t.get("half", False),
                     slope=t.get("slope", 0), inActive=t.get("inActive", False))
            s.tile(d)
        lid = len(self.layouts)
        s.dump2("L%d" % lid, x0, y0, x1, y1)
        self.layouts.append(dict(id=lid, label=label, region=list(region)))
        self.cur = lid
        return lid
    def _q(self, kind, fmt, vals, args):
        s = self.s; sub = {"canHit": 0, "canHitLine": 1, "canHitPoints": 2, "playerCanHit": 3, "projectileMelee": 4}[kind]
        s.b += bytes([84, sub]) + struct.pack(fmt, *vals)
        tag = "C%d" % len(self.cases); s.plan.append((tag, "<?"))
        self.cases.append(dict(id=len(self.cases), layout=self.cur, kind=kind, args=args))
    # floats are rounded to float32 here and stored as bit patterns
    def can_hit(self, p1, w1, h1, p2, w2, h2):
        p1 = [f32(v) for v in p1]; p2 = [f32(v) for v in p2]
        self._q("canHit", "<ffiiffii", (p1[0], p1[1], w1, h1, p2[0], p2[1], w2, h2),
                dict(p1=[bits(v) for v in p1], w1=w1, h1=h1, p2=[bits(v) for v in p2], w2=w2, h2=h2))
    def can_hit_line(self, p1, w1, h1, p2, w2, h2):
        p1 = [f32(v) for v in p1]; p2 = [f32(v) for v in p2]
        self._q("canHitLine", "<ffiiffii", (p1[0], p1[1], w1, h1, p2[0], p2[1], w2, h2),
                dict(p1=[bits(v) for v in p1], w1=w1, h1=h1, p2=[bits(v) for v in p2], w2=w2, h2=h2))
    def can_hit_points(self, x1, y1, w1, h1, x2, y2, w2, h2):
        self._q("canHitPoints", "<iiiiiiii", (x1, y1, w1, h1, x2, y2, w2, h2), dict(x1=x1, y1=y1, w1=w1, h1=h1, x2=x2, y2=y2, w2=w2, h2=h2))
    def player_can_hit(self, pp, pw, ph, direction, grav, tp, tw, th):
        pp = [f32(v) for v in pp]; tp = [f32(v) for v in tp]; grav = f32(grav)
        self._q("playerCanHit", "<ffiiifffii", (pp[0], pp[1], pw, ph, direction, grav, tp[0], tp[1], tw, th),
                dict(player=dict(pos=[bits(v) for v in pp], w=pw, h=ph), direction=direction, gravDir=bits(grav),
                     target=dict(pos=[bits(v) for v in tp], w=tw, h=th)))
    def projectile_melee(self, jp, jw, jh, dist, pp, pw, ph, direction, grav, tp, tw, th):
        jp = [f32(v) for v in jp]; pp = [f32(v) for v in pp]; tp = [f32(v) for v in tp]; grav = f32(grav); dist = f32(dist)
        self._q("projectileMelee", "<ffiif" + "ffiiif" + "ffii", (jp[0], jp[1], jw, jh, dist, pp[0], pp[1], pw, ph, direction, grav, tp[0], tp[1], tw, th),
                dict(projectile=dict(pos=[bits(v) for v in jp], w=jw, h=jh), ownerHitCheckDistance=bits(dist),
                     player=dict(pos=[bits(v) for v in pp], w=pw, h=ph), direction=direction, gravDir=bits(grav),
                     target=dict(pos=[bits(v) for v in tp], w=tw, h=th)))
    def run(self):
        res, _ = run_named("los_" + self.name, self.s)
        r = dict(res)
        layouts = []
        for L in self.layouts:
            x0, y0, x1, y1 = L["region"]; cells = cells2(r["L%d" % L["id"]], x0, y0, x1, y1)
            # non-air cells: [x, y, type, active, half, inActive, slope] (+ null cells listed separately)
            L["cells"] = [[x, y, c["type"], int(c["active"]), int(c["half"]), int(c["inActive"]), c["slope"]]
                          for (x, y), c in sorted(cells.items()) if c["active"] or c["half"] or c["inActive"] or c["slope"]]
            L["null"] = [[x, y] for (x, y), c in sorted(cells.items()) if c["null"]]
            layouts.append(L)
        for c in self.cases: c["vanilla"] = bool(r["C%d" % c["id"]])
        infos = [v for t, v in res if t == "info"]
        out = dict(batch=self.name, source="vanilla 1.4.5.8 TerrariaServer.exe via private Probe host (op 84)", doc=__doc__,
                   maxTilesX=infos[-1][0], maxTilesY=infos[-1][1], tileSolid=boolarr(r["tileSolid"]), tileSolidTop=boolarr(r["tileSolidTop"]), layouts=layouts, cases=self.cases)
        json.dump(out, open(os.path.join(OUT, self.name + ".json"), "w"))
        n = len(self.cases); t = sum(c["vanilla"] for c in self.cases)
        print("%s: %d layouts, %d cases (%d true, %d false)" % (self.name, len(layouts), n, t, n - t))
        return out

# ---------------------------------------------------------------------------------------------------------------
PW, PH = 20, 42
def T(**k): return k
STONE, PLAT, TORCH, DOOR, DIRT, OPENDOOR = 1, 19, 4, 10, 0, 11

def all_kinds(b, p1, p2, size1=(PW, PH), size2=(32, 24), rng=None):
    """the same geometry through every entry point"""
    (w1, h1), (w2, h2) = size1, size2
    b.can_hit(p1, w1, h1, p2, w2, h2)
    b.can_hit_points(int(p1[0]), int(p1[1]), w1, h1, int(p2[0]), int(p2[1]), w2, h2)
    b.can_hit_line(p1, w1, h1, p2, w2, h2)
    b.can_hit_line(p1, 0, 0, p2, 0, 0)
    for d in (1, -1):
        for g in (1.0, -1.0):
            b.player_can_hit(p1, w1, h1, d, g, p2, w2, h2)
    c1 = (p1[0] + w1 / 2, p1[1] + h1 / 2)
    jp = (c1[0] + 10, c1[1] - 8)
    dd = dist32((jp[0] + 8, jp[1] + 8), (f32(p2[0]) + f32(w2) / 2, f32(p2[1]) + f32(h2) / 2))
    for dist in (dd, nextdown(dd), nextup(dd), 1000.0):
        b.projectile_melee(jp, 16, 16, dist, p1, w1, h1, 1, 1.0, p2, w2, h2)

def dist32(a, b):
    """FNA Vector2.Distance with float32 operations (aims the ownerHitCheckDistance edge cases)"""
    dx = f32(f32(a[0]) - f32(b[0])); dy = f32(f32(a[1]) - f32(b[1]))
    return f32(math.sqrt(f32(f32(dx * dx) + f32(dy * dy))))

def px(tx, frac=0.0): return tx * 16.0 + frac

def hand(b):
    S = 288  # a mid-arena row
    # 1. open air
    b.layout("open", ARENA, [])
    for (a, c) in [((2040, S), (2050, S)), ((2040, S), (2040, 281)), ((2040, 282), (2070, 293)), ((2070, 282), (2040, 293)),
                   ((2050, 285), (2050, 285)), ((2050, 285), (2051, 285)), ((2050, 285), (2050, 286))]:
        all_kinds(b, (px(a[0]), px(a[1])), (px(c[0]), px(c[1])))
    # 2. single block in the row, single block in the column, single block on the diagonal
    for label, tiles in [("single_row", [(2045, S + 1, T(type=STONE))]), ("single_col", [(2041, 285, T(type=STONE))]),
                         ("single_diag", [(2048, 286, T(type=STONE))])]:
        for mod in [{}, dict(half=True), dict(slope=1), dict(slope=2), dict(slope=3), dict(slope=4), dict(inActive=True)]:
            t = [(x, y, dict(d, **mod)) for x, y, d in tiles]
            b.layout(label + str(mod), ARENA, t)
            for (a, c) in [((2040, S), (2050, S)), ((2040, 280), (2040, 292)), ((2040, 280), (2056, 292)), ((2056, 292), (2040, 280)),
                           ((2050, S), (2040, S)), ((2042, 284), (2052, 289))]:
                all_kinds(b, (px(a[0]), px(a[1])), (px(c[0]), px(c[1])))
    # 3. walls of blocks (full height), with every tile modifier and platform / non-solid / door types
    for typ in (STONE, PLAT, TORCH, DOOR, OPENDOOR, DIRT):
        for mod in [{}, dict(half=True), dict(slope=1), dict(slope=3), dict(inActive=True)]:
            t = [(2047, y, dict(type=typ, **mod)) for y in range(278, 296)]
            b.layout("wall_t%d%s" % (typ, mod), ARENA, t)
            for (a, c) in [((2040, S), (2052, S)), ((2052, S), (2040, S)), ((2040, 282), (2055, 292)), ((2044, 290), (2049, 280))]:
                all_kinds(b, (px(a[0]), px(a[1])), (px(c[0]), px(c[1])))
    # 4. a horizontal slab (floor / ceiling) between targets above and below
    for typ in (STONE, PLAT):
        for mod in [{}, dict(half=True), dict(inActive=True)]:
            t = [(x, 287, dict(type=typ, **mod)) for x in range(2036, 2079)]
            b.layout("slab_t%d%s" % (typ, mod), ARENA, t)
            for (a, c) in [((2050, 281), (2050, 291)), ((2050, 291), (2050, 281)), ((2045, 280), (2058, 292)), ((2058, 292), (2045, 280))]:
                all_kinds(b, (px(a[0]), px(a[1])), (px(c[0]), px(c[1])), size1=(PW, PH), size2=(16, 16))
    # 5. a tunnel: blocks above and below a corridor (the CanHit pair test)
    for mod in [{}, dict(half=True), dict(slope=2)]:
        t = [(x, 286, dict(type=STONE, **mod)) for x in range(2044, 2052)] + [(x, 288, dict(type=STONE, **mod)) for x in range(2044, 2052)]
        b.layout("tunnel%s" % mod, ARENA, t)
        for (a, c) in [((2040, 287), (2056, 287)), ((2040, 286), (2056, 288)), ((2040, 287), (2056, 286))]:
            all_kinds(b, (px(a[0]), px(a[1])), (px(c[0]), px(c[1])), size1=(16, 16), size2=(16, 16))
            all_kinds(b, (px(a[0]), px(a[1])), (px(c[0]), px(c[1])), size1=(0, 0), size2=(0, 0))
    # 6. a column pair beside a vertical path
    t = [(2049, y, T(type=STONE)) for y in range(283, 291)] + [(2051, y, T(type=STONE)) for y in range(283, 291)]
    b.layout("shaft", ARENA, t)
    for (a, c) in [((2050, 280), (2050, 293)), ((2050, 293), (2050, 280)), ((2049, 280), (2051, 293))]:
        all_kinds(b, (px(a[0]), px(a[1])), (px(c[0]), px(c[1])), size1=(16, 16), size2=(16, 16))
    # 7. tile-boundary positions near one block: sub-pixel offsets around multiples of 16
    b.layout("boundary", ARENA, [(2048, 288, T(type=STONE)), (2052, 284, T(type=STONE)), (2044, 291, T(type=STONE, half=True))])
    for fx in (-0.5, -0.001, 0.0, 0.001, 0.5, 7.999, 8.0, 15.999):
        for fy in (-0.001, 0.0, 15.999):
            for (a, c) in [((2044, 288), (2054, 288)), ((2046, 280), (2050, 294)), ((2050, 282), (2044, 292))]:
                p1 = (px(a[0], fx), px(a[1], fy)); p2 = (px(c[0], -fx), px(c[1], fy))
                b.can_hit(p1, 0, 0, p2, 0, 0); b.can_hit(p1, 15, 17, p2, 1, 33)
                b.can_hit_line(p1, 0, 0, p2, 0, 0); b.can_hit_line(p1, 15, 17, p2, 1, 33)
                b.player_can_hit(p1, PW, PH, 1, 1.0, p2, 16, 16)

def rand_float_pos(r, tx0, tx1, ty0, ty1):
    def one(t0, t1):
        t = r.randint(t0, t1); k = r.random()
        if k < 0.3: return t * 16.0
        if k < 0.45: return t * 16.0 + r.choice((-0.5, 0.5, -0.001, 0.001, 8.0, 15.5, -1e-4))
        if k < 0.6: return t * 16.0 + r.randint(0, 15)
        return t * 16.0 + r.random() * 16.0
    return (one(tx0, tx1), one(ty0, ty1))

SIZES = [(0, 0), (1, 1), (16, 16), (20, 42), (32, 24), (15, 17), (18, 40), (26, 26), (14, 14), (36, 20), (3, 7)]
def random_batch(b, seed, nlayouts=12, nq=40):
    r = random.Random(seed)
    for li in range(nlayouts):
        dens = r.choice((0.04, 0.08, 0.15, 0.25, 0.4))
        tiles = []
        for x in range(2036, 2079):
            for y in range(278, 296):
                if r.random() < dens:
                    typ = r.choice((STONE, STONE, STONE, DIRT, PLAT, PLAT, TORCH, DOOR, OPENDOOR, 30))
                    k = r.random(); mod = {}
                    if k < 0.12: mod = dict(half=True)
                    elif k < 0.3: mod = dict(slope=r.randint(1, 4))
                    elif k < 0.4: mod = dict(inActive=True)
                    tiles.append((x, y, dict(type=typ, **mod)))
        b.layout("random%d_%d dens %.2f" % (seed, li, dens), ARENA, tiles)
        for qi in range(nq):
            w1, h1 = r.choice(SIZES); w2, h2 = r.choice(SIZES)
            p1 = rand_float_pos(r, 2038, 2074, 279, 292); p2 = rand_float_pos(r, 2038, 2074, 279, 292)
            if r.random() < 0.15:   # short distances
                p2 = (p1[0] + r.uniform(-48, 48), p1[1] + r.uniform(-48, 48))
            k = qi % 5
            if k == 0: b.can_hit(p1, w1, h1, p2, w2, h2)
            elif k == 1: b.can_hit_points(int(p1[0]), int(p1[1]), w1, h1, int(p2[0]), int(p2[1]), w2, h2)
            elif k == 2: b.can_hit_line(p1, w1, h1, p2, w2, h2)
            elif k == 3: b.player_can_hit(p1, PW, PH, r.choice((1, -1)), r.choice((1.0, -1.0)), p2, w2, h2)
            else:
                d = r.choice((1, -1)); c1 = (f32(p1[0]) + 10, f32(p1[1]) + 21)
                jp = (c1[0] + d * r.uniform(0, 40) - 8, c1[1] + r.uniform(-30, 30) - 8)
                tc = (f32(p2[0]) + f32(w2) / 2, f32(p2[1]) + f32(h2) / 2)
                dd = dist32((f32(jp[0]) + 8, f32(jp[1]) + 8), tc)
                dist = r.choice((dd, nextdown(dd), nextup(dd), r.uniform(0, 200), 60.0, 1000.0))
                b.projectile_melee(jp, 16, 16, dist, p1, PW, PH, d, r.choice((1.0, -1.0)), p2, w2, h2)

def edge(b):
    """world edges: clamps of tile indices to [1, maxTilesX-1] x [1, maxTilesY-40] and the null column x = maxTilesX"""
    mx, my = 4200, 1200
    b.layout("left_top", LEFT, [(3, 2, T(type=STONE)), (0, 5, T(type=STONE)), (1, 5, T(type=STONE)), (2, 7, T(type=STONE)), (5, 1, T(type=STONE))], base_rows=False)
    pts = [(-100.0, -100.0), (-1.0, 3.0), (0.0, 0.0), (8.0, 8.0), (16.0, 16.0), (31.9, 20.0), (40.0, 100.0), (100.0, 40.0), (-50.0, 120.0), (60.0, -30.0), (17.0, 90.0)]
    for p1 in pts:
        for p2 in pts:
            b.can_hit(p1, 0, 0, p2, 0, 0); b.can_hit_line(p1, 0, 0, p2, 0, 0); b.can_hit_points(int(p1[0]), int(p1[1]), 4, 4, int(p2[0]), int(p2[1]), 4, 4)
    b.layout("right_top", RIGHT, [(4198, 3, T(type=STONE)), (4199, 6, T(type=STONE)), (4197, 8, T(type=STONE)), (4199, 9, T(type=STONE))], base_rows=False)
    pts = [(mx * 16.0 + 100, 20.0), (mx * 16.0 - 1, 50.0), (mx * 16.0 - 16, 100.0), (4198 * 16.0, 30.0), (4196 * 16.0 + 3, 120.0), (4190 * 16.0, 60.0),
           (4199 * 16.0 + 8, 8.0), (4199 * 16.0, 150.0), (4188 * 16.0, 140.0), (mx * 16.0 + 5000, -500.0)]
    for p1 in pts:
        for p2 in pts:
            b.can_hit(p1, 0, 0, p2, 0, 0); b.can_hit_line(p1, 0, 0, p2, 0, 0); b.can_hit_points(int(p1[0]), int(p1[1]), 2, 2, int(p2[0]), int(p2[1]), 2, 2)
            b.player_can_hit(p1, PW, PH, 1, 1.0, p2, 16, 16)
    b.layout("bottom", BOTTOM, [(2050, 1158, T(type=STONE)), (2045, 1160, T(type=STONE)), (2052, 1161, T(type=STONE)), (2048, 1159, T(type=PLAT))], base_rows=False)
    pts = [(2050 * 16.0, my * 16.0), (2050 * 16.0, 1160 * 16.0), (2050 * 16.0, 1159 * 16.0 + 15), (2044 * 16.0, 1155 * 16.0), (2056 * 16.0, 1199 * 16.0),
           (2047 * 16.0, 1152 * 16.0), (2053 * 16.0, 1300 * 16.0), (2049 * 16.0 + 8, 1161 * 16.0 - 1)]
    for p1 in pts:
        for p2 in pts:
            b.can_hit(p1, 0, 0, p2, 0, 0); b.can_hit_line(p1, 0, 0, p2, 0, 0); b.can_hit_points(int(p1[0]), int(p1[1]), 6, 6, int(p2[0]), int(p2[1]), 6, 6)
            b.player_can_hit(p1, PW, PH, -1, -1.0, p2, 16, 16)
    b.layout("corner", CORNER, [(4199, 1158, T(type=STONE)), (4198, 1160, T(type=STONE)), (4197, 1159, T(type=STONE)), (4199, 1156, T(type=STONE))], base_rows=False)
    pts = [(mx * 16.0 + 50, my * 16.0 + 50), (4199 * 16.0, 1160 * 16.0), (4197 * 16.0, 1155 * 16.0), (4190 * 16.0, 1160 * 16.0), (4199 * 16.0 + 15, 1153 * 16.0),
           (4194 * 16.0, 1199 * 16.0), (4199 * 16.0, 1150 * 16.0)]
    for p1 in pts:
        for p2 in pts:
            b.can_hit(p1, 0, 0, p2, 0, 0); b.can_hit_line(p1, 0, 0, p2, 0, 0); b.can_hit_points(int(p1[0]), int(p1[1]), 2, 2, int(p2[0]), int(p2[1]), 2, 2)
            b.player_can_hit(p1, PW, PH, 1, 1.0, p2, 16, 16)

def precision(b):
    """float32 vs double evaluation: CanHitLine's (pos + (float)(size/2)) / 16f and Vector2.Distance's dx*dx + dy*dy"""
    b.layout("precision_block", ARENA, [(2049, 288, T(type=STONE))])
    y = 288 * 16.0 + 8
    for v in (nextdown(16.0), 16.0, nextdown(nextdown(16.0)), 15.999):
        # exact v + 32768 rounds up to 32784 (tile 2049, the block) in float32, stays below in double (tile 2048)
        b.can_hit_line((v, y), 65536, 0, (2040 * 16.0, y), 0, 0)
        b.can_hit_line((2040 * 16.0, y), 0, 0, (v, y), 65536, 0)
    b.layout("precision_open", ARENA, [])
    r = random.Random(7); found = 0
    while found < 40:
        tc = (f32(2050 * 16.0 + r.random() * 64), f32(285 * 16.0 + r.random() * 64))
        jc = (f32(tc[0] + r.uniform(-60, 60)), f32(tc[1] + r.uniform(-60, 60)))
        dx = f32(jc[0] - tc[0]); dy = f32(jc[1] - tc[1])
        d32 = f32(math.sqrt(f32(f32(dx * dx) + f32(dy * dy))))
        d64 = f32(math.sqrt(dx * dx + dy * dy))
        if d32 == d64: continue
        found += 1
        # target 16x16 at tc - 8, projectile 16x16 at jc - 8, owner standing next to the target in open air
        tp = (tc[0] - 8, tc[1] - 8); jp = (jc[0] - 8, jc[1] - 8); pp = (tc[0] - 40, tc[1] - 21)
        for dist in (d32, d64, min(d32, d64), max(d32, d64)):
            b.projectile_melee(jp, 16, 16, dist, pp, PW, PH, 1, 1.0, tp, 16, 16)

BATCHES = {"hand": hand, "edge": edge, "precision": precision}
for i in range(1, 7): BATCHES["random%d" % i] = (lambda i: lambda b: random_batch(b, 1000 + i))(i)

if __name__ == "__main__":
    want = sys.argv[1:] or list(BATCHES)
    for n in want:
        b = LosBatch(n); BATCHES[n](b); b.run()
