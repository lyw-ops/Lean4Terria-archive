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
AK.setdefault("null", 9)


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
    def regset(self, field, kind, value):
        self.b += bytes([89, 0 if kind == "bool" else 1]) + bstr(field) + (struct.pack("<?", value) if kind == "bool" else struct.pack("<i", value))
    def dumptiles(self, tag, x0, y0, x1, y1):
        """op 50: per cell (column-major) u16 type, u8 flags (1 active, 2 half, 4 inActive, 128 null), u8 slope,
        u8 liquid, u8 liquidType, i16 frameX, i16 frameY, u16 wall"""
        self.b += bytes([50]) + struct.pack("<iiii", x0, y0, x1, y1)
        self.plan.append((tag, ("raw", 12 * (x1 - x0 + 1) * (y1 - y0 + 1))))
    def player_reg(self):
        self.sf2reg("Terraria.Main", "player"); self.regidx(blib.WHO)
    def set_slot(self, path, j, item, stack):
        """path: list of ('sf', type, field) / ('f', field) / ('i', index) steps to an Item[]; slot j := item x stack"""
        for step in path:
            if step[0] == "sf": self.sf2reg(step[1], step[2])
            elif step[0] == "f": self.regf(step[1])
            elif step[0] == "i": self.regidx(step[1])
        self.regidx(j)
        self.callm2("x", "reg", "SetDefaults", [("i32", item), ("null", None)])
        self.regset("stack", "i32", stack)
    def newuninit(self, aq): self.b += bytes([90]) + bstr(aq)
    def save(self, k): self.b += bytes([91, k])
    def load(self, k): self.b += bytes([92, k])
    def regsetobj(self, field, k): self.b += bytes([93]) + bstr(field) + bytes([k])
    def newarr(self, aq, n): self.b += bytes([94]) + bstr(aq) + struct.pack("<i", n)
    def arrsetobj(self, i, k): self.b += bytes([95]) + struct.pack("<i", i) + bytes([k])
    def sfsetobj(self, aq, field, k): self.b += bytes([96]) + bstr(aq) + bstr(field) + bytes([k])
    def newobjnp(self, aq, arg): self.b += bytes([97]) + bstr(aq) + bstr(arg)
    def combat_font_stub(self):
        """FontAssets.CombatText[0..1] := Asset<DynamicSpriteFont> holding a glyph-less font (MeasureString gives (0, 0)):
        lets CombatText.NewText run its real code (incl. its Main.rand draws) on the dedicated host."""
        F = "ReLogic.Graphics.DynamicSpriteFont, ReLogic"; D = "ReLogic.Graphics.DynamicSpriteFont+SpriteCharacterData, ReLogic"
        self.newuninit(D); self.save(1)                                  # default character data (all zero)
        self.newarr(D, 0); self.save(2)                                  # no glyphs
        self.newuninit(F); self.regsetobj("_spriteCharacters", 2); self.regsetobj("_defaultCharacterData", 1); self.save(3)
        self.newobjnp("ReLogic.Content.Asset`1[[%s]], ReLogic" % F, "CombatTextStub"); self.regsetobj("<Value>k__BackingField", 3); self.save(4)
        self.newarr("ReLogic.Content.Asset`1[[%s]], ReLogic" % F, 2); self.arrsetobj(0, 4); self.arrsetobj(1, 4); self.save(5)
        self.sfsetobj("Terraria.GameContent.FontAssets, TerrariaServer", "CombatText", 5)
