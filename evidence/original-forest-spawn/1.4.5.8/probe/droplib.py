import struct
from framelib import *
TARGET.update({"maininst": 7, "witem": 8})

class DStream(FStream):
    def newinto(self, aqtype, target, field):
        self.b += bytes([59]) + bstr(aqtype + ", TerrariaServer") + bytes([TARGET[target]]) + bstr(field)
    def snapi(self, tag, index):
        self.b += bytes([60]) + struct.pack("<i", index); self.plan.append((tag, ("snap", tuple(self.snap_fields))))
    def dumpinv(self, tag):
        self.b += bytes([61]); self.plan.append((tag, ("inv",)))
    def setinv(self, slot, typ, stack):
        self.b += bytes([62]) + struct.pack("<iii", slot, typ, stack)
    def swap(self, name):
        self.callm("swap", "static", "SwapRandom", [("str", name)], static_type="Terraria.Main")
    def decode(self, data):
        # expand "inv" entries, delegate the rest
        out, p = [], 0
        for tag, fmt in self.plan:
            if isinstance(fmt, tuple) and fmt[0] == "inv":
                n = struct.unpack_from("<i", data, p)[0]; p += 4
                v = [struct.unpack_from("<ii", data, p + 8 * i) for i in range(n)]; p += 8 * n
                out.append((tag, v))
            else:
                sub = MStream(); sub.plan = [(tag, fmt)]
                if isinstance(fmt, tuple) and fmt[0] in ("callm", "items"):
                    # sizes need parsing; reuse MStream.decode on the tail and count consumed bytes
                    q = _consumed(fmt, data, p)
                else:
                    q = plan_size(fmt, data, p)
                out.extend(sub.decode(data[p:p + q])); p += q
        assert p == len(data), (p, len(data))
        return out

def _consumed(fmt, data, p):
    if fmt[0] == "callm":
        ret, nback = fmt[1], fmt[2]
        return (struct.calcsize(FMT[ret]) if ret else 0) + 4 * nback
    q = p
    while True:
        i = struct.unpack_from("<i", data, q)[0]; q += 4
        if i < 0: return q - p
        q += 8

def client_init(s):
    """Client-only objects a local-player Update touches on a dedicated server build."""
    view_matrix(s)
    s.newinto("Terraria.Achievements.AchievementManager", "maininst", "_achievements")
    s.callstatic("Terraria.Initializers.AchievementInitializer", "Load")
    s.setf("Main", "showItemText", "bool", False)   # vanilla "item text" setting; PopupText.NewText needs client fonts, uses no RNG
