import os, sys, struct, hashlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from hostio import Stream, run_host, bstr, FMT, TARGET
TARGET.update({"item0": 4, "hitTile": 5, "view": 6})
SP = os.path.dirname(os.path.abspath(__file__))
HOST = os.path.join(SP, os.environ.get("PROBE_HOST", "host"))
OSX = os.path.expanduser("~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app/Contents/MacOS/osx")
WORLD = os.path.join(SP, "seed42_small.wld")
WHO = 1
AK = {"bool": 0, "i32": 1, "f32": 2, "tile": 7, "hit": 8, "null": 9, "item0": 10, "str": 11}
RK = {None: 255, "bool": 0, "i32": 1, "f32": 2}

class MStream(Stream):
    def callm(self, tag, target, name, args, ret=None, static_type=None):
        """args: list of (kind, value). ret: result kind. i32 args are written back after the call."""
        b = bytes([52, {"player": 0, "static": 2, "item0": 4, "hitTile": 5, "maininst": 7}[target]])
        if target == "static":
            b += bstr(static_type + ", TerrariaServer")
        b += bstr(name) + bytes([len(args)])
        for k, v in args:
            b += bytes([AK[k]])
            if k == "bool": b += struct.pack("<?", v)
            elif k == "i32": b += struct.pack("<i", v)
            elif k == "f32": b += struct.pack("<f", v)
            elif k == "tile": b += struct.pack("<ii", *v)
            elif k == "str": b += bstr(v)
        b += bytes([RK[ret]])
        self.b += b
        nback = sum(1 for k, _ in args if k == "i32")
        self.plan.append((tag, ("callm", ret, nback)))

    def items(self, tag):
        self.b += bytes([53]); self.plan.append((tag, ("items",)))

    def clear_items(self):
        self.b += bytes([54])

    def decode(self, data):
        # split plan: handle custom entries, delegate others
        out, p = [], 0
        for tag, fmt in self.plan:
            if isinstance(fmt, tuple) and fmt[0] == "callm":
                ret, nback = fmt[1], fmt[2]
                rv = None
                if ret is not None:
                    f = FMT[ret]; rv = struct.unpack_from(f, data, p)[0]; p += struct.calcsize(f)
                back = list(struct.unpack_from("<%di" % nback, data, p)); p += 4 * nback
                out.append((tag, {"ret": rv, "args_after": back}))
            elif isinstance(fmt, tuple) and fmt[0] == "items":
                lst = []
                while True:
                    i = struct.unpack_from("<i", data, p)[0]; p += 4
                    if i < 0: break
                    t, s = struct.unpack_from("<ii", data, p); p += 8
                    lst.append({"slot": i, "type": t, "stack": s})
                out.append((tag, lst))
            else:
                sub = Stream(); sub.plan = [(tag, fmt)]
                n = plan_size(fmt, data, p)
                out.extend(sub.decode(data[p:p + n])); p += n
        assert p == len(data), (p, len(data))
        return out

def plan_size(fmt, data, p):
    if isinstance(fmt, tuple) and fmt[0] == "snap":
        return sum(struct.calcsize(FMT[k]) for _, _, k in fmt[1])
    if isinstance(fmt, tuple) and fmt[0] == "raw":
        return fmt[1]
    if isinstance(fmt, tuple) and fmt[0] == "arr":
        n = struct.unpack_from("<i", data, p)[0]
        return 4 + n * (1 if fmt[1] == "bool" else 4)
    return struct.calcsize(fmt)

def boot(s, world=WORLD):
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    s.set_world(os.path.abspath(world))
    s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
    s.setf("Main", "netMode", "i32", 0)

def view_matrix(s):
    """Main.GameViewMatrix = new SpriteViewMatrix(null) with _needsRebuild=false (identity, zero translation)."""
    s.b += bytes([55]); s.setf("view", "_needsRebuild", "bool", False); s.setf("view", "_overrideSystemViewport", "bool", True)

def new_miner(s, item=3509):
    s.new_player(); s.register(WHO)
    s.setf("player", "active", "bool", True)
    s.spawn(1)                       # spawned as a non-local player (local Spawn needs the camera/lighting)
    s.setf("Main", "myPlayer", "i32", WHO)
    s.callm("setdefaults", "item0", "SetDefaults", [("i32", item), ("null", None)])

def tiles_decode(raw, x0, y0, x1, y1):
    cells = {}
    k = 0
    for x in range(x0, x1 + 1):
        for y in range(y0, y1 + 1):
            t, fl, sl, liq, lt, fx, fy, w = struct.unpack_from("<HBBBBhhH", raw, k * 12); k += 1
            cells[(x, y)] = dict(type=t, active=bool(fl & 1), half=bool(fl & 2), inActive=bool(fl & 4), null=bool(fl & 128),
                                 slope=sl, liquid=liq, liquidType=lt, frameX=fx, frameY=fy, wall=w)
    return cells

def run(name, s, check=True):
    before = hashlib.sha256(open(WORLD, "rb").read()).hexdigest()
    data, log, ok = run_host(HOST, OSX, SP, name, s.end(), check=check)
    after = hashlib.sha256(open(WORLD, "rb").read()).hexdigest()
    assert before == after, "world copy changed!"
    return data, log, ok
