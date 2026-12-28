"""Vanilla 1.4.5.8 bucket probe: the real local-player Player.Update(1) (ItemCheck -> ItemCheck_UseBuckets) on a
private seed42 copy, with the liquid update of WorldGen.UpdateWorld every second frame.

Run (one host process per scenario):
  load   : as the integration probe — a first clock-seeded load, then the WorldFile.LoadWorld liquid tail replayed
           with Main.rand = new UnifiedRandom(LOADER_SEED) (Lean: Runtime.load with the same seed).
  client : client-only stubs (view matrix, achievements, showItemText off), MapHelper.Initialize, local player 1
           (new Player, Classic), spawned, then placed; inventory / mouse item set; Liquid.skipCount = 0.
  arena  : optional controlled area (FILL fresh tiles, SETTILE, SETLIQ) — no AddWater, as Lean.
  frame  : SwapRandom("UpdatePlayers"); PlayerInput key status + Main.mouseX/Y (screenPosition 0);
           player.Update(1); SwapRandom("UpdateItems"); UpdateWorld_Items; DoDraw: player.mouseInterface = false;
           Main.DoUpdate statics (Liquid.cycles 7, curMaxLiquid 25000); WorldGen.UpdateWorld liquid part
           (skipCount++, > 1: SwapRandom("UpdateLiquid"), Liquid.UpdateLiquid(), skipCount = 0);
           snapshot: player fields, selectedItem, inventory, mouse item, world items, liquid queue/buffer,
           world-wide changed cells (op 85), Main.rand SeedArray after the player and after the liquid stage.
"""
import os, sys, struct, json, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
from craftlib import CStream, KEYS
from plrlib import bstr
from droplib import client_init
from hostio import run_host
import rec

HOST = os.path.join(HERE, "host")
OSX = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/MacOS/osx")
WORLD = os.path.join(HERE, "work", "seed42_recipes.wld")
LOADER_SEED = 20261117
WHO = 1
PF = [("position", "vec2"), ("velocity", "vec2"), ("itemAnimation", "i32"), ("itemTime", "i32"), ("itemAnimationMax", "i32"),
      ("itemTimeMax", "i32"), ("controlUseItem", "bool"), ("releaseUseItem", "bool"), ("controlUseTile", "bool"),
      ("tileTargetX", "i32"), ("tileTargetY", "i32"), ("direction", "i32"), ("mouseInterface", "bool"), ("noBuilding", "bool"),
      ("cursorItemIconEnabled", "bool"), ("width", "i32"), ("height", "i32")]
TILECH = {"#": (1, 0, False), "d": (0, 0, False), "=": (19, 0, False), "h": (1, 0, True), "g": (546, 0, False),
          "1": (1, 1, False), "2": (1, 2, False)}
LIQCH = {"w": 0, "L": 1, "H": 2, "S": 3}


class BStream(CStream):
    def callm2s(self, tag, typ, name, args, ret=None):
        AK = {"bool": 0, "i32": 1, "str": 11}
        b = bytes([52, 2]) + bstr(typ + ", TerrariaServer") + bstr(name) + bytes([len(args)])
        for k, v in args:
            b += bytes([AK[k]]) + (struct.pack("<?", v) if k == "bool" else struct.pack("<i", v) if k == "i32" else bstr(v))
        self.b += b + bytes([{None: 255, "bool": 0, "i32": 1}[ret]])
        self.plan.append((tag, ("callm2", ret, sum(1 for k, _ in args if k == "i32"))))
    def sets(self, typ, field, kind, value):
        self.b += bytes([75]) + bstr(typ + ", TerrariaServer") + bstr(field) + bytes([0 if kind == "bool" else 1])
        self.b += struct.pack("<?", value) if kind == "bool" else struct.pack("<i", value)
    def gets(self, tag, typ, field, kind):
        self.b += bytes([64]) + bstr(typ + ", TerrariaServer") + bstr(field) + bytes([{"bool": 0, "i32": 1}[kind]])
        self.plan.append((tag, "<?" if kind == "bool" else "<i"))
    def setliq(self, x, y, amount, ltype):
        self.b += bytes([80]) + struct.pack("<iiBB", x, y, amount, ltype)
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
    def seedrand(self, n):
        self.b += bytes([57]) + struct.pack("<i", n)
    def seedarr(self, tag):
        for k in range(56):
            self.b += bytes([22, 9]) + bstr("SeedArray") + bytes([5]) + struct.pack("<i", k); self.plan.append(("%s.s%d" % (tag, k), "<i"))
    def decode(self, data):
        out, p = [], 0
        def rstr(p):
            n = 0; sh = 0
            while True:
                b = data[p]; p += 1; n |= (b & 0x7F) << sh; sh += 7
                if not b & 0x80: break
            return data[p:p + n].decode("utf-8"), p + n
        for tag, fmt in self.plan:
            k = fmt[0] if isinstance(fmt, tuple) else None
            if k == "raw":
                out.append((tag, data[p:p + fmt[1]])); p += fmt[1]
            elif k == "obj":
                from rlib import parse_obj
                v, p = parse_obj(data, p); out.append((tag, v))
            elif k in ("callm", "callm2"):
                ret, nb = fmt[1], fmt[2]; rv = None
                if ret == "str": rv, p = rstr(p)
                elif ret in ("i32",): rv = struct.unpack_from("<i", data, p)[0]; p += 4
                elif ret == "bool": rv = bool(data[p]); p += 1
                elif ret == "f32": rv = struct.unpack_from("<f", data, p)[0]; p += 4
                p += 4 * nb; out.append((tag, rv))
            elif k == "q":
                n = struct.unpack_from("<i", data, p)[0]; p += 4
                q = list(struct.unpack_from("<%di" % (4 * n), data, p)); p += 16 * n
                nb = struct.unpack_from("<i", data, p)[0]; p += 4
                bf = list(struct.unpack_from("<%di" % (2 * nb), data, p)); p += 8 * nb
                out.append((tag, (q, bf)))
            elif k == "cells":
                cells = []
                while True:
                    x = struct.unpack_from("<i", data, p)[0]
                    if x < 0: p += 4; break
                    cells.append(list(struct.unpack_from("<iii", data, p))); p += 12
                out.append((tag, cells))
            elif k == "inv3":
                n = struct.unpack_from("<i", data, p)[0]; p += 4
                v = []
                for i in range(n):
                    t, st, pr = struct.unpack_from("<iiB", data, p); p += 9; v.append((t, st, pr))
                out.append((tag, v))
            elif k == "items":
                lst = []
                while True:
                    i = struct.unpack_from("<i", data, p)[0]; p += 4
                    if i < 0: break
                    t, n = struct.unpack_from("<ii", data, p); p += 8; lst.append([i, t, n])
                out.append((tag, lst))
            elif k == "snap":
                st = {}
                for target, name, kind in fmt[1]:
                    f = {"bool": "<?", "i32": "<i", "f32": "<f", "u8": "<B", "vec2": "<ff"}[kind]
                    v = struct.unpack_from(f, data, p); p += struct.calcsize(f)
                    st[name] = list(v) if kind == "vec2" else v[0]
                    if kind == "vec2": st[name + "_bits"] = ["0x%08x" % struct.unpack("<I", struct.pack("<f", c))[0] for c in v]
                out.append((tag, st))
            elif k == "str":
                v, p = rstr(p); out.append((tag, v))
            else:
                v = struct.unpack_from(fmt, data, p); p += struct.calcsize(fmt)
                out.append((tag, v[0] if len(v) == 1 else v))
        assert p == len(data), (p, len(data))
        return out


def load_replica(s):
    """intlib.boot + the LoadWorld liquid tail with the fixed loader seed (see integration REPORT)."""
    s.info(); s.setf("Main", "dedServ", "bool", True); s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization"); s.callmain("Initialize")
    s.sets("Terraria.Liquid", "cycles", "i32", 7); s.sets("Terraria.Liquid", "curMaxLiquid", "i32", 25000)
    s.set_world(os.path.abspath(WORLD)); s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.setf("Main", "netMode", "i32", 0)
    for f, v in (("cycles", 7), ("curMaxLiquid", 25000), ("wetCounter", 0), ("stuckCount", 0), ("stuckAmount", 0),
                 ("panicCounter", 0), ("skipCount", 0)):
        s.sets("Terraria.Liquid", f, "i32", v)
    for f in ("quickSettle", "quickFall", "stuck", "panicMode"): s.sets("Terraria.Liquid", f, "bool", False)
    s.loadv2("loadv2", os.path.abspath(WORLD))
    for m in ("CheckSavedOreTiers", "ConvertOldTileEntities", "ClearTempTiles"): s.callm2s("x", "Terraria.IO.WorldFile", m, [])
    s.sets("Terraria.WorldGen", "isGeneratingOrLoadingWorld", "bool", True)
    s.sets("Terraria.WorldBuilding.GenVars", "waterLine", "i32", 1200)
    s.seedrand(LOADER_SEED)
    s.callm2s("x", "Terraria.Liquid", "QuickWater", [("i32", 2), ("i32", -1), ("i32", -1)])
    s.callm2s("x", "Terraria.WorldGen", "WaterCheck", [])
    s.sets("Terraria.Liquid", "quickSettle", "bool", True); s.settle("settle")
    s.sets("Terraria.Liquid", "quickSettle", "bool", False)
    s.callm2s("x", "Terraria.WorldGen", "WaterCheck", [])
    s.sets("Terraria.WorldGen", "isGeneratingOrLoadingWorld", "bool", False)
    s.sets("Terraria.Liquid", "skipCount", "i32", 0)


def parse_arena(sc):
    """sc["arena"] = dict(origin=(x, y), map=[rows], amounts={(c, r): (amount, type)}, margin=2)"""
    a = sc.get("arena")
    if not a: return None
    X0, Y0 = a["origin"]; rows = a["map"]; m = a.get("margin", 2)
    tiles, liquids = {}, {}
    for r, line in enumerate(rows):
        for c, ch in enumerate(line):
            if ch in TILECH: tiles[(X0 + c, Y0 + r)] = TILECH[ch]
            elif ch in LIQCH: liquids[(X0 + c, Y0 + r)] = (255, LIQCH[ch])
            elif ch not in ".P": raise ValueError(ch)
    for (c, r), v in a.get("amounts", {}).items(): liquids[(X0 + c, Y0 + r)] = v
    W = max(len(r) for r in rows)
    return dict(box=(X0 - m, Y0 - m, X0 + W - 1 + m, Y0 + len(rows) - 1 + m), tiles=tiles, liquids=liquids)


def run_scenario(sc):
    """sc: name, stand (tile x of the player's left edge), floor (tile y the feet rest on), inv [(slot, type, stack)],
    mouse (type, stack) or None, arena (optional), settle (frames with no input), frames: [(n, keys, mouse_tile)]"""
    s = BStream(); load_replica(s)
    client_init(s)
    s.callstatic("Terraria.Map.MapHelper", "Initialize")
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True); s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    ar = parse_arena(sc)
    if ar:
        s.fill(*ar["box"])
        for (x, y), (t, sl, half) in sorted(ar["tiles"].items()):
            s.tile(dict(x=x, y=y, type=t, active=True, halfBrick=half, slope=sl))
        for (x, y), (amt, lt) in sorted(ar["liquids"].items()): s.setliq(x, y, amt, lt)
    px, py = sc["stand"] * 16.0, sc["floor"] * 16.0 - 42.0
    s.setf("player", "position", "vec2", (px, py)); s.setf("player", "velocity", "vec2", (0.0, 0.0))
    s.setf("player", "fallStart", "i32", int(py / 16)); s.setf("player", "oldPosition", "vec2", (px, py))
    for slot, item, n in sc.get("inv", []): s.setinv(slot, item, n)
    if sc.get("mouse"): s.setmouse(*sc["mouse"])
    if sc.get("inventory_open"): s.setf("Main", "playerInventory", "bool", True)
    s.snapworld("w0", False)
    s.dumpinv("inv0"); s.mouseitem("mouse0")
    s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdatePlayers")]); s.seedarr("players0")
    s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateItems")]); s.seedarr("items0")
    s.defsnap([("player", a, k) for a, k in PF])
    plan, skip, t = [], 0, 0
    frames = [(sc.get("settle", 20), (), None)] + sc["frames"]
    for n, keys, mouse in frames:
        for _ in range(n):
            t += 1
            s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdatePlayers")])
            s.keys(set(keys)); s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
            if mouse:
                s.setf("Main", "mouseX", "i32", mouse[0] * 16 + 8); s.setf("Main", "mouseY", "i32", mouse[1] * 16 + 8)
            s.calli("Update", WHO)
            s.snap("t%d.p" % t)
            s.callm2("t%d.sel" % t, "player", "get_selectedItem", [], ret="i32")
            s.seedarr("t%d.players" % t)
            s.dumpinv("t%d.inv" % t); s.mouseitem("t%d.mouse" % t)
            s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateItems")])
            s.callm("ui", "maininst", "UpdateWorld_Items", [])
            s.items("t%d.items" % t)
            s.setf("player", "mouseInterface", "bool", False)
            s.sets("Terraria.Liquid", "cycles", "i32", 7); s.sets("Terraria.Liquid", "curMaxLiquid", "i32", 25000)
            skip += 1
            ran = skip > 1
            if ran:
                skip = 0
                s.callm2s("swap", "Terraria.Main", "SwapRandom", [("str", "UpdateLiquid")])
                s.callm2s("ul", "Terraria.Liquid", "UpdateLiquid", [])
                s.seedarr("t%d.liquid" % t)
            s.dumpq("t%d.q" % t); s.diffworld("t%d.cells" % t)
            plan.append(dict(t=t, keys=sorted(keys), mouse=list(mouse) if mouse else None, liquid=ran))
    t0 = time.time()
    data, log, ok = run_host(HOST, OSX, os.path.join(HERE, "work"), sc["name"], s.end(), check=False)
    for ext in (".cmd.bin", ".res.bin"):
        try: os.remove(os.path.join(HERE, "work", sc["name"] + ext))
        except OSError: pass
    if not ok:
        raise SystemExit("host failed: %s\n%s" % (sc["name"], "\n".join(l for l in log.splitlines() if "xception" in l or l.strip().startswith("at "))[:4000]))
    by = {}
    for tag, v in s.decode(data): by[tag] = v
    seed = lambda p: [by["%s.s%d" % (p, i)] for i in range(56)]
    out = dict(name=sc["name"], note=sc.get("note", ""), loader_seed=LOADER_SEED, world_seed=42, stand=sc["stand"], floor=sc["floor"],
               inv=sc.get("inv", []), mouse=sc.get("mouse"), arena=ar and dict(box=ar["box"],
               tiles=[[x, y, t, sl, h] for (x, y), (t, sl, h) in sorted(ar["tiles"].items())],
               liquids=[[x, y, a, l] for (x, y), (a, l) in sorted(ar["liquids"].items())]),
               inv0=[[i, a, b] for i, (a, b, c) in enumerate(by["inv0"]) if a], mouse0=list(by["mouse0"]), frames=[])
    pl, il, ip = seed("players0"), 0, 0
    lq = rec.net_seed(42); lqi = 0
    for fr in plan:
        t = fr["t"]
        cur = seed("t%d.players" % t); n, il = rec.draws(il, pl, cur); pl = cur
        f = dict(fr, player=by["t%d.p" % t], selected=by["t%d.sel" % t],
                 inv=[[i, a, b] for i, (a, b, c) in enumerate(by["t%d.inv" % t]) if a and b], mouse=list(by["t%d.mouse" % t]),
                 items=by["t%d.items" % t], queue=by["t%d.q" % t][0], buffer=by["t%d.q" % t][1], cells=by["t%d.cells" % t],
                 player_draws=n)
        if fr["liquid"]:
            cur = seed("t%d.liquid" % t); n2, lqi = rec.draws(lqi, lq, cur); lq = cur; f["liquid_draws"] = n2
        out["frames"].append(f)
    out["host_seconds"] = round(time.time() - t0, 1)
    return out
