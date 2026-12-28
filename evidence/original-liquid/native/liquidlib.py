"""Vanilla Terraria 1.4.5.8 liquid probe (private Mono host, game assemblies read-only).

Each scenario runs in its own host process:
  boot (dedServ, LoadWorld of a private seed42 copy, netMode 0)
  -> Liquid.ReInit(), LiquidBuffer.numLiquidBuffer = 0
  -> FILL the box with fresh Tiles, place the ASCII terrain (SETTILE), set liquids (op 80)
  -> seed the queue with vanilla Liquid.AddWater(x, y) in the scenario's order
     (or WorldGen.SquareTileFrame(x, y, false) for the "bucket" seeding mode)
  -> per liquid tick: emulate Main.DoUpdate's liquid statics (cycles, curMaxLiquid),
     Main.SwapRandom("UpdateLiquid"), Liquid.UpdateLiquid(), then dump
     queue / buffer / box tiles / skip+checking flags / statics / rng.
Optionally (micro=True) the per-entry Liquid.Update() calls of the first ticks are not used;
UpdateLiquid itself is always the real vanilla method.
"""
import os, sys, json, struct, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools"))
from hostio import Stream, run_host, bstr

HOST = os.path.join(HERE, "host")
OSX = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/MacOS/osx")
WORLD = os.path.join(HERE, "work", "seed42_liquid.wld")
OUT = os.path.join(HERE, "out")
WORLD_SEED = 42
AK = {"bool": 0, "i32": 1, "str": 11}
RK = {None: 255, "bool": 0, "i32": 1}

STATICS = [("Terraria.Liquid", f, "i32") for f in ("numLiquid", "wetCounter", "cycles", "curMaxLiquid", "stuckCount",
                                                   "stuckAmount", "panicCounter", "skipCount")] + \
          [("Terraria.Liquid", f, "bool") for f in ("quickFall", "quickSettle", "stuck", "panicMode")] + \
          [("Terraria.LiquidBuffer", "numLiquidBuffer", "i32")]


class LStream(Stream):
    def callm2s(self, tag, typ, name, args, ret=None):
        b = bytes([52, 2]) + bstr(typ + ", TerrariaServer") + bstr(name) + bytes([len(args)])
        for k, v in args:
            b += bytes([AK[k]])
            b += struct.pack("<?", v) if k == "bool" else struct.pack("<i", v) if k == "i32" else bstr(v)
        self.b += b + bytes([RK[ret]])
        self.plan.append((tag, ("callm", ret, sum(1 for k, _ in args if k == "i32"))))

    def gets(self, tag, typ, field, kind):
        self.b += bytes([64]) + bstr(typ + ", TerrariaServer") + bstr(field) + bytes([{"bool": 0, "i32": 1}[kind]])
        self.plan.append((tag, "<?" if kind == "bool" else "<i"))

    def sets(self, typ, field, kind, value):
        self.b += bytes([75]) + bstr(typ + ", TerrariaServer") + bstr(field) + bytes([0 if kind == "bool" else 1])
        self.b += struct.pack("<?", value) if kind == "bool" else struct.pack("<i", value)

    def setliq(self, x, y, amount, ltype):
        self.b += bytes([80]) + struct.pack("<iiBB", x, y, amount, ltype)

    def dumpq(self, tag):
        self.b += bytes([81]); self.plan.append((tag, ("q",)))

    def dumplf(self, tag, x0, y0, x1, y1):
        self.b += bytes([82]) + struct.pack("<4i", x0, y0, x1, y1)
        self.plan.append((tag, ("raw", (x1 - x0 + 1) * (y1 - y0 + 1))))

    def rng(self, tag):
        for k in range(56):
            self.b += bytes([22, 9]) + bstr("SeedArray") + bytes([5]) + struct.pack("<i", k); self.plan.append((tag + ".s%d" % k, "<i"))

    def updone(self, i):
        self.b += bytes([83]) + struct.pack("<i", i)

    def decode(self, data):
        out, p = [], 0
        for tag, fmt in self.plan:
            if isinstance(fmt, tuple) and fmt[0] == "callm":
                ret, nb = fmt[1], fmt[2]; rv = None
                if ret == "i32": rv = struct.unpack_from("<i", data, p)[0]; p += 4
                elif ret == "bool": rv = bool(data[p]); p += 1
                back = list(struct.unpack_from("<%di" % nb, data, p)); p += 4 * nb
                out.append((tag, rv))
            elif isinstance(fmt, tuple) and fmt[0] == "q":
                n = struct.unpack_from("<i", data, p)[0]; p += 4
                q = [list(struct.unpack_from("<4i", data, p + 16 * i)) for i in range(n)]; p += 16 * n
                nb = struct.unpack_from("<i", data, p)[0]; p += 4
                bf = [list(struct.unpack_from("<2i", data, p + 8 * i)) for i in range(nb)]; p += 8 * nb
                out.append((tag, {"queue": q, "buffer": bf}))
            elif isinstance(fmt, tuple) and fmt[0] == "raw":
                out.append((tag, data[p:p + fmt[1]])); p += fmt[1]
            else:
                v = struct.unpack_from(fmt, data, p); p += struct.calcsize(fmt)
                out.append((tag, v[0] if len(v) == 1 else v))
        assert p == len(data), (p, len(data))
        return out


# ---------------------------------------------------------------- terrain
# ASCII legend (each char one tile; row 0 is the top of the map):
#   '.' air   '#' stone(1)   'd' dirt(0)   '=' wood platform(19)   'h' stone half brick
#   '1'..'4' stone slope 1..4 (Tile.slope)   'a' actuated stone (inActive)
#   liquids on air: 'w' water 255, 'L' lava 255, 'H' honey 255, 'S' shimmer 255
#   lowercase letters with explicit amounts are given separately in `amounts` {(col,row): (amount, type)}
TILECH = {"#": (1, 0, False, False), "d": (0, 0, False, False), "=": (19, 0, False, False), "h": (1, 0, True, False),
          "1": (1, 1, False, False), "2": (1, 2, False, False), "3": (1, 3, False, False), "4": (1, 4, False, False),
          "a": (1, 0, False, True)}
LIQCH = {"w": 0, "L": 1, "H": 2, "S": 3}


def parse_map(rows):
    tiles, liquids = {}, {}
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch in TILECH:
                t, sl, half, ina = TILECH[ch]
                tiles[(c, r)] = dict(type=t, slope=sl, half=half, inActive=ina)
            elif ch in LIQCH:
                liquids[(c, r)] = (255, LIQCH[ch])
            elif ch != ".":
                raise ValueError("bad map char %r" % ch)
    return tiles, liquids


def tiles_decode(raw, x0, y0, x1, y1):
    cells, k = {}, 0
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            t, fl, sl, liq, lt, fx, fy, w = struct.unpack_from("<HBBBBhhH", raw, k * 12); k += 1
            cells[(x, y)] = (t, fl, sl, liq, lt)
    return cells


def boot(s):
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.set_world(os.path.abspath(WORLD))
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.setf("Main", "netMode", "i32", 0)


def run_scenario(sc):
    """sc: dict(name, note, origin=(X,Y), map=[rows], amounts={(c,r):(amt,type)}, seed_order=list of (c,r) or None (row-major),
    seeding='addwater'|'bucket', ticks, cycles=7, curMaxLiquid=25000, quickSettle=False, margin=4)"""
    X0, Y0 = sc["origin"]; rows = sc["map"]; margin = sc.get("margin", 4)
    tiles, liquids = parse_map(rows)
    for k, v in sc.get("amounts", {}).items(): liquids[k] = v
    W, H = max(len(r) for r in rows), len(rows)
    bx0, by0, bx1, by1 = X0 - margin, Y0 - margin, X0 + W - 1 + margin, Y0 + H - 1 + margin
    s = LStream(); boot(s)
    s.callm2s("reinit", "Terraria.Liquid", "ReInit", [])
    s.sets("Terraria.LiquidBuffer", "numLiquidBuffer", "i32", 0)
    if sc.get("real"):
        bx0, by0, bx1, by1 = sc["real"]["box"]           # real seed42 terrain: no FILL, no synthetic tiles
        tiles, liquids = {}, {}
    else:
        s.fill(bx0, by0, bx1, by1)
    for (c, r), t in sorted(tiles.items()):
        s.tile(dict(x=X0 + c, y=Y0 + r, type=t["type"], active=True, halfBrick=t["half"], slope=t["slope"], inActive=t["inActive"]))
    for (c, r), (amt, lt) in sorted(liquids.items()):
        s.setliq(X0 + c, Y0 + r, amt, lt)
    # pre-seeding snapshot: terrain, liquids and the skip/checking flags the loaded world left behind
    s.dump_tiles("pre.tiles", bx0, by0, bx1, by1)
    s.dumplf("pre.lf", bx0, by0, bx1, by1)
    order = sc.get("seed_order") or sorted(liquids, key=lambda k: (k[1], k[0]))
    for (c, r) in order:
        if sc.get("real"):
            # mining a block: the cell becomes a fresh empty Tile, then the 3x3 TileFrame that KillTile ends with
            s.tile(dict(x=X0 + c, y=Y0 + r, type=0, active=False))
        if sc.get("seeding", "addwater") == "bucket":
            s.callm2s("seed", "Terraria.WorldGen", "SquareTileFrame", [("i32", X0 + c), ("i32", Y0 + r), ("bool", False)])
        else:
            s.callm2s("seed", "Terraria.Liquid", "AddWater", [("i32", X0 + c), ("i32", Y0 + r)])
    s.sets("Terraria.Liquid", "quickSettle", "bool", bool(sc.get("quickSettle", False)))
    s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateLiquid")])
    s.gets("underworld", "Terraria.Main", "maxTilesY", "i32")
    snap(s, "f0", bx0, by0, bx1, by1)
    for t in range(1, sc["ticks"] + 1):
        # Main.DoUpdate (client, gfxQuality fixed): Liquid.cycles / curMaxLiquid are rewritten every frame
        s.sets("Terraria.Liquid", "cycles", "i32", sc.get("cycles", 7))
        s.sets("Terraria.Liquid", "curMaxLiquid", "i32", sc.get("curMaxLiquid", 25000))
        if sc.get("quickSettle"):
            s.sets("Terraria.Liquid", "cycles", "i32", 1)
        s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateLiquid")])
        s.callm2s("ul", "Terraria.Liquid", "UpdateLiquid", [])
        snap(s, "f%d" % t, bx0, by0, bx1, by1)
    t0 = time.time()
    data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), sc["name"], s.end(), check=False)
    if not ok:
        raise SystemExit("host failed: %s\n%s" % (sc["name"], "\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:4000]))
    res = s.decode(data)
    for ext in (".cmd.bin", ".res.bin"):             # raw host I/O is large; the decoded JSON/CSV is kept
        try: os.remove(os.path.join(HERE, "work", sc["name"] + ext))
        except OSError: pass
    frames, cur = [], None
    for tag, v in res:
        if tag in ("reinit", "seed", "swap", "ul", "info"): continue
        if tag == "underworld": maxY = v; continue
        if tag == "pre.tiles": pre_tiles = tiles_decode(v, bx0, by0, bx1, by1); continue
        if tag == "pre.lf": pre_lf = v; continue
        f, _, key = tag.partition(".")
        idx = int(f[1:])
        if idx == len(frames): frames.append({"tick": idx, "statics": {}, "rng": {}})
        fr = frames[idx]
        if key == "q": fr["queue"], fr["buffer"] = v["queue"], v["buffer"]
        elif key == "tiles": fr["_tiles"] = tiles_decode(v, bx0, by0, bx1, by1)
        elif key == "lf": fr["_lf"] = v
        elif key.startswith("st."): fr["statics"][key[3:]] = v
        elif key.startswith("rng."): fr["rng"][key[4:]] = v
    out = dict(name=sc["name"], note=sc.get("note", ""), version="Terraria 1.4.5.8 TerrariaServer.exe (Mono, dedServ, netMode 0)",
               world="seed42_small.wld (private copy)", world_seed=WORLD_SEED, maxTilesY=maxY,
               box=[bx0, by0, bx1, by1], origin=[X0, Y0], map=rows,
               params=dict(cycles=sc.get("cycles", 7), curMaxLiquid=sc.get("curMaxLiquid", 25000),
                           quickSettle=bool(sc.get("quickSettle", False)), seeding=sc.get("seeding", "addwater"),
                           ticks=sc["ticks"]),
               seed_order=[[X0 + c, Y0 + r] for c, r in order], dig=bool(sc.get("real")), frames=[])
    k, pre = 0, []
    for x in range(bx0, bx1 + 1):
        for y in range(by0, by1 + 1):
            t, fl, sl, liq, lt = pre_tiles[(x, y)]
            if liq or fl & 1 or pre_lf[k]:
                pre.append([x, y, t, fl & 7, sl, liq, lt, pre_lf[k]])
            k += 1
    out["pre"] = sorted(pre, key=lambda c: (c[1], c[0]))    # same cell format as frames[*].cells
    for fr in frames:
        cells, lf = fr.pop("_tiles"), fr.pop("_lf")
        grid = []
        k = 0
        flags = {}
        for x in range(bx0, bx1 + 1):
            for y in range(by0, by1 + 1):
                flags[(x, y)] = lf[k]; k += 1
        if fr["tick"] == 0:
            terrain0 = {k: (t, fl & 7, sl) for k, (t, fl, sl, liq, lt) in cells.items()}
        for (x, y), (t, fl, sl, liq, lt) in sorted(cells.items(), key=lambda kv: (kv[0][1], kv[0][0])):
            # tick 0: every non-empty cell; later ticks: liquid, queue flags, or terrain changed since tick 0
            keep = (liq or fl & 1 or flags[(x, y)]) if fr["tick"] == 0 else \
                   (liq or flags[(x, y)] or terrain0[(x, y)] != (t, fl & 7, sl))
            if keep:
                grid.append([x, y, t, fl & 7, sl, liq, lt, flags[(x, y)]])
        edge = [c for c in grid if c[5] and (c[0] in (bx0, bx1) or c[1] in (by0, by1))]
        if edge: out.setdefault("box_edge_liquid_ticks", []).append(fr["tick"])
        seed = [fr["rng"]["s%d" % i] for i in range(56)]
        fr["rng"] = dict(seedHash=hashlib.sha256(json.dumps(seed).encode()).hexdigest()[:16], seed=seed)
        fr["cells"] = grid       # [x, y, type, flags(1 active,2 half,4 inActive), slope, liquid, liquidType, (skip | checking<<1)] nonempty only
        out["frames"].append(fr)
    out["host_seconds"] = round(time.time() - t0, 1)
    return out


def snap(s, tag, bx0, by0, bx1, by1):
    s.dumpq(tag + ".q")
    s.dump_tiles(tag + ".tiles", bx0, by0, bx1, by1)
    s.dumplf(tag + ".lf", bx0, by0, bx1, by1)
    for typ, f, k in STATICS:
        s.gets(tag + ".st." + f, typ, f, k)
    s.rng(tag + ".rng")


def write_outputs(out):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, out["name"] + ".json")
    with open(p, "w") as f:
        json.dump(out, f, separators=(",", ":"))
    with open(os.path.join(OUT, out["name"] + ".csv"), "w") as f:
        f.write("tick,x,y,type,flags,slope,liquid,liquidType,skip,checking\n")
        for fr in out["frames"]:
            for x, y, t, fl, sl, liq, lt, sk in fr["cells"]:
                f.write("%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n" % (fr["tick"], x, y, t, fl, sl, liq, lt, sk & 1, sk >> 1 & 1))
    with open(os.path.join(OUT, out["name"] + ".queue.csv"), "w") as f:
        f.write("tick,kind,slot,x,y,kill,delay\n")
        for fr in out["frames"]:
            for i, (x, y, k, d) in enumerate(fr["queue"]):
                f.write("%d,queue,%d,%d,%d,%d,%d\n" % (fr["tick"], i, x, y, k, d))
            for i, (x, y) in enumerate(fr["buffer"]):
                f.write("%d,buffer,%d,%d,%d,,\n" % (fr["tick"], i, x, y))
    return p
