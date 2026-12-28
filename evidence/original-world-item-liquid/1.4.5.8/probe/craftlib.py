import os, struct, json
from treelib import *
HERE = os.path.dirname(os.path.abspath(__file__))
KEYS = ["MouseLeft", "MouseRight", "Up", "Down", "Left", "Right", "Jump", "Inventory", "Throw"] + ["Hotbar%d" % i for i in range(1, 11)]

class CStream(PlrStream):
    def keys(self, pressed):
        """write vanilla PlayerInput.Triggers.Current.KeyStatus[k] for the keys we drive (others untouched)"""
        self.b += bytes([68]) + bstr("Terraria.GameInput.PlayerInput, TerrariaServer") + bstr("Triggers")
        self.b += bytes([69]) + bstr("Current") + bytes([69]) + bstr("KeyStatus")
        for k in KEYS:
            self.callm2("ks", "reg", "set_Item", [("str", k), ("bool", k in pressed)])
    def recipe2reg(self, i): self.b += bytes([70]) + struct.pack("<i", i)
    def mouseitem(self, tag): self.b += bytes([71]); self.plan.append((tag, "<iiB"))
    def setmouse(self, t, n): self.b += bytes([72]) + struct.pack("<ii", t, n)
    def pboolat(self, tag, field, i): self.b += bytes([73]) + bstr(field) + struct.pack("<i", i); self.plan.append((tag, "<?"))

def setup_native(s, inv, stand=None, floor=None, world=None):
    """seed42 copy, local player 1 spawned (Classic, new), native input path (no isControlledByFilm)."""
    host_base(s, world or WORLD)
    s.callstatic("Terraria.Map.MapHelper", "Initialize")      # client start-up builds the map lookup tables (used by recipe tile names)
    bestiary_placeholder(s)
    s.setf("Main", "gameMenu", "bool", False)               # in a running client world Main.gameMenu is false (the server host leaves it true)
    s.callstatic("Terraria.Lighting", "Initialize")          # client start-up: lighting engines + Mode 3 (_activeEngine); AddLight is visual only
    s.new_player(); s.register(WHO); s.setf("player", "active", "bool", True); s.spawn(1)
    s.setf("Main", "myPlayer", "i32", WHO)
    for slot, item, n in inv: s.setinv(slot, item, n)
    if stand is not None:
        px, py = stand * 16.0, floor * 16.0 - 42.0
        s.setf("player", "position", "vec2", (px, py)); s.setf("player", "velocity", "vec2", (0.0, 0.0))
        s.setf("player", "fallStart", "i32", int(py / 16)); s.setf("player", "oldPosition", "vec2", (px, py))

def ntick(s, pressed, mouse_tile=None, inventory_open=None):
    s.swap("UpdatePlayers")
    s.keys(pressed)
    s.setf("Main", "screenPosition", "vec2", (0.0, 0.0))
    if mouse_tile and mouse_tile[0] == "px":          # exact screen pixel (screenPosition = 0, so world pixel)
        s.setf("Main", "mouseX", "i32", mouse_tile[1]); s.setf("Main", "mouseY", "i32", mouse_tile[2])
    elif mouse_tile:
        s.setf("Main", "mouseX", "i32", mouse_tile[0] * 16 + 8); s.setf("Main", "mouseY", "i32", mouse_tile[1] * 16 + 8)
    s.calli("Update", WHO)

def sets(s, aqtype, field, kind, value):
    """op 75: write a static field (kind bool / i32) of any TerrariaServer type"""
    s.b += bytes([75]) + bstr(aqtype + ", TerrariaServer") + bstr(field) + bytes([0 if kind == "bool" else 1])
    s.b += struct.pack("<?", value) if kind == "bool" else struct.pack("<i", value)

def regidx(s, i): s.b += bytes([76]) + struct.pack("<i", i)
CHEST_NEAR = 126       # Main.chest index of the seed42 chest at (2054,323) (Chest.FindChest)
def chest_stacks(s, tag, idx=CHEST_NEAR, slots=range(8)):
    """tags tag+str(slot) -> 'type:stack' for Main.chest[idx].item[slot]"""
    for k in slots:
        s.b += bytes([68]) + bstr("Terraria.Main, TerrariaServer") + bstr("chest"); regidx(s, idx)
        s.b += bytes([69]) + bstr("item"); regidx(s, k)
        s.callm2(tag + str(k), "reg", "ToString", [], ret="str")

def sf2reg(s, aqtype, field): s.b += bytes([68]) + bstr(aqtype + ", TerrariaServer") + bstr(field)
def regf(s, field): s.b += bytes([69]) + bstr(field)
def regsetf(s, field, kind, value):
    k = {"bool": 0, "i32": 1, "u8": 4, "str": 7}[kind]
    s.b += bytes([78]) + bstr(field) + bytes([k])
    s.b += struct.pack("<?", value) if kind == "bool" else struct.pack("<i", value) if kind == "i32" else struct.pack("<B", value) if kind == "u8" else bstr(value)
def chest_reg(s, idx): sf2reg(s, "Terraria.Main", "chest"); regidx(s, idx)
def chest_item_reg(s, idx, slot): chest_reg(s, idx); regf(s, "item"); regidx(s, slot)

def chest_dump(s, tag, idx, slots=range(40)):
    """tags tag.name, tag.<slot>.{type,stack,prefix,fav} for Main.chest[idx] (values via Object.ToString)"""
    chest_reg(s, idx); regf(s, "name"); s.callm2(tag + ".name", "reg", "ToString", [], ret="str")
    for k in slots:
        for f in ("type", "stack", "prefix", "favorited"):
            chest_item_reg(s, idx, k); regf(s, f); s.callm2("%s.%d.%s" % (tag, k, f), "reg", "ToString", [], ret="str")

def parse_chest(res, tag):
    out = {"name": None, "items": {}}
    for t, v in res:
        if not t.startswith(tag + "."): continue
        rest = t[len(tag) + 1:]
        if rest == "name": out["name"] = v["ret"]; continue
        k, f = rest.split(".")
        val = v["ret"]; val = (val == "True") if f == "favorited" else int(val)
        out["items"].setdefault(int(k), {})[f] = val
    out["items"] = [dict(slot=k, **d) for k, d in sorted(out["items"].items()) if d["type"] != 0 or d["stack"] != 0]
    return out

def bestiary_placeholder(s):
    """client stub: Main.BestiaryUI is built by the client's Initialize_AlmostEverything; the server leaves it null, and
    Player.LookForTileInteractions returns early while Main.InGameUI.CurrentState (null) == Main.BestiaryUI (null).
    A reference-only placeholder (op 80) makes the comparison false as on a client."""
    s.b += bytes([80]) + bstr("Terraria.GameContent.UI.States.UIBestiaryTest, TerrariaServer") + bstr("BestiaryUI")
