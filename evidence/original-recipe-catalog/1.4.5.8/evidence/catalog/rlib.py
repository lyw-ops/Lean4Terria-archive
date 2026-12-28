"""Recipe-catalog probe library: BStream (blib) plus register ops and the reflective dump op 88.

DUMPREG tags (tools/build_host.py, DumpObj): 0 null, 1 bool, 2 i32, 3 u8, 4 i16, 5 f32, 6 string,
7 Item (type, stack, prefix), 8 delegate result, 9 enumerable (elements, then 255), 10 too deep (type name),
11 object (type name, n fields, n x (name, value)).  Decoded to Python: Item -> {"$item": [type, stack, prefix]},
object -> {"$type": name, field: value, ...} (field order kept), enumerable -> list, delegate -> its value.
"""
import os, sys, struct
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, "tools"))
import blib
from blib import BStream, load_replica
from plrlib import bstr, RK, AK


def rstr(data, p):
    n = 0; sh = 0
    while True:
        b = data[p]; p += 1; n |= (b & 0x7F) << sh; sh += 7
        if not b & 0x80: break
    return data[p:p + n].decode("utf-8"), p + n


def parse_obj(data, p):
    t = data[p]; p += 1
    if t == 0: return None, p
    if t == 1: return bool(data[p]), p + 1
    if t == 2: return struct.unpack_from("<i", data, p)[0], p + 4
    if t == 3: return data[p], p + 1
    if t == 4: return struct.unpack_from("<h", data, p)[0], p + 2
    if t == 5: return struct.unpack_from("<f", data, p)[0], p + 4
    if t == 6: return rstr(data, p)
    if t == 7:
        ty, st = struct.unpack_from("<ii", data, p); return {"$item": [ty, st, data[p + 8]]}, p + 9
    if t == 8: return parse_obj(data, p)
    if t == 9:
        out = []
        while data[p] != 255:
            v, p = parse_obj(data, p); out.append(v)
        return out, p + 1
    if t == 10:
        s, p = rstr(data, p); return {"$deep": s}, p
    if t == 11:
        name, p = rstr(data, p)
        n = struct.unpack_from("<i", data, p)[0]; p += 4
        o = {"$type": name}
        for _ in range(n):
            f, p = rstr(data, p); v, p = parse_obj(data, p); o[f] = v
        return o, p
    raise ValueError("tag %d at %d" % (t, p - 1))


class RStream(BStream):
    def sf2reg(self, typ, field):
        self.b += bytes([68]) + bstr(typ + ", TerrariaServer") + bstr(field)
    def regf(self, field):
        self.b += bytes([69]) + bstr(field)
    def recipe2reg(self, i):
        self.b += bytes([70]) + struct.pack("<i", i)
    def regidx(self, i):
        self.b += bytes([76]) + struct.pack("<i", i)
    def dumpreg(self, tag):
        self.b += bytes([88]); self.plan.append((tag, ("obj",)))
    def setlang_en(self):
        self.callm2("setlang", "sfield", "SetLanguage", [("i32", 1)], static_type="Terraria.Localization.LanguageManager",
                    static_field="Instance")
