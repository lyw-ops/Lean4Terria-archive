"""Vanilla 1.4.5.8 .plr fixtures through the private host (game assemblies read-only, Program.SavePath = scratch)."""
import os, struct, hashlib, shutil, json
from savelib import *
from hostio import KIND
FMT["str"] = None
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.path.join(HERE, "work"); os.makedirs(WORK, exist_ok=True)
RK.update({"str": 7, "reg": 20, "player": 21})
AK.update({"reg": 12, "player": 13})
KIND["str"] = 7

class PlrStream(SStream):
    def callm2(self, tag, target, name, args, ret=None, static_type=None, static_field=None):
        b = bytes([52, {"player": 0, "static": 2, "item0": 4, "hitTile": 5, "maininst": 7, "reg": 10, "sfield": 11}[target]])
        if target == "static": b += bstr(static_type + ", TerrariaServer")
        if target == "sfield": b += bstr(static_type + ", TerrariaServer") + bstr(static_field)
        b += bstr(name) + bytes([len(args)])
        for k, v in args:
            b += bytes([AK[k]])
            if k == "bool": b += struct.pack("<?", v)
            elif k == "i32": b += struct.pack("<i", v)
            elif k == "f32": b += struct.pack("<f", v)
            elif k == "str": b += bstr(v)
            elif k == "tile": b += struct.pack("<ii", *v)      # bank-removal round: Main.tile[x, y] argument
        b += bytes([RK[ret]])
        self.b += b
        self.plan.append((tag, ("callm2", ret, sum(1 for k, _ in args if k == "i32"))))
    def setstr(self, target, name, value):
        self.b += bytes([21, TARGET[target]]) + bstr(name) + bytes([7]) + bstr(value)
    def getstr(self, tag, target, name):
        self.b += bytes([22, TARGET[target]]) + bstr(name) + bytes([7]); self.plan.append((tag, ("str",)))
    def arrlen(self, tag, target, name):
        self.b += bytes([65, TARGET[target]]) + bstr(name); self.plan.append((tag, "<i"))
    def invprefix(self, tag, slot, pre):
        self.b += bytes([66]) + struct.pack("<ii", slot, pre); self.plan.append((tag, "<?"))
    def dumpinv(self, tag):
        self.b += bytes([61]); self.plan.append((tag, ("inv3",)))
    def decode(self, data):
        out, p = [], 0
        def rstr(p):
            n = 0; sh = 0
            while True:
                b = data[p]; p += 1; n |= (b & 0x7F) << sh; sh += 7
                if not b & 0x80: break
            return data[p:p + n].decode("utf-8"), p + n
        for tag, fmt in self.plan:
            if isinstance(fmt, tuple) and fmt[0] == "callm2":
                ret, nback = fmt[1], fmt[2]; rv = None
                if ret == "str": rv, p = rstr(p)
                elif ret in ("reg", "player", None): pass
                else: rv = struct.unpack_from(FMT[ret], data, p)[0]; p += struct.calcsize(FMT[ret])
                back = list(struct.unpack_from("<%di" % nback, data, p)); p += 4 * nback
                out.append((tag, {"ret": rv, "args_after": back}))
            elif isinstance(fmt, tuple) and fmt[0] == "str":
                v, p = rstr(p); out.append((tag, v))
            elif isinstance(fmt, tuple) and fmt[0] == "chestlist":
                n = struct.unpack_from("<i", data, p)[0]; p += 4; v = []
                for i in range(n):
                    a, b, x, y = struct.unpack_from("<i?ii", data, p); p += 13; v.append(dict(index=a, bankChest=b, x=x, y=y))
                out.append((tag, v))
            elif isinstance(fmt, tuple) and fmt[0] == "inv3":
                n = struct.unpack_from("<i", data, p)[0]; p += 4
                v = []
                for i in range(n):
                    t, st, pr = struct.unpack_from("<iiB", data, p); p += 9; v.append((t, st, pr))
                out.append((tag, v))
            elif isinstance(fmt, tuple) and fmt[0] in ("callm", "items"):
                import droplib
                q = droplib._consumed(fmt, data, p); sub = MStream(); sub.plan = [(tag, fmt)]
                out.extend(sub.decode(data[p:p + q])); p += q
            elif isinstance(fmt, tuple) and fmt[0] in ("raw", "arr"):
                q = plan_size(fmt, data, p); sub = Stream(); sub.plan = [(tag, fmt)]
                out.extend(sub.decode(data[p:p + q])); p += q
            elif isinstance(fmt, tuple) and fmt[0] == "snap":
                sub = Stream(); sub.plan = [(tag, fmt)]; n = plan_size(fmt, data, p)
                out.extend(sub.decode(data[p:p + n])); p += n
            else:
                n = struct.calcsize(fmt); v = struct.unpack_from(fmt, data, p); p += n
                out.append((tag, v[0] if len(v) == 1 else v))
        assert p == len(data), (p, len(data))
        return out

def host_base(s, world=None):
    s.info()
    s.setf("Main", "dedServ", "bool", True)
    s.new_main()
    s.callstatic("Terraria.Lang", "InitializeLegacyLocalization")
    s.callmain("Initialize")
    if world:
        s.set_world(os.path.abspath(world)); s.callstatic("Terraria.WorldGen", "serverLoadWorldCallBack")
        s.setf("Main", "netMode", "i32", 0)
    client_init(s)

PF = [("difficulty", "u8"), ("statLife", "i32"), ("statLifeMax", "i32"), ("statMana", "i32"), ("statManaMax", "i32"),
      ("hair", "i32"), ("hairDye", "u8"), ("skinVariant", "i32"), ("dead", "bool"), ("respawnTimer", "i32"),
      ("team", "i32"), ("loadStatus", "i32"), ("extraAccessory", "bool"), ("numberOfDeathsPVE", "i32"), ("CurrentLoadoutIndex", "i32"),
      ("voiceVariant", "i32"), ("voicePitchOffset", "f32"), ("SpawnX", "i32"), ("SpawnY", "i32")]

def snap_player(s, tag):
    s.getstr(tag + ".name", "player", "name")
    for n, k in PF:
        try_kind = k
        s.getf(tag + "." + n, "player", n, try_kind)
    s.dumpinv(tag + ".inventory")
    for f in ("inventory", "armor", "dye", "miscEquips", "miscDyes", "buffType", "spX", "hideInfo", "builderAccStatus", "Loadouts"):
        s.arrlen(tag + ".len." + f, "player", f)
    for i in range(3):
        s.getf_idx(tag + ".spX%d" % i, "player", "spX", i); s.getf_idx(tag + ".spY%d" % i, "player", "spY", i); s.getf_idx(tag + ".spI%d" % i, "player", "spI", i)

def collect(res):
    out = {}
    for tag, v in res:
        if "." in tag:
            head, rest = tag.split(".", 1)
            out.setdefault(head, {})[rest] = v
        else:
            out[tag] = v
    return out

def run_named(name, s):
    os.makedirs(os.path.join(HERE, name + ".save", "Players"), exist_ok=True)   # the client creates Main.PlayerPath at start-up
    data, log, ok = run_host(HOST, OSX, HERE, name, s.end(), check=False)
    if not ok:
        raise SystemExit("host failed: %s\n%s" % (name, "\n".join(l for l in log.splitlines() if "Exception" in l or l.strip().startswith("at "))[:3000]))
    return s.decode(data), log
