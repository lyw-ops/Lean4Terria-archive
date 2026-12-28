"""Full-size seed42 liquid probe for vanilla Terraria 1.4.5.8 (private Mono host; game assemblies read-only).

Run order (one host process per fixture):
  boot   : dedServ, Main.Initialize; Liquid.cycles = 7, curMaxLiquid = 25000 (what the title menu's Main.DoUpdate
           leaves at gfxQuality 1); serverLoadWorldCallBack on the private world copy (a first, clock-seeded load).
  replica of WorldFile.LoadWorld from IL_01d3 with the loader seed fixed:
           liquid statics back to 7 / 25000 / counters 0; LoadWorld_Version2(reader) (op 86); CheckSavedOreTiers,
           ConvertOldTileEntities, ClearTempTiles; isGeneratingOrLoadingWorld = true; GenVars.waterLine = maxTilesY;
           [snapshot "raw"]; Main.rand = new UnifiedRandom(LOADER_SEED); QuickWater(2,-1,-1) [diff "quickwater"];
           WaterCheck() [diff+queue "watercheck1"]; quickSettle = true; the LoadWorld settle loop (op 87)
           [diff+queue "settle"]; quickSettle = false; WaterCheck() [diff+queue "watercheck2"];
           isGeneratingOrLoadingWorld = false.
  edits  : WorldGen.KillTile(x, y, false, false, true) for each fixture cell [diff+queue "edits"].
  play   : per tick: Liquid.cycles = 7, curMaxLiquid = 25000 (Main.DoUpdate), Main.SwapRandom("UpdateLiquid"),
           Liquid.UpdateLiquid()  [diff+queue+statics+rng "t<n>"]   (one tick = two game frames, WorldGen.UpdateWorld)
Output: one binary record stream (see rec.py), identical in shape to the Lean replay's.
"""
import os, sys, struct, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools"))
from hostio import Stream, run_host, bstr
import rec

HOST = os.path.join(HERE, "host")
OSX = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/MacOS/osx")
WORLD = os.path.join(HERE, "work", "seed42_recipes.wld")
AK = {"bool": 0, "i32": 1, "str": 11, "tile": 7}
RK = {None: 255, "bool": 0, "i32": 1}
STATICS = [("Terraria.Liquid", f, "i32") for f in ("numLiquid", "wetCounter", "stuckCount", "stuckAmount", "panicCounter")] + \
          [("Terraria.LiquidBuffer", "numLiquidBuffer", "i32"), ("Terraria.Liquid", "quickFall", "bool")]


class IStream(Stream):
    def callm2s(self, tag, typ, name, args, ret=None):
        b = bytes([52, 2]) + bstr(typ + ", TerrariaServer") + bstr(name) + bytes([len(args)])
        for k, v in args:
            b += bytes([AK[k]]) + (struct.pack("<?", v) if k == "bool" else struct.pack("<i", v) if k == "i32"
                                   else struct.pack("<ii", *v) if k == "tile" else bstr(v))
        self.b += b + bytes([RK[ret]])
        self.plan.append((tag, ("callm", ret, sum(1 for k, _ in args if k == "i32"))))
    def gets(self, tag, typ, field, kind):
        self.b += bytes([64]) + bstr(typ + ", TerrariaServer") + bstr(field) + bytes([{"bool": 0, "i32": 1}[kind]])
        self.plan.append((tag, "<?" if kind == "bool" else "<i"))
    def sets(self, typ, field, kind, value):
        self.b += bytes([75]) + bstr(typ + ", TerrariaServer") + bstr(field) + bytes([0 if kind == "bool" else 1])
        self.b += struct.pack("<?", value) if kind == "bool" else struct.pack("<i", value)
    def dumpq(self, tag):
        self.b += bytes([81]); self.plan.append((tag, ("q",)))
    def snapworld(self, tag, emit):
        self.b += bytes([84, 1 if emit else 0]); self.plan.append((tag, ("cells",)))
    def diffworld(self, tag):
        self.b += bytes([85]); self.plan.append((tag, ("cells",)))
    def loadv2(self, tag, path):
        self.b += bytes([86]) + bstr(path); self.plan.append((tag, "<ii"))
    def settle(self, tag):
        self.b += bytes([87]); self.plan.append((tag, "<i"))
    def items(self, tag):
        self.b += bytes([53]); self.plan.append((tag, ("items",)))
    def seedrand(self, n):
        self.b += bytes([57]) + struct.pack("<i", n)
    def rng(self, tag):
        for k in range(56):
            self.b += bytes([22, 9]) + bstr("SeedArray") + bytes([5]) + struct.pack("<i", k); self.plan.append((tag + ".s%d" % k, "<i"))
    def decode(self, data):
        out, p = [], 0
        for tag, fmt in self.plan:
            if isinstance(fmt, tuple) and fmt[0] == "callm":
                ret, nb = fmt[1], fmt[2]; rv = None
                if ret == "i32": rv = struct.unpack_from("<i", data, p)[0]; p += 4
                elif ret == "bool": rv = bool(data[p]); p += 1
                p += 4 * nb; out.append((tag, rv))
            elif isinstance(fmt, tuple) and fmt[0] == "q":
                n = struct.unpack_from("<i", data, p)[0]; p += 4
                q = list(struct.unpack_from("<%di" % (4 * n), data, p)); p += 16 * n
                nb = struct.unpack_from("<i", data, p)[0]; p += 4
                bf = list(struct.unpack_from("<%di" % (2 * nb), data, p)); p += 8 * nb
                out.append((tag, (q, bf)))
            elif isinstance(fmt, tuple) and fmt[0] == "arr":
                n = struct.unpack_from("<i", data, p)[0]; p += 4
                if fmt[1] == "bool": out.append((tag, [bool(b) for b in data[p:p + n]])); p += n
                else: out.append((tag, list(struct.unpack_from("<%di" % n, data, p)))); p += 4 * n
            elif isinstance(fmt, tuple) and fmt[0] == "raw":
                out.append((tag, data[p:p + fmt[1]])); p += fmt[1]
            elif isinstance(fmt, tuple) and fmt[0] == "items":
                lst = []
                while True:
                    i = struct.unpack_from("<i", data, p)[0]; p += 4
                    if i < 0: break
                    t, n = struct.unpack_from("<ii", data, p); p += 8; lst.append((i, t, n))
                out.append((tag, lst))
            elif isinstance(fmt, tuple) and fmt[0] == "cells":
                cells = []
                while True:
                    x = struct.unpack_from("<i", data, p)[0]
                    if x < 0: p += 4; break
                    cells.append(struct.unpack_from("<iii", data, p)); p += 12
                out.append((tag, cells))
            else:
                v = struct.unpack_from(fmt, data, p); p += struct.calcsize(fmt)
                out.append((tag, v[0] if len(v) == 1 else v))
        assert p == len(data), (p, len(data))
        return out


def boot(s):
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.sets("Terraria.Liquid", "cycles", "i32", 7)
    s.sets("Terraria.Liquid", "curMaxLiquid", "i32", 25000)
    s.set_world(os.path.abspath(WORLD))
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.setf("Main", "netMode", "i32", 0)


def liquid_statics(s, tag):
    for typ, f, k in STATICS:
        s.gets(tag + ".st." + f, typ, f, k)


def stage(s, tag, queue=True, statics=True, rngs=False):
    s.diffworld(tag + ".cells")
    if queue: s.dumpq(tag + ".q")
    if statics: liquid_statics(s, tag)
    if rngs: s.rng(tag + ".rng")


PLAYER_SEED = 777

def run_fixture(name, digs, ticks, loader_seed, out_path, pours=(), frame_edits=()):
    s = IStream(); boot(s)
    for f, v in (("cycles", 7), ("curMaxLiquid", 25000), ("wetCounter", 0), ("stuckCount", 0), ("stuckAmount", 0),
                 ("panicCounter", 0), ("skipCount", 0)):
        s.sets("Terraria.Liquid", f, "i32", v)
    for f in ("quickSettle", "quickFall", "stuck", "panicMode"):
        s.sets("Terraria.Liquid", f, "bool", False)
    s.loadv2("loadv2", os.path.abspath(WORLD))
    for m in ("CheckSavedOreTiers", "ConvertOldTileEntities", "ClearTempTiles"):
        s.callm2s("call", "Terraria.IO.WorldFile", m, [])
    s.sets("Terraria.WorldGen", "isGeneratingOrLoadingWorld", "bool", True)
    s.gets("maxY", "Terraria.Main", "maxTilesY", "i32")
    s.sets("Terraria.WorldBuilding.GenVars", "waterLine", "i32", 1200)
    s.snapworld("raw.cells", True)
    s.seedrand(loader_seed)
    s.rng("loader0.rng")
    s.callm2s("call", "Terraria.Liquid", "QuickWater", [("i32", 2), ("i32", -1), ("i32", -1)])
    stage(s, "quickwater", queue=False, statics=False)
    s.callm2s("call", "Terraria.WorldGen", "WaterCheck", [])
    stage(s, "watercheck1")
    s.sets("Terraria.Liquid", "quickSettle", "bool", True)
    s.settle("settle.calls")
    stage(s, "settle")
    s.sets("Terraria.Liquid", "quickSettle", "bool", False)
    s.callm2s("call", "Terraria.WorldGen", "WaterCheck", [])
    stage(s, "watercheck2", rngs=True)
    s.sets("Terraria.WorldGen", "isGeneratingOrLoadingWorld", "bool", False)
    for (x, y) in digs:
        s.callm2s("call", "Terraria.WorldGen", "KillTile", [("i32", x), ("i32", y), ("bool", False), ("bool", False), ("bool", True)])
    for (x, y, k) in pours:
        # Player.ItemCheck_UseBuckets placing liquid: amount and type, SquareTileFrame(x, y, false), AddWater(x, y)
        s.b += bytes([80]) + struct.pack("<iiBB", x, y, 255, k)
        s.callm2s("call", "Terraria.WorldGen", "SquareTileFrame", [("i32", x), ("i32", y), ("bool", False)])
        s.callm2s("call", "Terraria.Liquid", "AddWater", [("i32", x), ("i32", y)])
    if frame_edits:
        # a tile removed outside the liquid update, then the SquareTileFrame(x, y, true) KillTile ends with,
        # on a known "player" stream (vanilla mines inside SwapRandom("UpdatePlayers"))
        for (x, y) in frame_edits: s.tile(dict(x=x, y=y, type=0, active=False))
        s.seedrand(PLAYER_SEED); s.rng("player0.rng")
        for (x, y) in frame_edits:
            s.callm2s("call", "Terraria.WorldGen", "SquareTileFrame", [("i32", x), ("i32", y), ("bool", True)])
        s.rng("player1.rng")
    stage(s, "edits")
    for t in range(1, ticks + 1):
        s.sets("Terraria.Liquid", "cycles", "i32", 7)
        s.sets("Terraria.Liquid", "curMaxLiquid", "i32", 25000)
        s.callm2s("call", "Terraria.Main", "SwapRandom", [("str", "UpdateLiquid")])
        if t == 1: s.rng("play0.rng")
        s.callm2s("call", "Terraria.Liquid", "UpdateLiquid", [])
        stage(s, "t%d" % t, rngs=True)
    t0 = time.time()
    work = os.path.join(HERE, "work")
    data, log, ok = run_host(HOST, OSX, work, name, s.end(), check=False)
    host_s = time.time() - t0
    for ext in (".cmd.bin", ".res.bin"):
        try: os.remove(os.path.join(work, name + ext))
        except OSError: pass
    if not ok:
        raise SystemExit("host failed: %s\n%s" % (name, "\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:4000]))
    res = s.decode(data)
    return res, host_s
