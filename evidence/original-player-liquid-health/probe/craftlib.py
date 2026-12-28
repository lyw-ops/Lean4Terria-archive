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

def setup_native(s, inv, stand=None, floor=None):
    """seed42 copy, local player 1 spawned (Classic, new), native input path (no isControlledByFilm)."""
    host_base(s, WORLD)
    s.callstatic("Terraria.Map.MapHelper", "Initialize")      # client start-up builds the map lookup tables (used by recipe tile names)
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
    if mouse_tile:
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
